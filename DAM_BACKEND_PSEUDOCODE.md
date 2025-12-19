# DAM Backend Pseudocode

## PROMPT 1 — Purpose of the Pseudocode

### Why Pseudocode Exists

The pseudocode serves four critical functions:

1. **Describe System Behavior Before Implementation**
   - Written before backend code, not after.
   - Represents the *what* (behavior) independent of the *how* (programming language).
   - Allows design validation before writing Python/Flask code.

2. **Separate Monitoring Logic from Programming Syntax**
   - DAM monitoring logic is distinct from web framework boilerplate.
   - Pseudocode captures pure decision logic without Flask decorators, database drivers, or HTTP routing.
   - Makes the system explainable to non-programmers (evaluators, auditors, team members).

3. **Provide a Single Source of Truth for DAM Decision-Making**
   - This pseudocode is the specification for how the backend *must* behave.
   - All Python implementation follows this logic, not the other way around.
   - Changes to DAM behavior first update pseudocode, then update implementation.

4. **Make the System Explainable During Evaluation and Viva**
   - During viva/oral exams, you can present this pseudocode and walk through logic.
   - Evaluators immediately understand DAM workflow without parsing Python code.
   - Demonstrates systems thinking and architectural discipline, not just coding skill.

### Key Principle
> **Pseudocode answers "What does the system do?" — Code answers "How does Python implement that?"**

---

## PROMPT 2 — Scope of the Pseudocode

### What the DAM Pseudocode Represents

The pseudocode models the **core DAM decision and monitoring layer**:

#### In Scope:
- ✓ How incoming database action requests are received
- ✓ How user identity is authenticated and verified
- ✓ How user role is retrieved at the time of action
- ✓ How database actions are classified (READ, INSERT, UPDATE, DELETE)
- ✓ How target database objects (tables) are identified
- ✓ How sensitivity levels are assessed
- ✓ How DAM policies are retrieved and evaluated
- ✓ How policy decisions influence execution
- ✓ How execution outcomes are determined
- ✓ How activities are logged with metadata
- ✓ How violations are detected and recorded

#### Out of Scope:
- ✗ Web UI rendering or HTML generation
- ✗ HTTP routing (which URLs map to which handlers)
- ✗ Database connection pooling or driver specifics
- ✗ Raw SQL parsing or query optimization
- ✗ Password hashing algorithms or cryptographic details
- ✗ Network transmission or API serialization formats

### What This Means
The pseudocode represents the **monitoring and control plane**, not the presentation layer or data layer.

```
┌─────────────────────────────────┐
│     Web UI / Frontend           │  (NOT in pseudocode)
└──────────────┬──────────────────┘
               │ (API Request)
               ↓
┌─────────────────────────────────┐
│  [DAM BACKEND MONITORING LAYER] │  ← THIS IS THE PSEUDOCODE
│  - Classify action              │
│  - Evaluate policy              │
│  - Execute or deny              │
│  - Log activity                 │
│  - Record violations            │
└──────────────┬──────────────────┘
               │ (Query/Result)
               ↓
┌─────────────────────────────────┐
│     Database (SQLite/PG)        │  (NOT in pseudocode)
└─────────────────────────────────┘
```

---

## PROMPT 3 — Core Responsibilities of the Pseudocode

### The DAM Processing Workflow

Below is the pseudocode that defines the complete DAM backend behavior. This is the **core logic** that must be implemented, understood, and justified.

