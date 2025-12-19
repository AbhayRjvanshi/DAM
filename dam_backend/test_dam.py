#!/usr/bin/env python3
"""
DAM System Test Script
Tests all three canonical scenarios: allowed, denied, violation flagged
"""

from dam_processor import process_database_action

def test_allowed_action():
    """Test scenario: User reads products (should be allowed)"""
    print("\n=== TEST 1: ALLOWED ACTION ===")
    
    request = {
        "user_id": 2,  # john_user
        "action_type": "read",
        "target_table": "products",
        "action_data": {}
    }
    
    response = process_database_action(request)
    print(f"Status: {response.get('status')}")
    print(f"Response: {response}")
    
    assert response['status'] == 'ALLOWED_EXECUTED', "Expected ALLOWED_EXECUTED"
    print("✓ Test passed")

def test_denied_action():
    """Test scenario: User tries to delete users (should be denied)"""
    print("\n=== TEST 2: DENIED ACTION ===")
    
    request = {
        "user_id": 2,  # john_user
        "action_type": "DELETE",
        "target_table": "users",
        "action_data": {}
    }
    
    response = process_database_action(request)
    print(f"Status: {response.get('status')}")
    print(f"Response: {response}")
    
    assert response['status'] == 'DENIED_NOT_EXECUTED', "Expected DENIED_NOT_EXECUTED"
    print("✓ Test passed")

def test_violation_flagged():
    """Test scenario: Admin deletes from HIGH sensitivity table (should be flagged)"""
    print("\n=== TEST 3: VIOLATION FLAGGED ===")
    
    request = {
        "user_id": 1,  # admin
        "action_type": "DELETE",
        "target_table": "users",
        "action_data": {}
    }
    
    response = process_database_action(request)
    print(f"Status: {response.get('status')}")
    print(f"Response: {response}")
    
    assert response['status'] == 'VIOLATION_FLAGGED', "Expected VIOLATION_FLAGGED"
    print("✓ Test passed")

def main():
    print("Starting DAM system tests...")
    
    try:
        test_allowed_action()
        test_denied_action()
        test_violation_flagged()
        
        print("\n=== ALL TESTS PASSED ===")
        
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
    except Exception as e:
        print(f"\n✗ Error: {e}")

if __name__ == '__main__':
    main()