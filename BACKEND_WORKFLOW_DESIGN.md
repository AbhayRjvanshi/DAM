# DAM Backend Workflow Design

## Overview
This document describes the conceptual workflow for processing database actions through the Database Activity Monitoring system. The workflow defines how every database interaction is classified, evaluated, executed, logged, and audited **without** writing implementation code.

---

## PROMPT 1 — Incoming Database Action Classification

### Design Principle
**"The backend classifies intent, not SQL syntax."**

The backend does not parse raw SQL. Instead, it receives structured requests that explicitly declare intent, and derives the necessary classification metadata.

### Classification Process

When a user initiates a database action through the backend API, the backend performs classification by:

1. **Identify the User**
   - Extract user identity from the authenticated session/token.
   - Query the `users` table to verify user exists.
   - Retrieve user's current role (admin or user).

2. **Classify the Action Type**
   - Accept the action type from the API request: READ, INSERT, UPDATE, or DELETE.
   - Do NOT parse SQL to infer action type.
   - The requesting code/frontend declares intent explicitly.
   
   Example API contract:
   ```
   POST /api/database-action
   {
     "action": "READ",           ← explicitly declared
     "table": "products",
     "filters": { "category": "electronics" },
     "user_id": 42
   }
   ```

3. **Identify the Target Database Object**
   - Extract table name from the request.
   - Verify that the table exists in `monitored_tables`.
   - Retrieve the sensitivity level of the target table.

4. **Retrieve Current Role**
   - At the time of classification, capture user's current role from the `users` table.
   - This role is stored with the action for historical accuracy.

5. **Generate Action Summary**
   - Create a human-readable summary (NOT raw SQL).
   - Examples:
     - "SELECT from products where category = electronics"
     - "INSERT new order into orders"
     - "DELETE user record ID 42 from users"
     - "UPDATE product price in products"

### Classified Action Object (Logical Representation)
After classification, the backend holds a structured object:

```
ClassifiedAction {
  user_id: 42
  user_role: "user"
  action_type: "READ"
  table_name: "products"
  query_summary: "SELECT from products"
  sensitivity_level: "MEDIUM"
  timestamp_initiated: 2025-12-18 14:30:22
}
```

### Why This Works (Feasible Design)
- **No SQL parsing:** The frontend/calling code declares intent.
- **Backend validation:** Backend verifies classification is legitimate.
- **Structured data:** Makes policy evaluation deterministic and auditable.
- **Not error-prone:** No ambiguity about what action is being attempted.

### Data Source for Classification
| Piece of Information | Source |
|---|---|
| User identity | Authenticated session |
| User role | `users` table lookup |
| Action type | API request |
| Target table | API request |
| Table sensitivity | `monitored_tables` lookup |
| Action summary | Formatted from API fields |

---

## PROMPT 2 — Policy Evaluation Workflow

### Design Principle
**"Policy evaluation ≠ database execution."**

Policy is checked **before** any database operation occurs. This is where the DAM system decides whether to allow, deny, or flag an action.

### Policy Evaluation Process

Given a ClassifiedAction, the backend evaluates policy as follows:

1. **Query Policy Table**
   - Lookup `dam_policies` with:
     - `role` = user's current role
     - `action_type` = classified action type
     - `table_name` = target table name
   - SQL query (logical):
     ```
     SELECT allowed FROM dam_policies
     WHERE role = ? AND action_type = ? AND table_name = ?
     ```

2. **Determine Policy Match**
   - **Case A: Policy found**
     - If `allowed = 1` → action is permitted
     - If `allowed = 0` → action is denied
   
   - **Case B: No policy found**
     - **Default behavior:** Deny action (fail-safe principle)
     - Log this as a policy absence (auditable event)
     - Treat as denial, not as implicit allow

3. **Policy Evaluation Result**
   - The backend now knows whether action should proceed or be blocked.
   - This result is **separate from** execution outcome.

### Policy Evaluation Logic Flow

```
ClassifiedAction → Query dam_policies → Match found?
                                           ├─ YES, allowed=1 → ALLOW
                                           ├─ YES, allowed=0 → DENY
                                           └─ NO → DENY (fail-safe)

→ PolicyEvaluationResult {
    policy_allows: BOOLEAN
    policy_matched: BOOLEAN
    matched_rule_id: INTEGER (if any)
  }
```

