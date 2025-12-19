"""
Test to prove lookup_policy_rule replacement preserves exact behavior
Tests three canonical scenarios: explicit allow, explicit deny, no policy
"""
import sys
sys.path.insert(0, 'dam_backend')

from dam_processor import process_database_action

print("=" * 70)
print("TESTING lookup_policy_rule REPLACEMENT - Behavioral Verification")
print("=" * 70)

# Case 1: Explicit allow - user READ products
print("\n[Case 1] Explicit allow - user READ products")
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

# Case 2: Explicit deny - user READ users
print("\n[Case 2] Explicit deny - user READ users")
request2 = {
    "user_id": 2,
    "action_type": "read",
    "target_table": "users",
    "action_data": {"query": "SELECT * FROM users"}
}
response2 = process_database_action(request2)
print(f"Status: {response2['status']}")
print(f"Expected: DENIED_NOT_EXECUTED")
assert response2['status'] == 'DENIED_NOT_EXECUTED', "FAILED: Should be DENIED_NOT_EXECUTED"
print("PASS")

# Case 3: No policy exists - user UPDATE products (no rule in schema)
print("\n[Case 3] No policy exists - user UPDATE products")
request3 = {
    "user_id": 2,
    "action_type": "UPDATE",
    "target_table": "products",
    "action_data": {"query": "UPDATE products SET price=100"}
}
response3 = process_database_action(request3)
print(f"Status: {response3['status']}")
print(f"Expected: DENIED_NOT_EXECUTED (default deny)")
assert response3['status'] == 'DENIED_NOT_EXECUTED', "FAILED: Should be DENIED_NOT_EXECUTED"
print("PASS")

print("\n" + "=" * 70)
print("ALL TESTS PASSED - lookup_policy_rule replacement is behavior-preserving")
print("=" * 70)