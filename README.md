# Data Access Monitor (DAM)

A policy-governed, audit-complete database access system that preserves truth under failure.

## What DAM Is (and Is Not)

**DAM is not:**
- An ORM or database abstraction layer
- A permission checker or access control list
- A UI access controller with frontend enforcement
- A logging toy or audit afterthought

**DAM is:**
- A policy-driven access monitor with constitutional guarantees
- Audit-first by design with unconditional logging
- Failure-transparent with explicit denial states
- Frontend-agnostic with declarative capabilities

## Core Architectural Principles

These principles form the constitutional foundation of the DAM system:

- **Policies are data, not code** - All access rules exist in database tables, not hardcoded logic
- **Processor enforces, never decides** - DAM executes policy but does not create policy
- **Logging is unconditional** - Every request generates an audit record regardless of outcome
- **Denial ≠ absence of policy** - Explicit denial is different from missing policy rules
- **Monitoring ≠ enforcement** - DAM observes and records; it does not prevent access attempts
- **Frontend never infers truth** - UI reflects backend state without making authorization assumptions

## High-Level System Architecture

**Backend Layers:**
1. **Web Server** - Flask application handling HTTP requests and authentication
2. **DAM Processor** - Core policy evaluation and execution pipeline
3. **Policy Engine** - Database-driven rule lookup and evaluation
4. **Execution Layer** - Controlled database action execution
5. **Audit Layer** - Unconditional activity logging and violation recording

**Frontend Layers:**
1. **Presentation Shell** - Pure HTML structure without embedded logic
2. **Behavior Controller** - JavaScript that reacts to backend state
3. **Visual Styling** - CSS with no semantic meaning or enforcement logic

**Data Flow:**
Request → Authentication → Policy Lookup → Execution Decision → Database Action → Audit Log → Response → UI Update

## Backend Components Overview

- **dam_processor.py** - Main processing pipeline implementing the 8-step DAM algorithm
- **policies.py** - Policy rule lookup and user/table metadata retrieval
- **capabilities_api.py** - Declarative API exposing attemptable actions without enforcement
- **logging_service.py** - Unconditional audit logging with SQLite persistence
- **violations.py** - Policy violation detection and severity classification
- **db.py** - Controlled database execution with intent-to-SQL translation
- **web_server.py** - Flask application with authentication and API endpoints
- **admin_api.py** - Read-only administrative visibility into system state

## Frontend Design Philosophy

The frontend architecture enforces constitutional separation of concerns:

**HTML is a shell** - Provides structure and data containers without embedded logic or assumptions

**JavaScript is behavior only** - Reacts to backend state changes without making authorization decisions

**CSS has no semantic meaning** - Provides visual styling without conveying permission or denial information

**Capabilities are declarative** - Frontend asks "what may be attempted" rather than "what is allowed"

**Frontend cannot enforce anything** - All authorization decisions flow through the DAM processor

This design ensures the frontend cannot lie about system state or bypass backend governance.

## Capabilities API

The Capabilities API serves as the constitutional bridge between backend truth and frontend honesty:

**What "attemptable" means:** An action may be submitted for DAM evaluation. This does NOT guarantee success.

**Why capabilities are declarative:** The API states what actions exist in policy without predicting outcomes.

**Why frontend uses this instead of role checks:** Eliminates hardcoded permission logic and role-based assumptions.

**Why admins see a ledger, not controls:** Admin interface observes system state without providing mutation capabilities.

Capabilities inform UI affordances while preserving DAM as the final authority for all decisions.

## Audit & Logging Guarantees

**What is logged:** Every database action request, regardless of policy outcome or execution success

**When it is logged:** Unconditionally in Step 6 of the DAM processing pipeline

**What happens if logging fails:** The system fails closed - no action proceeds without audit record

**Why failure is allowed but forgetting is not:** Actions may be denied, but denial must be recorded

**Activity logs vs violations:** Activity logs record all requests; violations flag policy-compliant actions requiring admin review