### Why Separation Matters
- **Two independent concerns:** Policy is a rule; execution is an outcome.
- **Auditability:** Even denied actions are recorded and reviewed.
- **Admin visibility:** Admins see what was attempted, not just what succeeded.
- **Security:** Denial is as important as approval for compliance.

### Example Scenarios

**Scenario 1: Admin deletes a user**
```
ClassifiedAction: role=admin, action=DELETE, table=users
Policy query: admin, DELETE, users → allowed=1
PolicyEvaluationResult: policy_allows=TRUE
→ Proceed to execution
```

**Scenario 2: Regular user attempts to delete users**
```
ClassifiedAction: role=user, action=DELETE, table=users
Policy query: user, DELETE, users → allowed=0
PolicyEvaluationResult: policy_allows=FALSE
→ Block execution, log denial
```

**Scenario 3: No policy exists for an action**
```
ClassifiedAction: role=user, action=UPDATE, table=unknown_table
Policy query: user, UPDATE, unknown_table → NO MATCH
PolicyEvaluationResult: policy_allows=FALSE (default deny)
→ Block execution, log as policy absence
```

---

## PROMPT 3 — Database Action Execution Decision

### Design Principle
**"Classification and policy evaluation precede execution."**

Only after policy has been evaluated does the backend decide whether to attempt execution.

### Execution Decision Tree

```
PolicyEvaluationResult received
    ├─ policy_allows = TRUE
    │   └─ EXECUTE action → proceed to Step 4 (Logging)
    │
    ├─ policy_allows = FALSE
    │   └─ BLOCK action (do not execute)
    │       └─ Status = "DENIED_NOT_EXECUTED"
    │       └─ Proceed to Step 4 (Logging) - log the denial
    │
    └─ Special case: Violation flag detected
        └─ Execute action BUT flag for review
            └─ Status = "VIOLATION_FLAGGED"
            └─ Proceed to Step 4 (Logging) + Step 5 (Violation Tracking)
```

### Three Execution Outcomes

#### Outcome 1: ALLOWED_EXECUTED
- **When:** Policy permits action AND no violation flags detected.
- **Action:** Execute the database operation.
- **Backend behavior:**
  - Attempt database operation (INSERT, UPDATE, DELETE, or SELECT).
  - If execution succeeds: Status = ALLOWED_EXECUTED, outcome = SUCCESS
  - If execution fails (constraint violation, etc.): Status = ALLOWED_EXECUTED, outcome = FAILED
- **Key point:** Even if the database operation fails, the policy was honored. The attempt was legitimate.

#### Outcome 2: DENIED_NOT_EXECUTED
- **When:** Policy forbids action.
- **Action:** Return error to user without touching database.
- **Backend behavior:**
  - Do NOT execute database operation.
  - Return permission denied response to client.
  - Status = DENIED_NOT_EXECUTED
  - Log the denial attempt.
- **Why important:** Shows attempted violations, even unsuccessful ones.

#### Outcome 3: VIOLATION_FLAGGED
- **When:** Action is allowed by policy BUT exhibits suspicious/privileged behavior.
- **Action:** Execute action AND flag for admin review.
- **Backend behavior:**
  - Execute the database operation (because policy allows it).
  - Separately, mark action as suspicious (e.g., admin deleting large dataset).
  - Status = VIOLATION_FLAGGED
  - Create entry in `policy_violations` table for admin review.
- **Why important for DAM:** Admins are trusted to execute actions, but their actions are still monitored for pattern anomalies.

### Why Separation Is Critical for DAM

**For Privileged Users (Admins):**
- Admins are allowed to perform actions that regular users cannot.
- But admin actions are not blindly trusted.
- Suspicious patterns (mass deletion, late-night access, unusual query frequency) are flagged for review.
- **Trust, but verify:** Policy allows the action, but monitoring catches anomalies.

**For Regular Users:**
- Denial is enforced before execution.
- Attempted violations are visible to admins.
- This maintains accountability for both allowed and denied actions.

**For Audit Trail:**
- The distinction between ALLOWED/DENIED/VIOLATION is crucial for compliance.
- A log showing "user attempted to delete from users table → DENIED" is auditable evidence of policy enforcement.
- A log showing "admin deleted 500 user records → VIOLATION_FLAGGED" is auditable evidence of privilege usage.

