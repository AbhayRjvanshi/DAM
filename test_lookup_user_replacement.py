"""
Test to prove lookup_user replacement preserves exact behavior
Tests three canonical scenarios as specified
"""
import sys
sys.path.insert(0, 'dam_backend')

from dam_processor import process_database_action

print("=" * 70)
print("TESTING lookup_user REPLACEMENT - Behavioral Verification")
print("=" * 70)

# Scenario 1: Valid user (user_id=1, admin)
print("\n[Scenario 1] Valid user - admin READ products")
request1 = {
    "user_id": 1,
    "action_type": "READ",
    "target_table": "products",
    "action_data": {"query": "SELECT * FROM products"}
}
response1 = process_database_action(request1)
print(f"Status: {response1['status']}")
print(f"Expected: ALLOWED_EXECUTED")
assert response1['status'] == 'ALLOWED_EXECUTED', "FAILED: Should be ALLOWED_EXECUTED"
print("PASS")

# Scenario 2: Non-existent user (user_id=999)
print("\n[Scenario 2] Non-existent user - authentication failure")
request2 = {
    "user_id": 999,
    "action_type": "READ",
    "target_table": "products",
    "action_data": {"query": "SELECT * FROM products"}
}
response2 = process_database_action(request2)
print(f"Status: {response2['status']}")
print(f"Expected: DENIED_NOT_EXECUTED")
assert response2['status'] == 'DENIED_NOT_EXECUTED', "FAILED: Should be DENIED_NOT_EXECUTED"
print("PASS")

# Scenario 3: Privileged user doing risky action (admin DELETE users)
print("\n[Scenario 3] Admin DELETE on HIGH sensitivity table")
request3 = {
    "user_id": 1,
    "action_type": "DELETE",
    "target_table": "users",
    "action_data": {"query": "DELETE FROM users WHERE id=3"}
}
response3 = process_database_action(request3)
print(f"Status: {response3['status']}")
print(f"Expected: VIOLATION_FLAGGED (allowed but flagged)")
assert response3['status'] == 'VIOLATION_FLAGGED', "FAILED: Should be VIOLATION_FLAGGED"
print("PASS")

print("\n" + "=" * 70)
print("ALL TESTS PASSED - lookup_user replacement is behavior-preserving")
print("=" * 70)