These guarantees ensure forensic completeness and audit trail integrity.

## Database Schema Summary

- **db_activity_logs** - Complete audit trail of all database action requests and outcomes
- **policy_violations** - Flagged actions that succeeded but require administrative review
- **dam_policies** - Declarative access rules mapping roles, actions, and tables to permissions
- **users** - User identity and role information for authentication and authorization
- **monitored_tables** - Metadata about tables under DAM governance including sensitivity levels

## Testing & Verification Philosophy

DAM testing focuses on behavioral invariants rather than implementation details:

**Behavioral invariants:** Core guarantees that must never break regardless of code changes

**Replacement tests:** Verify that helper function implementations can be swapped without breaking contracts

**Tests written before implementations:** Ensures specification compliance rather than implementation validation

**What tests guarantee will never break:** Logging unconditionally, policy evaluation correctness, audit trail completeness

**Test files:** `test_dam.py`, `test_frontend_hardening.py`, `verify_capabilities_wiring.py`, `verify_admin_capabilities.py`

## How to Run the Project

**Requirements:**
- Python 3.8+
- Flask framework
- SQLite database

**Access URL:** http://127.0.0.1:5000/

**Setup Commands:**
```bash
# Initialize database schema
cd dam_backend
python init_db.py

# Verify DAM behavioral invariants
cd ..
python test_auth_invariants.py
python verify_dam_complete.py

# Start Flask web server
cd dam_backend
python web_server.py
```

**Login Credentials:**
- Admin: Username=`admin`, Password=`123456`
- User: Username=`user`, Password=`123456`
- Registration: Creates new users with `user` role only

**Critical:** Do not use Live Server or static file serving. DAM requires Flask for proper authentication and API functionality.

## Dashboard Usage Guide

### User Dashboard

**Purpose:** Provides users with a capabilities-driven interface to interact with monitored database systems while maintaining full audit transparency.

**Access:** Login with user credentials → Automatically redirected to user dashboard

**Main Features:**

**1. Home Page**
- **Session Information:** Displays current user ID, username, role, and session status
- **Your Capabilities:** Live view of what actions you may attempt based on current policies
  - Green cards = Attemptable actions (may submit for DAM evaluation)
  - Red cards = Non-attemptable actions (policy prevents submission)
  - Policy notes explain the reasoning behind each capability
- **Recent Activity:** Last 5 database actions you performed with timestamps and outcomes

**2. Submit Action Page**
- **Action Form:** Submit database requests (READ, INSERT, UPDATE, DELETE)
- **Target Selection:** Choose which monitored table to interact with
- **Capability Feedback:** Real-time hints showing if action is attemptable
  - Form enables/disables based on your current capabilities
  - Policy notes explain why actions are or aren't attemptable
- **Action Results:** Immediate feedback on DAM's decision
  - ALLOWED: Action succeeded, shows any returned data
  - DENIED: Action blocked by policy, shows reason
  - VIOLATION: Action succeeded but flagged for admin review

**3. My Activity Page**
- **Complete History:** All your database interactions with full audit trail
- **Status Meanings:**
  - ALLOWED = Action was permitted and executed successfully
  - DENIED = Action was blocked by DAM policy
  - POLICY_VIOLATION = Action executed but requires administrative review

**What Users See:** Truth about their own actions, capabilities, and policy boundaries without ability to bypass DAM decisions.

### Admin Dashboard

**Purpose:** Provides administrators with read-only constitutional oversight of the entire DAM system for monitoring, auditing, and forensic analysis.

**Access:** Login with admin credentials → Automatically redirected to admin dashboard

**Main Features:**

**1. Activity Timeline**
- **System-Wide Logs:** Complete audit trail of all user database actions
- **Advanced Filtering:** Search by user ID, table name, status, date range, or keyword
- **Statistics Cards:** Real-time counts of total logs, allowed actions, denied actions, and violations
- **Pagination:** Navigate through large log volumes (20 records per page)
- **Status Meanings:**
  - ALLOWED = DAM permitted and executed the action
  - DENIED = DAM blocked the action due to policy
  - POLICY_VIOLATION = DAM allowed action but flagged it for review