---

## PROMPT 4 — Activity Logging Mechanism

### Design Principle
**"Denied actions are as important as successful ones."**

Activity logging occurs **regardless** of whether the action succeeded, failed, or was denied.

### What Gets Logged

Every classified action, after policy evaluation, produces a log entry in `db_activity_logs`:

```
db_activity_logs record {
  user_id:          (from ClassifiedAction)
  user_role:        (from ClassifiedAction, captured at time of action)
  action_type:      (READ, INSERT, UPDATE, DELETE)
  table_name:       (target table)
  query_summary:    (human-readable summary)
  status:           (ALLOWED_EXECUTED, DENIED_NOT_EXECUTED, VIOLATION_FLAGGED)
  timestamp:        (NOW, when action was processed)
}
```

### When Logging Occurs

1. **After policy evaluation, regardless of decision**
   - If policy allows: Log with status = ALLOWED_EXECUTED (or VIOLATION_FLAGGED)
   - If policy denies: Log with status = DENIED_NOT_EXECUTED
   
2. **After execution attempt** (if execution occurred)
   - Capture success/failure outcome
   - Update log with actual result
   
3. **Atomicity consideration:**
   - Log write should be separate from database action execution.
   - If database action fails, log is still written (showing the attempt was allowed but failed).
   - If log write fails, database action should not be rolled back (logging failure ≠ policy failure).

### Logging Example Timeline

```
Time T1: User submits action
Time T2: Backend classifies action → ClassifiedAction object created
Time T3: Backend evaluates policy → PolicyEvaluationResult
Time T4: Backend decides: allow, deny, or flag
Time T5: Backend executes action (if allowed)
Time T6: Backend writes log entry to db_activity_logs
Time T7: Backend returns response to client
```

### Why Logging Denied Actions Matters

**Scenario: User repeatedly attempts to access restricted data**
```
Log entry 1: user=jane, action=READ, table=users, status=DENIED_NOT_EXECUTED, 2025-12-18 09:15
Log entry 2: user=jane, action=READ, table=users, status=DENIED_NOT_EXECUTED, 2025-12-18 09:16
Log entry 3: user=jane, action=READ, table=users, status=DENIED_NOT_EXECUTED, 2025-12-18 09:17
```

**Admin insight:** Jane is repeatedly trying to access restricted data. This pattern suggests either:
- Confusion about permissions (training opportunity)
- Malicious intent (security incident)
- Compromised credentials (access control review)

**Without logging denials**, admins would have zero visibility into attempted violations.

---

## PROMPT 5 — Policy Violation Detection and Handling

### Design Principle
**"This is where logging becomes monitoring."**

A policy violation is distinct from a simple policy denial. It represents suspicious or noteworthy behavior that warrants administrative review.

### What Constitutes a Violation

A violation occurs when:

1. **Action is allowed by policy BUT exhibits suspicious patterns**
   - Example: Admin deletes 10,000 records from `users` table (policy allows, but volume is unusual)
   - Example: User with unusual role performs action at 3 AM (timing anomaly)
   - Example: User who normally reads `products` suddenly attempts `INSERT` operations

2. **Threshold or rate-based violations**
   - User submits 100 queries in 10 seconds (rate anomaly)
   - User accesses data from geographically unlikely location

3. **Sensitivity-based violations**
   - Any action on HIGH sensitivity tables by non-admin
   - Any DELETE on MEDIUM+ sensitivity tables

### How Violations Differ from Denials

| Aspect | Denial | Violation |
|--------|--------|-----------|
| **Policy check** | allowed = 0 | allowed = 1 |
| **Execution** | Action NOT executed | Action IS executed |
| **Logging** | Status = DENIED_NOT_EXECUTED | Status = ALLOWED_EXECUTED or VIOLATION_FLAGGED |
| **Review** | Admin sees policy breach attempt | Admin sees unusual privileged usage |
| **Action** | Prevented by backend | Executed but flagged for audit |

### Violation Severity Classification

The backend can classify violations by severity:

