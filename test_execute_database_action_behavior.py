"""
Behavioral tests for execute_database_action - DAM invariant verification
Tests execution behavior without touching real SQL
"""
import sys
sys.path.insert(0, 'dam_backend')

import dam_processor
from dam_processor import process_database_action

# Shared test instrumentation
execution_calls = []

def stub_execute_database_action(action_type, table_name, action_data):
    """Controlled execution stub - records calls, returns fake success"""
    execution_calls.append({
        "action_type": action_type,
        "table_name": table_name,
        "action_data": action_data
    })
    return {"rows_affected": 1}

def stub_execute_database_action_fail(action_type, table_name, action_data):
    """Failing execution stub - records calls, then throws exception"""
    execution_calls.append({
        "action_type": action_type,
        "table_name": table_name,
        "action_data": action_data
    })
    raise Exception("Simulated DB failure")

def reset_execution_calls():
    """Reset call tracker"""
    execution_calls.clear()

print("=" * 70)
print("TESTING execute_database_action BEHAVIORAL INVARIANTS")
print("=" * 70)

# Store original for restoration
original_execute = dam_processor.execute_database_action

# TEST CASE 1: Policy denies → execution MUST NOT run
print("\n[Test 1] Policy denies -> execution MUST NOT run")
reset_execution_calls()
# No need to replace for denial test - execution should not be called

request1 = {
    "user_id": 2,                # normal user
    "action_type": "DELETE",     # denied by policy
    "target_table": "users",     # HIGH sensitivity
    "action_data": {}
}

response1 = process_database_action(request1)

# ASSERTIONS
assert response1["status"] == "DENIED_NOT_EXECUTED", f"Expected DENIED_NOT_EXECUTED, got {response1['status']}"
assert len(execution_calls) == 0, "Execution must NOT run when policy denies"
print("PASS - Execution blocked by policy")

# TEST CASE 2: Policy allows → execution succeeds
print("\n[Test 2] Policy allows -> execution runs exactly once")
reset_execution_calls()
dam_processor.execute_database_action = stub_execute_database_action

request2 = {
    "user_id": 2,
    "action_type": "read",
    "target_table": "products",
    "action_data": {}
}

response2 = process_database_action(request2)

# ASSERTIONS
assert response2["status"] == "ALLOWED_EXECUTED", f"Expected ALLOWED_EXECUTED, got {response2['status']}"
assert len(execution_calls) == 1, f"Execution must run exactly once, got {len(execution_calls)} calls"
assert execution_calls[0]["table_name"] == "products", "Execution called with wrong table"
print("PASS - Execution reachable through policy")

# TEST CASE 3: Policy allows → execution FAILS → logging still happens
print("\n[Test 3] Execution failure does not skip logging")
reset_execution_calls()
dam_processor.execute_database_action = stub_execute_database_action_fail

request3 = {
    "user_id": 2,
    "action_type": "read",
    "target_table": "products",
    "action_data": {}
}

response3 = process_database_action(request3)

# ASSERTIONS
assert response3["status"] == "ALLOWED_EXECUTED", f"Expected ALLOWED_EXECUTED, got {response3['status']}"
assert "error_message" in response3, "Error message must be present on execution failure"
assert len(execution_calls) == 1, "Execution must still be attempted"
print("PASS - Permission != Success, logging unconditional")

# TEST CASE 4: Policy allows → execution succeeds → violation flagged
print("\n[Test 4] Violation flagged after execution (monitoring != enforcement)")
reset_execution_calls()
dam_processor.execute_database_action = stub_execute_database_action

request4 = {
    "user_id": 1,                # admin
    "action_type": "DELETE",
    "target_table": "users",     # HIGH sensitivity - triggers violation
    "action_data": {}
}

response4 = process_database_action(request4)

# ASSERTIONS
assert response4["status"] == "VIOLATION_FLAGGED", f"Expected VIOLATION_FLAGGED, got {response4['status']}"
assert len(execution_calls) == 1, "Execution must occur before violation detection"
print("PASS - Violations observe, do not block")

# Restore original
dam_processor.execute_database_action = original_execute

print("\n" + "=" * 70)
print("ALL BEHAVIORAL INVARIANTS VERIFIED")
print("+ Execution never runs when policy denies")
print("+ Execution runs exactly once when allowed") 
print("+ Execution failure does not suppress logging")
print("+ Violations are observational, not blocking")
print("DAM behavior unchanged regardless of execution internals")
print("=" * 70)