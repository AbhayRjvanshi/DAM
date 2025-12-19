#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'dam_backend'))

from auth_service import auth_service
from database import get_db_connection

def test_auth_invariants():
    """Test authentication behavioral invariants"""
    
    print("=== TESTING AUTHENTICATION INVARIANTS ===")
    
    # Reset auth state
    auth_service.active_sessions.clear()
    
    # 1. Test registration never creates admin
    print("\n1. Testing registration admin prevention...")
    
    result = auth_service.register_user("test_admin", "password123")
    if result.get("error"):
        print(f"FAIL: Registration failed: {result['error']}")
        return False
    
    # Verify user was created with role 'user', not 'admin'
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT role FROM users WHERE username = ?", ("test_admin",))
    user = cursor.fetchone()
    conn.close()
    
    if not user or user['role'] != 'user':
        print(f"FAIL: User created with role '{user['role'] if user else 'None'}', expected 'user'")
        return False
    
    print("PASS: Registration always creates role='user'")
    
    # 2. Test login failure logging
    print("\n2. Testing login failure logging...")
    
    # Count current auth logs
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM db_activity_logs WHERE action_type = 'AUTH_LOGIN'")
    initial_count = cursor.fetchone()['count']
    conn.close()
    
    # Attempt invalid login
    result = auth_service.authenticate_user("nonexistent", "wrongpass")
    if "error" not in result:
        print("FAIL: Invalid login should return error")
        return False
    
    # Verify failure was logged
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM db_activity_logs WHERE action_type = 'AUTH_LOGIN'")
    final_count = cursor.fetchone()['count']
    conn.close()
    
    if final_count <= initial_count:
        print("FAIL: Login failure was not logged")
        return False
    
    print("PASS: Login failures are logged unconditionally")
    
    # 3. Test successful login logging
    print("\n3. Testing successful login logging...")
    
    initial_count = final_count
    
    # Valid login
    result = auth_service.authenticate_user("test_admin", "123456")
    if "error" in result:
        print(f"FAIL: Valid login failed: {result['error']}")
        return False
    
    # Verify success was logged
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM db_activity_logs WHERE action_type = 'AUTH_LOGIN'")
    final_count = cursor.fetchone()['count']
    conn.close()
    
    if final_count <= initial_count:
        print("FAIL: Login success was not logged")
        return False
    
    print("PASS: Login successes are logged unconditionally")
    
    # 4. Test token validation
    print("\n4. Testing token validation...")
    
    token = result["token"]
    user = auth_service.validate_token(token)
    
    if not user or user['username'] != 'test_admin':
        print("FAIL: Valid token not recognized")
        return False
    
    # Test invalid token
    invalid_user = auth_service.validate_token("invalid_token_123")
    if invalid_user is not None:
        print("FAIL: Invalid token was accepted")
        return False
    
    print("PASS: Token validation works correctly")
    
    # 5. Test role derivation from DB
    print("\n5. Testing role derivation from database...")
    
    if user['role'] != 'user':
        print(f"FAIL: Role should be 'user', got '{user['role']}'")
        return False
    
    # Test admin role (assuming admin user exists)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM users WHERE username = 'admin' AND role = 'admin'")
    admin_exists = cursor.fetchone()['count'] > 0
    conn.close()
    
    if admin_exists:
        admin_result = auth_service.authenticate_user("admin", "123456")
        if "error" not in admin_result:
            admin_user = auth_service.validate_token(admin_result["token"])
            if admin_user['role'] != 'admin':
                print(f"FAIL: Admin role should be 'admin', got '{admin_user['role']}'")
                return False
    
    print("PASS: Roles derived from database only")
    
    # 6. Test admin requirement
    print("\n6. Testing admin requirement...")
    
    # User token should not pass admin check
    admin_user = auth_service.require_admin(token)
    if admin_user is not None:
        print("FAIL: User token passed admin check")
        return False
    
    print("PASS: Admin requirement enforced correctly")
    
    # 7. Test registration logging
    print("\n7. Testing registration logging...")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM db_activity_logs WHERE action_type = 'AUTH_REGISTER'")
    reg_count = cursor.fetchone()['count']
    conn.close()
    
    if reg_count == 0:
        print("FAIL: Registration events not logged")
        return False
    
    print("PASS: Registration events are logged")
    
    # Cleanup
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE username = 'test_admin'")
    conn.commit()
    conn.close()
    
    print("\n=== AUTHENTICATION INVARIANTS TEST COMPLETE ===")
    print("PASS: All authentication invariants verified!")
    print("\nVerified:")
    print("- Registration never creates admin")
    print("- Login failures logged unconditionally")
    print("- Login successes logged unconditionally")
    print("- Token validation works correctly")
    print("- Roles derived from database only")
    print("- Admin requirement enforced")
    print("- Registration events logged")
    print("\nAuthentication is now DAM-grade constitutional.")
    
    return True

if __name__ == "__main__":
    success = test_auth_invariants()
    sys.exit(0 if success else 1)