- **LOW:** Unusual but likely benign (e.g., READ from LOW sensitivity table by user at odd time)
- **MEDIUM:** Noteworthy pattern (e.g., admin performing unusual operation volume)
- **HIGH:** Immediately suspicious (e.g., DELETE from HIGH sensitivity table, unusual user accessing credentials)

### How Violations Are Recorded

When a violation is detected:

1. **Log entry is created in `db_activity_logs` with status = VIOLATION_FLAGGED**
   ```
   user_id: 5 (admin)
   action_type: DELETE
   table_name: users
   query_summary: "DELETE 10000 records from users table"
   status: VIOLATION_FLAGGED
   ```

2. **Additional entry created in `policy_violations` table**
   ```
   log_id: 1024 (references the db_activity_logs entry above)
   severity: HIGH
   reason: "Admin deleted unusually large dataset (10000 records)"
   ```

### Linking Violations to Logs

The `policy_violations` table uses `log_id` as a foreign key:
```sql
policy_violations
├─ id (unique violation ID)
├─ log_id → db_activity_logs.id (reference to the action log)
├─ severity (LOW, MEDIUM, HIGH)
└─ reason (human-readable explanation)
```

Admin query example:
```
SELECT dl.*, pv.severity, pv.reason
FROM db_activity_logs dl
LEFT JOIN policy_violations pv ON dl.id = pv.log_id
WHERE pv.severity = 'HIGH'
ORDER BY dl.timestamp DESC;
```

### Supporting Administrative Review Without Blocking Legitimate Work

**Critical DAM Principle:** Violations do NOT prevent execution; they flag for review.

**Why this matters:**
- Admin deleting 10,000 inactive user accounts is legitimate, but HIGH-volume.
- If the backend blocked this as a "violation," the admin's legitimate work would be prevented.
- Instead: Action executes, violation is flagged, admin can review the flagged action and either confirm it was legitimate or investigate further.

**This distinguishes DAM from access control:**
- **Access control (ACL):** Blocks unauthorized access entirely.
- **Monitoring (DAM):** Logs and flags unusual activity while allowing trusted operations to proceed.

---

## PROMPT 6 — End-to-End DAM Action Flow Summary

### Step-by-Step Complete Workflow