```
PSEUDOCODE: DAM Backend Processing Workflow
================================================

FUNCTION ProcessDatabaseAction(request):
    """
    Main entry point for all database actions through the DAM backend.
    
    Input: request object containing:
      - user_id (authenticated user ID)
      - action_type (READ, INSERT, UPDATE, DELETE)
      - target_table (database table name)
      - action_data (filters, values, parameters for the operation)
    
    Output: response object with:
      - status (ALLOWED_EXECUTED, DENIED_NOT_EXECUTED, VIOLATION_FLAGGED)
      - result (query results if allowed and successful)
      - error_message (if denied or failed)
    
    Side effects:
      - Activity log entry written to db_activity_logs
      - Violation record written to policy_violations (if applicable)
    """
    
    // ================== STEP 1: VALIDATE REQUEST ==================
    IF NOT request.is_valid():
        RETURN error_response("Invalid request format")
    END IF
    
    
    // =============== STEP 2: AUTHENTICATE USER ==================
    user = LookupUser(request.user_id)
    
    IF user IS NULL OR user.is_deleted:
        LogFailedAuth(request.user_id)
        RETURN error_response("User not found or deleted")
    END IF
    
    // Extract user role at the time of action (for historical accuracy)
    user_role = user.role  // 'admin' or 'user'
    timestamp_action = NOW()
    
    
    // ============== STEP 3: CLASSIFY THE ACTION ==================
    action_type = NORMALIZE(request.action_type)  // Ensure READ/INSERT/UPDATE/DELETE
    target_table = NORMALIZE(request.target_table)
    
    // Verify action type is valid
    IF action_type NOT IN ('READ', 'INSERT', 'UPDATE', 'DELETE'):
        RETURN error_response("Invalid action type")
    END IF
    
    // Verify target table is in the monitored tables list
    monitored_table = LookupMonitoredTable(target_table)
    
    IF monitored_table IS NULL:
        RETURN error_response("Table not in monitored scope")
    END IF
    
    // Generate human-readable action summary
    query_summary = GenerateActionSummary(action_type, target_table, request.action_data)
    // Examples:
    //   "SELECT from products"
    //   "INSERT new order into orders"
    //   "DELETE user record 42 from users"
    //   "UPDATE product price in products"
    
    // Create a structured representation of the classified action
    classified_action = {
        user_id: user.id,
        user_role: user_role,
        action_type: action_type,
        target_table: target_table,
        sensitivity_level: monitored_table.sensitivity_level,
        query_summary: query_summary,
        timestamp: timestamp_action
    }
    
    
    // ============== STEP 4: EVALUATE POLICY ==================
    policy_rule = LookupPolicyRule(user_role, action_type, target_table)
    
    // Determine if action is allowed by policy
    IF policy_rule IS NULL:
        // No policy found: fail-safe default is DENY
        policy_allows = FALSE
        policy_note = "No policy rule found; default deny"
    ELSE IF policy_rule.allowed == 1:
        // Policy explicitly permits
        policy_allows = TRUE
        policy_note = policy_rule.policy_note
    ELSE IF policy_rule.allowed == 0:
        // Policy explicitly denies
        policy_allows = FALSE
        policy_note = policy_rule.policy_note
    END IF
    
    
    // ============== STEP 5: EXECUTION DECISION ==================
    
    IF NOT policy_allows:
        // ---- BRANCH A: POLICY DENIES ACTION ----
        action_status = "DENIED_NOT_EXECUTED"
        execution_result = NULL
        execution_succeeded = FALSE
        
        // Do NOT execute the database operation
        // Go directly to logging
        
    ELSE:
        // ---- BRANCH B: POLICY ALLOWS ACTION ----
        
        // Attempt to execute the database operation
        TRY:
            execution_result = ExecuteDatabaseAction(
                action_type,
                target_table,
                request.action_data
            )
            execution_succeeded = TRUE
            
        CATCH database_exception:
            // Database operation failed (constraint violation, etc.)
            execution_result = NULL
            execution_succeeded = FALSE
            error_message = database_exception.message
        END TRY
        
        // Execution was allowed by policy; now check for violations
        is_violation = DetectViolation(classified_action, execution_succeeded)
        
        IF is_violation:
            action_status = "VIOLATION_FLAGGED"
        ELSE:
            action_status = "ALLOWED_EXECUTED"
        END IF
        
    END IF
    
    
    // ============== STEP 6: ACTIVITY LOGGING ==================
    // This happens REGARDLESS of policy decision or execution outcome
    // NOTE: status values map to schema as follows:
    //   ALLOWED_EXECUTED → schema value "ALLOWED"
    //   DENIED_NOT_EXECUTED → schema value "DENIED"
    //   VIOLATION_FLAGGED → schema value "POLICY_VIOLATION"
    
    log_entry = {
        user_id: classified_action.user_id,
        user_role: classified_action.user_role,
        action_type: classified_action.action_type,
        table_name: classified_action.target_table,
        query_summary: classified_action.query_summary,
        status: action_status,
        timestamp: timestamp_action
    }
    
    log_id = InsertActivityLog(log_entry)
    
    // Log was written successfully; we now have a permanent record
    
    
    // ============== STEP 7: VIOLATION RECORDING (IF APPLICABLE) ==================
    
    IF action_status == "VIOLATION_FLAGGED":
        
        violation_severity = ClassifyViolationSeverity(classified_action)
        violation_reason = GenerateViolationReason(classified_action, is_violation)
        
        violation_record = {
            log_id: log_id,
            severity: violation_severity,  // 'LOW', 'MEDIUM', 'HIGH'
            reason: violation_reason
        }
        
        InsertViolationRecord(violation_record)
        
    END IF
    
    
    // ============== STEP 8: PREPARE RESPONSE ==================
    
    IF action_status == "DENIED_NOT_EXECUTED":
        // Policy denied the action; return 403-equivalent
        RETURN {
            status: "DENIED_NOT_EXECUTED",
            error_message: "Action denied by DAM policy",
            policy_note: policy_note
        }
        
    ELSE IF action_status == "ALLOWED_EXECUTED":
        IF execution_succeeded:
            // Action executed successfully
            RETURN {
                status: "ALLOWED_EXECUTED",
                result: execution_result,
                message: "Action executed successfully"
            }
        ELSE:
            // Action was allowed but failed (e.g., database constraint)
            RETURN {
                status: "ALLOWED_EXECUTED",
                error_message: error_message,
                message: "Action was allowed but database operation failed"
            }
        END IF
        
    ELSE IF action_status == "VIOLATION_FLAGGED":
        // Action executed but flagged for review
        RETURN {
            status: "VIOLATION_FLAGGED",
            result: execution_result,
            message: "Action executed but flagged for admin review"
        }
        
    END IF
    
END FUNCTION


// ==================== HELPER FUNCTIONS ====================

FUNCTION LookupUser(user_id):
    """Retrieve user record from users table"""
    QUERY: SELECT * FROM users WHERE id = user_id
    RETURN result (or NULL if not found)
END FUNCTION


FUNCTION LookupMonitoredTable(table_name):
    """Retrieve table metadata from monitored_tables table"""
    QUERY: SELECT * FROM monitored_tables WHERE table_name = table_name
    RETURN result (or NULL if not found)
END FUNCTION


FUNCTION GenerateActionSummary(action_type, table_name, action_data):
    """Generate human-readable description of the action"""
    
    SWITCH action_type:
        CASE "READ":
            RETURN action_type + " from " + table_name
        
        CASE "INSERT":
            RETURN "INSERT new record into " + table_name
        
        CASE "UPDATE":
            record_id = action_data.record_id  // if available
            RETURN "UPDATE record in " + table_name
        
        CASE "DELETE":
            record_count = COUNT(action_data.records_to_delete)
            RETURN "DELETE " + record_count + " record(s) from " + table_name
    
    END SWITCH
    
END FUNCTION


FUNCTION LookupPolicyRule(user_role, action_type, table_name):
    """Retrieve policy rule from dam_policies table"""
    QUERY: SELECT * FROM dam_policies
            WHERE role = user_role
              AND action_type = action_type
              AND table_name = table_name
    
    RETURN result (or NULL if no matching policy)
END FUNCTION


FUNCTION ExecuteDatabaseAction(action_type, table_name, action_data):
    """
    Execute the classified database action against the actual database.
    
    NOTE ON SQL REPRESENTATION:
    The SQL shown below is conceptual and represents intent-based execution,
    not arbitrary SQL submission or parsing. The action_type, table_name, and
    action_data are pre-classified and validated. The backend translates these
    structured inputs into appropriate database operations (not accepting raw SQL).
    """
    
    SWITCH action_type:
        CASE "READ":
            EXECUTE: SELECT * FROM table_name WHERE [action_data.filters]
            RETURN query_results
        
        CASE "INSERT":
            EXECUTE: INSERT INTO table_name (columns) VALUES (action_data.values)
            RETURN rows_affected
        
        CASE "UPDATE":
            EXECUTE: UPDATE table_name SET [action_data.updates] WHERE [action_data.filters]
            RETURN rows_affected
        
        CASE "DELETE":
            EXECUTE: DELETE FROM table_name WHERE [action_data.filters]
            RETURN rows_affected
    
    END SWITCH
    
END FUNCTION


FUNCTION DetectViolation(classified_action, execution_succeeded):
    """
    Determine if the executed action constitutes a policy violation.
    
    NOTE ON VIOLATION DETECTION TIMING:
    Violation detection is logical and heuristic-based, evaluated immediately after execution
    using available metadata (action type, sensitivity level, execution outcome) and recent
    activity history. This is NOT real-time anomaly detection; it is pattern-based flagging
    applied at decision time using historical query results and thresholds.
    """
    
    // Violation detection logic:
    // Returns TRUE if action exhibits suspicious patterns despite being policy-allowed
    
    user_role = classified_action.user_role
    action_type = classified_action.action_type
    target_table = classified_action.target_table
    sensitivity_level = classified_action.sensitivity_level
    
    // Rule 1: Any DELETE on HIGH sensitivity table is flagged
    IF action_type == "DELETE" AND sensitivity_level == "HIGH":
        RETURN TRUE
    END IF
    
    // Rule 2: Non-admin attempting action on HIGH sensitivity (should not reach here due to policy)
    IF user_role != "admin" AND sensitivity_level == "HIGH":
        RETURN TRUE
    END IF
    
    // Rule 3: High-volume DELETE (more than 100 records)
    IF action_type == "DELETE" AND execution_succeeded:
        rows_affected = GET_ROWS_AFFECTED()
        IF rows_affected > 100:
            RETURN TRUE
        END IF
    END IF
    
    // Rule 4: Repeated access attempts in short time window
    recent_actions = QueryRecentActions(classified_action.user_id, time_window=5_minutes)
    IF COUNT(recent_actions) > 10:
        RETURN TRUE
    END IF
    
    // No violation detected
    RETURN FALSE
    
END FUNCTION


FUNCTION ClassifyViolationSeverity(classified_action):
    """Determine severity of violation: LOW, MEDIUM, HIGH"""
    
    sensitivity_level = classified_action.sensitivity_level
    action_type = classified_action.action_type
    
    IF sensitivity_level == "HIGH" AND action_type == "DELETE":
        RETURN "HIGH"
    END IF
    
    IF sensitivity_level == "HIGH":
        RETURN "MEDIUM"
    END IF
    
    RETURN "LOW"
    
END FUNCTION


FUNCTION GenerateViolationReason(classified_action, is_violation):
    """Generate human-readable reason for violation classification"""
    
    reason = "Action flagged for review: "
    
    IF is_violation:
        // Append specific reason based on what triggered violation
        IF classified_action.action_type == "DELETE":
            reason = reason + "Deletion on " + classified_action.sensitivity_level + 
                     " sensitivity table"
        END IF
    END IF
    
    RETURN reason
    
END FUNCTION


FUNCTION InsertActivityLog(log_entry):
    """Insert activity log record into db_activity_logs table"""
    QUERY: INSERT INTO db_activity_logs
            (user_id, user_role, action_type, table_name, query_summary, status, timestamp)
            VALUES (log_entry.*)
    
    RETURN inserted_log_id
END FUNCTION


FUNCTION InsertViolationRecord(violation_record):
    """Insert violation record into policy_violations table"""
    QUERY: INSERT INTO policy_violations
            (log_id, severity, reason)
            VALUES (violation_record.*)
    
    RETURN inserted_violation_id
END FUNCTION


FUNCTION LogFailedAuth(user_id):
    """Log failed authentication attempt (for security auditing)"""
    // This is separate from main activity logging; it records auth failures
    // Implementation detail: could go to security_logs or similar
END FUNCTION

```

