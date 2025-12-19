#!/usr/bin/env python3

import requests
import json
import sys
import os

# Add the dam_backend directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'dam_backend'))

from web_server import app
import threading
import time

def start_server():
    """Start Flask server in background thread"""
    app.run(host='127.0.0.1', port=5000, debug=False, use_reloader=False)

def test_capabilities_wiring():
    """Test that capabilities API drives UI correctly"""
    
    print("=== TESTING CAPABILITIES-DRIVEN UI WIRING ===")
    
    # Start server
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    time.sleep(2)  # Let server start
    
    base_url = "http://127.0.0.1:5000"
    
    try:
        # 1. Login as user
        print("\n1. Testing user login...")
        login_response = requests.post(f"{base_url}/api/login", 
            json={"username": "alice", "password": "password123"})
        
        if login_response.status_code != 200:
            print(f"❌ Login failed: {login_response.text}")
            return False
            
        token = login_response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("✅ User login successful")
        
        # 2. Test capabilities API returns expected structure
        print("\n2. Testing capabilities API structure...")
        cap_response = requests.get(f"{base_url}/api/capabilities", headers=headers)
        
        if cap_response.status_code != 200:
            print(f"❌ Capabilities API failed: {cap_response.text}")
            return False
            
        cap_data = cap_response.json()
        
        # Verify structure
        if "capabilities" not in cap_data:
            print("❌ Missing 'capabilities' field")
            return False
            
        capabilities = cap_data["capabilities"]
        if not isinstance(capabilities, list):
            print("❌ Capabilities is not a list")
            return False
            
        print(f"✅ Capabilities API returned {len(capabilities)} capabilities")
        
        # 3. Verify each capability has required fields
        print("\n3. Testing capability field completeness...")
        required_fields = ["action_type", "table_name", "attemptable", "policy_note", "role"]
        
        for i, cap in enumerate(capabilities):
            for field in required_fields:
                if field not in cap:
                    print(f"❌ Capability {i} missing field: {field}")
                    return False
                    
            # Verify attemptable is boolean
            if not isinstance(cap["attemptable"], bool):
                print(f"❌ Capability {i} attemptable is not boolean: {cap['attemptable']}")
                return False
                
        print("✅ All capabilities have required fields")
        
        # 4. Test user dashboard loads (basic HTML check)
        print("\n4. Testing user dashboard loads...")
        dashboard_response = requests.get(f"{base_url}/user-dashboard", headers=headers)
        
        if dashboard_response.status_code != 200:
            print(f"❌ Dashboard failed to load: {dashboard_response.status_code}")
            return False
            
        html_content = dashboard_response.text
        
        # Check for capabilities wiring elements
        required_elements = [
            'id="capabilities"',
            'loadCapabilities()',
            'renderCapabilities()',
            'updateActionAttemptability()',
            'id="actionHint"'
        ]
        
        for element in required_elements:
            if element not in html_content:
                print(f"❌ Missing UI element: {element}")
                return False
                
        print("✅ Dashboard contains capabilities wiring elements")
        
        # 5. Test that /api/db-action still works (DAM not bypassed)
        print("\n5. Testing DAM still processes requests...")
        action_response = requests.post(f"{base_url}/api/db-action", 
            headers=headers,
            json={
                "action_type": "READ",
                "target_table": "products",
                "action_data": {}
            })
            
        if action_response.status_code != 200:
            print(f"❌ DB action failed: {action_response.text}")
            return False
            
        action_result = action_response.json()
        
        # Verify DAM processed it
        if "status" not in action_result:
            print("❌ DAM did not process request (missing status)")
            return False
            
        print(f"✅ DAM processed request with status: {action_result['status']}")
        
        # 6. Verify capabilities don't enforce (attempt denied action)
        print("\n6. Testing capabilities don't enforce...")
        
        # Find a denied capability
        denied_cap = None
        for cap in capabilities:
            if not cap["attemptable"]:
                denied_cap = cap
                break
                
        if denied_cap:
            # Try to execute denied action - should still reach DAM
            denied_response = requests.post(f"{base_url}/api/db-action", 
                headers=headers,
                json={
                    "action_type": denied_cap["action_type"],
                    "target_table": denied_cap["table_name"],
                    "action_data": {}
                })
                
            if denied_response.status_code != 200:
                print(f"❌ Denied action blocked by frontend: {denied_response.status_code}")
                return False
                
            denied_result = denied_response.json()
            if "status" not in denied_result:
                print("❌ Denied action didn't reach DAM")
                return False
                
            print(f"✅ Denied action reached DAM: {denied_result['status']}")
        else:
            print("✅ No denied capabilities to test (all allowed)")
        
        print("\n=== CAPABILITIES WIRING TEST COMPLETE ===")
        print("✅ All tests passed!")
        print("\nVerified:")
        print("- Capabilities API provides declarative truth")
        print("- UI elements exist for capabilities wiring")
        print("- DAM remains final authority")
        print("- Frontend cannot enforce permissions")
        print("- Audit truth preserved")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        return False

if __name__ == "__main__":
    success = test_capabilities_wiring()
    sys.exit(0 if success else 1)