**2. Violations Review**
- **Policy Violations:** Actions that succeeded but require administrative attention
- **Severity Levels:**
  - HIGH = Critical violations requiring immediate review
  - MEDIUM = Notable violations requiring timely review
  - LOW = Minor violations for periodic review
- **Forensic Details:** User, action, table, timestamp, and violation reason
- **Filter Options:** By severity level or specific user

**3. User Activity Drilldown**
- **Individual Analysis:** Deep dive into specific user's complete activity history
- **Date Range Filtering:** Focus on specific time periods
- **Behavioral Patterns:** Identify user access patterns and potential issues

**4. Policies View**
- **Policy Constitution:** Read-only view of all DAM access rules
- **Rule Structure:** Role + Action + Table → Allowed/Denied + Policy Note
- **Current State:** Live view of what the system considers permissible

**5. Capabilities Ledger**
- **Constitutional Record:** Live snapshot of all user capabilities across the system
- **Attemptability Matrix:** What each role may attempt for each action/table combination
- **Policy Transparency:** See exactly what users are told they can attempt
- **Generated Timestamps:** When capability declarations were created

**6. System Health**
- **Database Status:** Connection and logging system operational status
- **Activity Metrics:** Total logs, violations, and last recorded activity
- **System Integrity:** Verification that DAM components are functioning

**What Admins See:** Complete system truth for oversight and forensic analysis, but cannot modify policies, bypass DAM, or alter audit records.

### Key Dashboard Principles

**User Dashboard = Subject Perspective:** "What can I do and what have I done?"

**Admin Dashboard = Observer Perspective:** "What is everyone doing and how is the system behaving?"

**Both Dashboards:**
- Display only backend-provided truth (no frontend assumptions)
- Cannot bypass or modify DAM decisions
- Provide full transparency into system state
- Maintain audit trail integrity
- Show policy reasoning and decision context

**Screenshots as Evidence:** Both dashboards can be used as legal evidence because the frontend cannot lie about DAM decisions or system state.

## Project Structure

```
DAM/
├── dam_backend/              # Backend API server
├── frontend/                 # Separated frontend client
├── Database files            # SQLite database and schema
├── Test files               # Verification and testing
└── Documentation            # Project documentation
```

## File Reference

### Core Backend Components

**dam_backend/dam_processor.py** - Main DAM processing pipeline implementing the 8-step algorithm for all database actions

**dam_backend/policies.py** - Policy engine for user/table/rule lookups and metadata retrieval from database

**dam_backend/auth_service.py** - Constitutional authentication service with unconditional logging and role derivation

**dam_backend/logging_service.py** - Audit logging service with SQLite persistence for activity logs and violations

**dam_backend/violations.py** - Policy violation detection and severity classification system

**dam_backend/db.py** - Controlled database execution layer with intent-to-SQL translation

**dam_backend/database.py** - Database connection utility with query execution helpers

**dam_backend/capabilities_api.py** - Declarative API exposing attemptable actions without enforcement logic

**dam_backend/admin_api.py** - Read-only administrative visibility into system state and metrics

**dam_backend/web_server.py** - Flask application with authentication and API endpoints for frontend

**dam_backend/models.py** - Database schema definitions and sample data initialization

**dam_backend/utils.py** - Utility functions for authentication failure logging

### Frontend Components

**frontend/index.html** - Login and registration page with username-based authentication

**frontend/user.html** - User dashboard with capabilities-driven UI and action submission

**frontend/admin.html** - Admin dashboard with read-only constitutional ledger and system monitoring

**frontend/css/main.css** - Professional styling with visual consistency, pagination, and UX enhancements

**frontend/js/api.js** - API client for all backend communication with proper error handling

**frontend/js/auth.js** - Authentication controller with role-based routing (no enforcement)

**frontend/js/user.js** - User dashboard controller with capabilities-driven, DAM-safe behavior