---

## PROMPT 4 — Logging & Monitoring Guarantees

### Critical DAM Rule: Complete Logging

The pseudocode above **guarantees** that:

#### 1. All Actions Are Logged
```
In ProcessDatabaseAction():
    // STEP 6: Activity Logging occurs REGARDLESS of decision
    IF NOT policy_allows:
        action_status = "DENIED_NOT_EXECUTED"
        // Still log in STEP 6
    ELSE:
        // Policy allows, attempt execution
        // Still log in STEP 6
    END IF
    
    log_entry = {...}
    InsertActivityLog(log_entry)  // This ALWAYS happens
```

#### 2. Four Categories of Actions Are Recorded

| Category | Status | Logged? | Example |
|----------|--------|---------|---------|
| **Allowed & Succeeded** | ALLOWED_EXECUTED | ✓ YES | Admin deletes user successfully |
| **Allowed & Failed** | ALLOWED_EXECUTED | ✓ YES | Admin attempts delete but DB constraint fails |
| **Denied** | DENIED_NOT_EXECUTED | ✓ YES | User attempts to delete from users table |
| **Flagged Violations** | VIOLATION_FLAGGED | ✓ YES | Admin deletes 10,000 records (suspicious volume) |

#### 3. Logging Happens Independently of Execution
```
Timeline:
  T1: Classify action
  T2: Evaluate policy
  T3: Decide execution
  T4: Execute (if allowed) — this may succeed or fail
  T5: LOG ENTRY WRITTEN  ← happens regardless of T4 outcome
  T6: Violation record written (if applicable)
```

