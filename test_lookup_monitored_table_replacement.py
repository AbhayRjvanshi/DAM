"""
Test to prove lookup_monitored_table replacement preserves exact behavior
Tests three canonical scenarios: monitored, sensitive, unmonitored
"""
import sys
sys.path.insert(0, 'dam_backend')

from dam_processor import process_database_action

print("=" * 70)
print("TESTING lookup_monitored_table REPLACEMENT - Behavioral Verification")
print("=" * 70)

# Test 1: Monitored table (products=LOW)
print("\n[Test 1] Monitored table - user READ products")
request1 = {
    "user_id": 2,
    "action_type": "read",
    "target_table": "products",
    "action_data": {"query": "SELECT * FROM products"}
}
response1 = process_database_action(request1)
print(f"Status: {response1['status']}")
print(f"Expected: ALLOWED_EXECUTED")
assert response1['status'] == 'ALLOWED_EXECUTED', "FAILED: Should be ALLOWED_EXECUTED"
print("PASS")

# Test 2: Sensitive monitored table (users=HIGH)
print("\n[Test 2] Sensitive table - admin DELETE users")
request2 = {
    "user_id": 1,
    "action_type": "DELETE",
    "target_table": "users",
    "action_data": {"query": "DELETE FROM users WHERE id=3"}
}
response2 = process_database_action(request2)
print(f"Status: {response2['status']}")
print(f"Expected: VIOLATION_FLAGGED")
assert response2['status'] == 'VIOLATION_FLAGGED', "FAILED: Should be VIOLATION_FLAGGED"
print("PASS")

# Test 3: Unmonitored table
print("\n[Test 3] Unmonitored table - admin READ temp_debug")
request3 = {
    "user_id": 1,
    "action_type": "read",
    "target_table": "temp_debug",
    "action_data": {"query": "SELECT * FROM temp_debug"}
}
response3 = process_database_action(request3)
print(f"Status: {response3['status']}")
print(f"Expected: DENIED_NOT_EXECUTED")
assert response3['status'] == 'DENIED_NOT_EXECUTED', "FAILED: Should be DENIED_NOT_EXECUTED"
print("PASS")

print("\n" + "=" * 70)
print("ALL TESTS PASSED - lookup_monitored_table replacement is behavior-preserving")
print("=" * 70)