**frontend/js/admin.js** - Admin dashboard controller with pagination, filtering, and read-only operations

### Database Files

**dam.db** - SQLite database containing all DAM tables, policies, users, and audit logs

**dam_schema.sql** - Original database schema definition with table structures

**dam_schema_updated.sql** - Updated schema with enhancements

**dam_backup.db** - Database backup file

### Backend Templates & Static Assets

**dam_backend/templates/admin_dashboard.html** - Server-side admin dashboard template (legacy)

**dam_backend/templates/user_dashboard.html** - Server-side user dashboard template (legacy)

**dam_backend/static/css/admin.css** - Admin-specific CSS styling (legacy)

**dam_backend/static/js/admin.js** - Admin JavaScript controller (legacy)

### Test & Verification Files

**test_auth_invariants.py** - Authentication behavioral invariant tests ensuring DAM-grade auth discipline

**verify_capabilities_wiring.py** - Verification that user dashboard is properly wired to capabilities API

**verify_admin_capabilities.py** - Verification that admin dashboard implements read-only constitutional ledger

**verify_dam_complete.py** - Complete system verification ensuring all components are constitutionally sound

**test_ux_polish.py** - UX polish verification ensuring visual consistency and enhanced user experience

**dam_backend/test_dam.py** - Core DAM behavioral tests verifying processing pipeline invariants

**test_capabilities_wiring.py** - Network-based test of capabilities-driven UI wiring

**test_frontend_hardening.py** - Frontend truth preservation verification tests

**test_execute_database_action_behavior.py** - Database execution layer behavioral tests

**test_lookup_user_replacement.py** - User lookup function replacement verification

**test_lookup_policy_rule_replacement.py** - Policy rule lookup replacement verification

**test_lookup_monitored_table_replacement.py** - Monitored table lookup replacement verification

### Initialization & Setup

**dam_backend/init_db.py** - Database initialization script creating tables and sample data

**dam_backend/app.py** - Alternative Flask application entry point

**dam_backend/requirements.txt** - Python dependencies for backend server

### Documentation & Design

**README.md** - This comprehensive project documentation and technical constitution

**BACKEND_WORKFLOW_DESIGN.md** - 7-prompt workflow design defining DAM classification and processing

**DAM_BACKEND_PSEUDOCODE.md** - Detailed pseudocode specifications for DAM implementation

**SCHEMA_ANALYSIS.md** - Database schema analysis and design decisions

### Debug & Development

**debug_capabilities.py** - Debugging utility for capabilities API development

Each file serves a specific constitutional purpose in maintaining DAM's behavioral invariants while providing a complete, auditable database access monitoring system.

## Security & Trust Boundaries

**What the frontend cannot do:**
- Make authorization decisions
- Bypass DAM processing
- Infer permissions from roles
- Cache or derive policy state

**What the backend guarantees:**
- All database actions flow through DAM processor
- Every request generates an audit record
- Policy evaluation is deterministic and logged
- Violations are detected and recorded

**Where trust begins and ends:**
- Trust begins: Authenticated requests to DAM processor
- Trust ends: Frontend display of backend-provided state

**Why screenshots are admissible evidence:** Frontend cannot lie about backend decisions or system state

## Limitations & Non-Goals

- **No production authentication provider** - Uses simple token-based auth for demonstration
- **SQLite only** - No multi-database or enterprise database support
- **No horizontal scaling** - Single-instance Flask application
- **No UI policy editing** - Policies managed through direct database access
- **No real-time notifications** - Violation detection is request-synchronous

These limitations are intentional design choices to maintain system simplicity and auditability.

## Future Work

- **Policy editing UI** - Admin-only interface with full audit trail of policy changes
- **External database adapters** - Support for PostgreSQL, MySQL, and enterprise databases
- **Read-only forensic export** - Immutable audit trail export for compliance reporting
- **Time-based policy constraints** - Temporal access rules and time-bounded permissions
- **Real-time violation alerting** - Immediate notification system for high-severity violations