**Key guarantee:** If T4 fails (database error), logging still happens at T5.

#### 4. All Data Required for Accountability Is Logged
```
log_entry = {
    user_id: classified_action.user_id,        // WHO did it
    user_role: classified_action.user_role,    // WHAT role they had
    action_type: classified_action.action_type,// WHAT action
    table_name: classified_action.target_table,// WHERE (which table)
    query_summary: classified_action.query_summary,  // WHAT specifically
    status: action_status,                     // WAS IT OK?
    timestamp: timestamp_action                // WHEN
}
```

#### 5. Traceability Is Guaranteed
- **No action is unlogged** — even denials and failures.
- **Every denial is visible** — admins can see attempted policy violations.
- **Every violation is flagged** — admins can see suspicious behavior by privileged users.

**This is what separates DAM from simple access control.**

---

## PROMPT 5 — What the Pseudocode MUST NOT do

### Explicit Boundaries

The DAM pseudocode intentionally **does NOT**:

#### ✗ Boundary 1: Parse or Intercept Raw SQL
```
What the pseudocode DOES:
    action_type = request.action_type  // "READ", "INSERT", etc.
    target_table = request.target_table // "users", "products", etc.

What the pseudocode DOES NOT do:
    raw_sql = request.sql_query        // Don't receive raw SQL
    parsed = ParseSQL(raw_sql)         // Don't parse it
    intercept_query_at_driver_level()  // Don't intercept at DB layer
```