```
┌────────────────────────────────────────────────────────────────┐
│ STEP 1: USER REQUEST                                           │
│ User submits database action via frontend/API                  │
│ Input: action, table, filters, user_id                         │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ STEP 2: ACTION CLASSIFICATION                                  │
│ Backend identifies:                                            │
│  ✓ User identity and role (from session + users table)         │
│  ✓ Action type (READ/INSERT/UPDATE/DELETE)                    │
│  ✓ Target table (from request + validated in monitored_tables)│
│  ✓ Sensitivity level (from monitored_tables)                  │
│  ✓ Query summary (human-readable description)                 │
│                                                                 │
│ Output: ClassifiedAction object                               │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ STEP 3: POLICY EVALUATION                                      │
│ Backend queries dam_policies:                                 │
│  WHERE role = ? AND action_type = ? AND table_name = ?        │
│                                                                 │
│ Decision logic:                                                │
│  IF policy found AND allowed = 1    → PolicyAllow             │
│  IF policy found AND allowed = 0    → PolicyDeny              │
│  IF no policy found                 → PolicyDeny (fail-safe)  │
│                                                                 │
│ Output: PolicyEvaluationResult                                │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ STEP 4: EXECUTION DECISION                                     │
│ Backend branches based on PolicyEvaluationResult:              │
│                                                                 │
│  IF policy_allows = TRUE:                                     │
│     → Proceed to STEP 5A (Attempt execution)                  │
│                                                                 │
│  IF policy_allows = FALSE:                                    │
│     → Skip STEP 5A                                            │
│     → Set status = DENIED_NOT_EXECUTED                        │
│     → Proceed to STEP 6 (Log denial)                          │
└────────────────────────────────────────────────────────────────┘
                              ↓
                    ┌─────────┴─────────┐
                    ↓                   ↓
          ┌──────────────────┐  ┌──────────────────┐
          │ STEP 5A:         │  │ (Skip execution) │
          │ ATTEMPT DB       │  │                  │
          │ EXECUTION        │  │ status =         │
          │                  │  │ DENIED_NOT_...   │
          │ Execute INSERT/  │  │                  │
          │ UPDATE/DELETE/   │  │ Jump to STEP 6   │
          │ READ operation   │  │                  │
          │                  │  │                  │
          │ Capture outcome: │  │                  │
          │ SUCCESS/FAILED   │  │                  │
          └──────────────────┘  └──────────────────┘
                    ↓
          ┌──────────────────────────────┐
          │ STEP 5B:                     │
          │ VIOLATION DETECTION          │
          │                              │
          │ Check if execution meets     │
          │ violation criteria:          │
          │  - Sensitivity level         │
          │  - Operation volume          │
          │  - User role + action combo  │
          │  - Rate anomalies            │
          │                              │
          │ IF suspicious pattern found: │
          │   status = VIOLATION_FLAGGED │
          │ ELSE:                        │
          │   status = ALLOWED_EXECUTED  │
          └──────────────────────────────┘
                    ↓
┌────────────────────────────────────────────────────────────────┐
│ STEP 6: ACTIVITY LOGGING                                       │
│ Backend writes to db_activity_logs:                           │
│  - user_id                                                     │
│  - user_role                                                   │
│  - action_type                                                 │
│  - table_name                                                  │
│  - query_summary                                               │
│  - status (ALLOWED_EXECUTED / DENIED_NOT_EXECUTED /           │
│            VIOLATION_FLAGGED)                                  │
│  - timestamp                                                   │
│                                                                 │
│ Result: New row in db_activity_logs                           │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ STEP 7: VIOLATION RECORDING (IF APPLICABLE)                    │
│ IF status = VIOLATION_FLAGGED:                                │
│   Write to policy_violations table:                           │
│   - log_id (reference to Step 6 log entry)                    │
│   - severity (LOW / MEDIUM / HIGH)                            │
│   - reason (human-readable explanation)                       │
│                                                                 │
│ Result: New row in policy_violations (linked to log)          │
│                                                                 │
│ IF status = ALLOWED_EXECUTED or DENIED_NOT_EXECUTED:         │
│   No violation record written                                  │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ STEP 8: RESPONSE TO CLIENT                                     │
│ Backend returns appropriate response:                         │
│                                                                 │
│  IF status = ALLOWED_EXECUTED & execution succeeded:         │
│     Response: 200 OK with query results                       │
│                                                                 │
│  IF status = ALLOWED_EXECUTED & execution failed:            │
│     Response: 500 with error details (DB error, not policy)  │
│                                                                 │
│  IF status = DENIED_NOT_EXECUTED:                            │
│     Response: 403 Forbidden (policy violation)               │
│                                                                 │
│  IF status = VIOLATION_FLAGGED:                              │
│     Response: 200 OK with query results (but action flagged) │
└────────────────────────────────────────────────────────────────┘
```

### Key Data Flow Diagram

```
User Request
    ↓
[Backend Layer]
    ├─ Authenticate user → users table
    ├─ Classify action → ClassifiedAction
    ├─ Evaluate policy → dam_policies table
    ├─ Decide execution → ALLOW/DENY/FLAG
    ├─ Execute (if allowed) → [Database]
    ├─ Detect violations → if suspicious patterns
    ├─ Log activity → db_activity_logs
    ├─ Record violation → policy_violations (if flagged)
    └─ Return response → Client

[Audit Trail]
    db_activity_logs: Complete record of all actions (allowed, denied, flagged)
    policy_violations: Subset of db_activity_logs for suspicious activity
    [Admin Dashboard accesses these for oversight]
```

### Accountability and Traceability Ensured

1. **Who did it?** — user_id in db_activity_logs
2. **What did they do?** — action_type + table_name + query_summary
3. **When did it happen?** — timestamp
4. **What was their role?** — user_role (captured at time of action)
5. **Was it allowed?** — status column
6. **Was it suspicious?** — policy_violations table (if applicable)

---

## PROMPT 7 — Design Constraints & Scope Clarification

### Explicit Limitations

#### Limitation 1: Backend-Mediated Access Only
- **Constraint:** This workflow assumes ALL database access goes through the monitored backend.
- **Implication:** Direct database connections (not mediated by backend) are not monitored.
- **Why acceptable:** In a custom backend architecture, all access is intentionally routed through backend APIs.
- **Real-world parallel:** API gateways in microservices architectures enforce the same principle.