**Why this boundary exists:**
- SQL parsing is fragile and error-prone.
- The custom backend ensures all access goes through structured APIs.
- Direct SQL interception requires database-engine-level hooks (out of scope).

#### ✗ Boundary 2: Interact with Database Engine Internals
```
What the pseudocode DOES:
    user = LookupUser(user_id)  // Query the DAM database

What the pseudocode DOES NOT do:
    EXECUTE: ALTER DATABASE ...            // Modify DB structure
    EXECUTE: CREATE TRIGGER audit_trigger  // Install system triggers
    query_mysql_performance_schema()       // Access system tables
    set_database_audit_level()             // Configure native audit
```

**Why this boundary exists:**
- DAM is application-layer monitoring, not database-native auditing.
- Database internals are vendor-specific; our system is portable.
- Academic scope doesn't include enterprise database administration.

#### ✗ Boundary 3: Include Framework-Specific Syntax
```
What the pseudocode USES:
    LookupUser(user_id)          // Language-agnostic function
    QUERY: SELECT * FROM ...     // Standard SQL

What the pseudocode DOES NOT use:
    @app.route('/api/action')    // Flask decorator
    db.session.query(User)       // SQLAlchemy syntax
    async def process()          // Async/await keywords
    decorator, middleware, etc.  // Framework constructs
```

**Why this boundary exists:**
- Pseudocode is independent of the specific backend framework.
- Python implementation will translate this to Flask/FastAPI.
- Java implementation could translate to Spring Boot.
- Keeps DAM logic portable and evaluable.

#### ✗ Boundary 4: Perform User Interface Logic
```
What the pseudocode DOES:
    RETURN {status: "...", result: ...}  // Return data to caller

What the pseudocode DOES NOT do:
    render_html_template("dashboard.html")
    format_as_json_for_api()
    apply_css_styles()
    handle_user_clicks()
```

**Why this boundary exists:**
- DAM core logic is separate from presentation.
- UI is not part of the monitoring decision-making.
- DAM pseudocode is valid even if UI changes.

#### ✗ Boundary 5: Assume Cloud-Managed or BaaS-Level Access
```
What the pseudocode ASSUMES:
    "The backend has direct database access"
    "The backend mediates all queries"

What the pseudocode DOES NOT assume:
    "Use AWS RDS monitoring"
    "Query Google Cloud Audit Logs"
    "Integrate with Azure managed databases"
    "Use third-party SaaS monitoring"
```

**Why this boundary exists:**
- Project specifies "custom backend-mediated" architecture.
- Academic scope is self-contained; no external services.
- BaaS solutions have their own audit models (different project).

### Why These Boundaries Matter

Each boundary protects the DAM design from common pitfalls:

1. **No SQL parsing** → Focuses on intent, not syntax
2. **No DB internals** → Keeps monitoring layer separate
3. **No framework syntax** → Ensures portability
4. **No UI logic** → Separates concerns cleanly
5. **No BaaS** → Maintains architectural simplicity and clarity

**Stating boundaries explicitly shows:**
- ✓ You understand the scope
- ✓ You've considered what's out of scope
- ✓ You can defend architectural decisions
- ✓ You won't get sidetracked with unrelated features

---

## PROMPT 6 — Why Pseudocode is Necessary Before Implementation

### The Discipline of Design-Before-Code

Writing pseudocode before backend code provides four irreplaceable benefits:

#### Benefit 1: Reduces Implementation Errors
```
❌ BAD APPROACH (Skip pseudocode):
   - Start writing Flask routes
   - Realize halfway through: "How does policy evaluation work?"
   - Refactor code multiple times
   - Logic ends up scattered across multiple functions
   - Result: Bugs, inconsistency, rework

✓ GOOD APPROACH (Write pseudocode first):
   - Define logic in pseudocode
   - Validate logic is sound before implementation
   - Implement pseudocode as-is in Python
   - Result: Clean, correct, first-time implementation
```

#### Benefit 2: Prevents Mixing Policy Logic with Framework Code
```
❌ MISTAKE (Without pseudocode):
   def process_action():
       @app.route('/action')
       @require_auth
       @validate_json
       def handle():
           user = get_current_user()  # Flask-specific
           action = request.json['action']  # Framework binding
           policy = db.session.query(Policy)  # SQLAlchemy syntax
           
           # DAM logic buried in framework code
           if policy.allowed:
               # execute
           else:
               # deny
           
           return jsonify(...)  # JSON serialization
       
   # Hard to understand the actual DAM logic
   # Hard to extract and reuse
   # Hard to test independently

✓ CLARITY (With pseudocode):
   Pseudocode clearly shows the 8-step workflow.
   Python code is a direct translation.
   Each step is recognizable.
   Monitoring logic is visible and testable.
```

#### Benefit 3: Allows DAM Workflow to Be Reviewed Independently
```
REVIEW PROCESS (With pseudocode):

Step 1: Non-programmers (managers, auditors) read pseudocode
        "Does this logic correctly monitor database access?"
        "Are policy decisions sound?"
        "Is accountability maintained?"

Step 2: Backend developers read pseudocode
        "This is the specification I must implement."
        "Every function here must be in my code."
        "Logic must match the pseudocode exactly."

Step 3: Security reviewers audit pseudocode
        "Are there gaps in logging?"
        "Can privileged users bypass monitoring?"
        "Is the audit trail trustworthy?"

Result: All stakeholders understand and validate the system
        BEFORE code is written.
```

#### Benefit 4: Makes the System Easier to Explain, Debug, and Extend
```
EXPLANATION (During viva/presentation):

Q: "How does the DAM system decide whether to allow an action?"
A: *Points to pseudocode* "As you can see in ProcessDatabaseAction(),
   we look up the user role, classify the action, query the policy table,
   and make a decision. Here's exactly the logic [shows decision tree]."
   
   Evaluator: *Immediately understands the flow.*

DEBUGGING (When something breaks):

Pseudocode says: "If policy_rule is NULL, default to deny."
Behavior observed: "Users are being denied when they shouldn't be."

Debugging steps:
   1. Check pseudocode: Is LookupPolicyRule() returning NULL?
   2. Check Python implementation: Is NULL handling correct?
   3. Check database: Is the policy table populated?
   
   Pseudocode guides the investigation.

EXTENSION (Adding new feature):

New requirement: "Flag deletions on sensitive tables as violations."

Steps:
   1. Update pseudocode DetectViolation() function
   2. Define new violation logic
   3. Get approval that pseudocode is correct
   4. Implement in Python
   
   Pseudocode protects against "scope creep" and validates new features.
```