#### Limitation 2: No Raw SQL Parsing
- **Constraint:** The backend does not parse actual SQL queries; it receives classified intent.
- **Implication:** Cannot intercept malformed or unauthorized SQL before it reaches the database.
- **Why acceptable:** In a controlled backend environment, frontend code (trusted layer) submits structured requests with declared intent.
- **Analogy:** Like airline security checking boarding passes (intent verification) rather than analyzing each passenger's DNA.

#### Limitation 3: Logical Monitoring, Not Physical Query Inspection
- **Constraint:** The system monitors what operations users *intend* to perform, not how the database *executes* them.
- **Implication:** Cannot detect inefficient queries, index misuse, or query optimization issues.
- **Why acceptable:** DAM is about *access control* and *accountability*, not query performance monitoring.
- **Different problem space:** Query performance is the domain of database profiling tools, not DAM.

#### Limitation 4: Denormalized Role Storage (By Design)
- **Constraint:** user_role is stored in activity logs, not just referenced.
- **Implication:** If user roles change, historical logs show the role at the time of action, not current role.
- **Why this is correct:** Audit accuracy requires capturing the role that was active when the action occurred.
- **Not a limitation:** This is intentional denormalization for historical fidelity.

#### Limitation 5: Synchronous Policy Evaluation
- **Constraint:** Policy is evaluated sequentially before each action (no background/async policy application).
- **Implication:** If policies change, future actions use new policies; past logs are not retroactively reclassified.
- **Why acceptable:** For small-scale academic implementation, synchronous evaluation is simple and correct.
- **Enterprise note:** Large-scale systems might use caching or async policy distribution.

#### Limitation 6: Centralized DAM Database
- **Constraint:** All monitoring data is stored in a single DAM database.
- **Implication:** Cannot monitor multiple remote databases simultaneously.
- **Why acceptable:** Scope is small-scale academic; distributed monitoring is enterprise complexity.

### Why This Approach Is Appropriate for Academic DAM

**1. Demonstrates Core DAM Principles**
- Identity tracking ✓
- Policy enforcement ✓
- Audit trail generation ✓
- Privilege monitoring ✓
- Administrative review ✓

**2. Honest About Scope**
- Does not overclaim "enterprise-grade" monitoring.
- Acknowledges limitations transparently.
- Focuses on conceptual correctness over production optimization.

**3. Defensible Against Technical Scrutiny**
- Each design choice has clear rationale.
- Limitations are acknowledged, not hidden.
- Aligns with project specification ("custom backend-mediated" architecture).

**4. Suitable for Teaching & Evaluation**
- Workflow is understandable without deep database internals knowledge.
- Can be implemented in semester timeframe.
- Demonstrates software architecture thinking, not just coding.

---

## Scope Statement (One-Paragraph Summary)

> The DAM backend workflow ensures that all database interactions are classified, evaluated against predefined policies, and logged for auditing purposes. By mediating all database access through the backend, the system maintains visibility into database usage, distinguishes between allowed actions, denied attempts, and suspicious patterns, and preserves a comprehensive audit trail without requiring low-level database engine instrumentation. The workflow prioritizes accountability and traceability over performance optimization, making it suitable for academic implementation of DAM principles in a controlled backend environment.

---

## What This Design Enables

### For Users
- **Transparency:** Users know their actions are monitored and logged.
- **Accountability:** Every action traces back to an identity and decision point.
- **Clarity:** Denied actions provide explicit feedback (policy violation).

### For Administrators
- **Oversight:** Complete audit trail of all database activity.
- **Privilege visibility:** Clear distinction between admin actions and user actions.
- **Anomaly detection:** Violation tracking surfaces unusual behavior patterns.
- **Compliance:** Audit logs serve as evidence of policy enforcement.

### For Security
- **Fail-safe defaults:** No policy = deny action.
- **Immutable audit trail:** All decisions are logged before they occur.
- **Pattern recognition:** Violations flag repeated attempts or anomalies.
- **Role-based enforcement:** Different users have different permissions by design.

---

## Next Step: Implementation

This workflow document defines **what the backend must do**.

The next layer (Implementation) will define **how Flask/FastAPI code realizes this workflow** in Python.

Do NOT begin implementation until this workflow design is understood and accepted.