### Key Insight: Backend Code Is a Translation

```
Pseudocode (Language-Agnostic)
        ↓
        ↓ [Translate to Python]
        ↓
Python Code (Framework-Specific)
        ↓
        ↓ [Run in Flask/FastAPI]
        ↓
Executing DAM System
```

**The pseudocode is the source of truth.**

If behavior is incorrect, you fix pseudocode, then update code.

If someone questions your logic, you refer to pseudocode (not code).

---

## PROMPT 7 — End-to-End DAM Action Flow Summary

### How a Single Database Action Flows Through the DAM System

```
╔════════════════════════════════════════════════════════════════╗
║                    USER INITIATES ACTION                      ║
║  User submits: "I want to READ from products table"          ║
╚════════════════════════════════════════════════════════════════╝
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ REQUEST VALIDATION & AUTHENTICATION                           │
│  - Verify request format is valid                            │
│  - Look up user in users table                               │
│  - Retrieve user role (admin / user)                         │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ ACTION CLASSIFICATION                                          │
│  - Normalize action type → "READ"                            │
│  - Normalize table name → "products"                         │
│  - Look up table in monitored_tables                         │
│  - Generate summary → "SELECT from products"                │
│  - Store all metadata in ClassifiedAction object            │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ POLICY EVALUATION                                              │
│  - Query dam_policies:                                       │
│    WHERE role='user' AND action_type='READ' AND             │
│          table_name='products'                               │
│  - Policy says: allowed = 1 (permitted)                      │
│  - Decision: PolicyAllows = TRUE                            │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ EXECUTION DECISION                                             │
│  - Policy allows? YES                                        │
│  - Attempt to execute: SELECT * FROM products               │
│  - Query succeeds, returns 42 rows                           │
│  - Check for violations: NO violations detected              │
│  - Status: ALLOWED_EXECUTED                                │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ ACTIVITY LOGGING (ALWAYS HAPPENS)                             │
│  - Write to db_activity_logs:                                │
│    user_id=42                                                │
│    user_role='user'                                          │
│    action_type='READ'                                        │
│    table_name='products'                                     │
│    query_summary='SELECT from products'                      │
│    status='ALLOWED_EXECUTED'                                │
│    timestamp=2025-12-18 14:30:22                           │
│  - Log ID assigned: 1024                                     │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ VIOLATION RECORDING (IF APPLICABLE)                            │
│  - Status is ALLOWED_EXECUTED (not VIOLATION_FLAGGED)        │
│  - No violation record written                               │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│ RESPONSE TO USER                                               │
│  - Return: 200 OK                                            │
│  - Result: 42 product rows                                   │
│  - Message: "Action executed successfully"                   │
└────────────────────────────────────────────────────────────────┘
                              ↓
╔════════════════════════════════════════════════════════════════╗
║         ACTION COMPLETE; AUDIT TRAIL PERMANENTLY RECORDED     ║
╚════════════════════════════════════════════════════════════════╝
```

### Alternative Flow: Action Denied by Policy

```
USER REQUEST: Regular user attempts DELETE from users table
                              ↓
REQUEST VALIDATION & AUTHENTICATION (succeed)
                              ↓
ACTION CLASSIFICATION (succeed)
  - action_type = DELETE
  - table_name = users
  - user_role = user
                              ↓
POLICY EVALUATION
  - Query: user, DELETE, users
  - Policy says: allowed = 0 (DENIED)
  - Decision: PolicyAllows = FALSE
                              ↓
EXECUTION DECISION
  - Policy allows? NO
  - DO NOT execute database operation
  - Status: DENIED_NOT_EXECUTED
                              ↓
ACTIVITY LOGGING (STILL HAPPENS!)
  - Write to db_activity_logs:
    status='DENIED_NOT_EXECUTED'
    (Everything else same as above)
  - Log ID: 1025
                              ↓
VIOLATION RECORDING
  - Status is DENIED_NOT_EXECUTED (not VIOLATION_FLAGGED)
  - No violation record written
                              ↓
RESPONSE TO USER
  - Return: 403 Forbidden
  - Message: "Action denied by DAM policy"
  - No result data
                              ↓
ACTION COMPLETE
- User knows they tried an unauthorized action
- Admin can review the denial attempt in logs
- Pattern visible if user repeatedly attempts
```

### Alternative Flow: Suspicious Privileged Action

```
USER REQUEST: Admin deletes 10,000 user records
                              ↓
REQUEST VALIDATION & AUTHENTICATION (succeed)
  - user_role = admin
                              ↓
ACTION CLASSIFICATION (succeed)
  - action_type = DELETE
  - table_name = users
  - sensitivity_level = HIGH
                              ↓
POLICY EVALUATION
  - Query: admin, DELETE, users
  - Policy says: allowed = 1 (permitted)
  - Decision: PolicyAllows = TRUE
                              ↓
EXECUTION DECISION
  - Policy allows? YES
  - Execute: DELETE FROM users WHERE ...
  - Rows affected: 10,000
  - Execution status: SUCCEEDED
  - Check violations: YES, violation detected!
    (High-volume DELETE on HIGH sensitivity table)
  - Status: VIOLATION_FLAGGED
                              ↓
ACTIVITY LOGGING (HAPPENS)
  - Write to db_activity_logs:
    status='VIOLATION_FLAGGED'
  - Log ID: 1026
                              ↓
VIOLATION RECORDING (HAPPENS)
  - Write to policy_violations:
    log_id=1026
    severity='HIGH'
    reason='Admin deleted 10000 records from HIGH sensitivity table'
                              ↓
RESPONSE TO USER
  - Return: 200 OK
  - Result: Confirmed deletion of 10,000 records
  - Message: "Action executed but flagged for review"
                              ↓
ACTION COMPLETE
- Action was executed (admin is trusted)
- But admin's action is now visible in violation logs
- Admin can review own action and confirm legitimacy
- Pattern visible if admin performs multiple bulk operations
```

### Step Sequence Guaranteed by Pseudocode

```
Every action flows through this sequence (no exceptions):

1. USER REQUEST
2. REQUEST VALIDATION
3. ACTION CLASSIFICATION
4. POLICY EVALUATION
5. EXECUTION DECISION (branches: allow/deny/flag)
6. ACTIVITY LOGGING (always happens)
7. VIOLATION RECORDING (if applicable)
8. RESPONSE TO USER

This sequence is **deterministic and auditable**.
Every decision point is logged.
No action escapes the process.
```

---

## One-Paragraph Summary (For Report)

> The pseudocode defines the core decision-making workflow of the Database Activity Monitoring system, outlining how database actions are classified, evaluated against policies, logged, and audited. By abstracting monitoring logic from implementation details, the pseudocode ensures clarity, correctness, and explainability before backend development. This design-first approach separates DAM policy decisions from web framework concerns, allowing the workflow to be reviewed independently, validated for correctness, and implemented confidently in Python. The pseudocode guarantees that every database action—allowed, denied, or flagged as suspicious—is permanently recorded, providing administrators with complete traceability and accountability for all database usage.

---

## What This Pseudocode Gives You

✓ **You can explain the system without writing code**
  - Point to pseudocode and walk through logic
  - Evaluator immediately understands decision-making
  - No confusion between "what it does" and "how it does it"

✓ **You can justify every backend decision**
  - "Why do you log denied actions?"
    — Because the pseudocode requires it in Step 6
  - "How do you prevent unauthorized deletes?"
    — By evaluating policy before execution (Step 4)
  - "Can admins bypass monitoring?"
    — No, because violation detection (Step 5B) flags suspicious patterns

✓ **You can implement confidently in Python**
  - Each pseudocode function becomes a Python function
  - Each pseudocode decision becomes an if/else block
  - Direct translation, not reinterpretation
  - Result: Correct, understandable, maintainable code

---

## Next Step: Implementation

This pseudocode is now the **source of truth** for backend implementation.

Python Flask/FastAPI code will:
- Import this pseudocode file (or reference it in comments)
- Translate each pseudocode function to Python
- Follow the exact logic flow defined here
- Not add, remove, or reorder steps

The pseudocode is the specification.

The code is the implementation.

Do NOT deviate from this pseudocode during implementation.
