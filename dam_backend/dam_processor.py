# ProcessDatabaseAction implementation
from policies import lookup_user, lookup_monitored_table, lookup_policy_rule, generate_action_summary
from db import execute_database_action
from violations import detect_violation, classify_violation_severity, generate_violation_reason
from logging_service import insert_activity_log, insert_violation_record
from utils import log_failed_auth
from datetime import datetime

def process_database_action(request):
    """
    Direct translation of ProcessDatabaseAction from pseudocode
    Main entry point for all database actions through the DAM backend
    """
    
    # Initialize default DAM state
    action_status = "DENIED_NOT_EXECUTED"
    error_message = None
    classified_action = None
    execution_succeeded = False
    execution_result = None
    policy_note = ""
    policy_allows = False  # Fix 2: Initialize policy_allows upfront
    user = None           # Fix 1: Defensive initialization of user
    timestamp_action = datetime.now().isoformat()
    
    # ================== STEP 1: VALIDATE REQUEST ==================
    if not request or not isinstance(request, dict):
        error_message = "Invalid request format"
        classified_action = {
            'user_id': 0,
            'user_role': 'unknown',
            'action_type': 'UNKNOWN',
            'target_table': 'unknown',
            'sensitivity_level': 'UNKNOWN',
            'query_summary': 'Invalid request format',
            'timestamp': timestamp_action
        }
    elif not request.get('user_id') or not request.get('action_type') or not request.get('target_table'):
        error_message = "Missing required fields"
        classified_action = {
            'user_id': request.get('user_id', 0),
            'user_role': 'unknown',
            'action_type': str(request.get('action_type', 'UNKNOWN')).upper(),
            'target_table': str(request.get('target_table', 'unknown')).lower(),
            'sensitivity_level': 'UNKNOWN',
            'query_summary': 'Missing required fields',
            'timestamp': timestamp_action
        }
    
    # =============== STEP 2: AUTHENTICATE USER ==================
    if classified_action is None:
        user = lookup_user(request['user_id'])
        
        if user is None:
            log_failed_auth(request['user_id'])
            error_message = "User not found or deleted"
            classified_action = {
                'user_id': request['user_id'],
                'user_role': 'unknown',
                'action_type': str(request['action_type']).upper(),
                'target_table': str(request['target_table']).lower(),
                'sensitivity_level': 'UNKNOWN',
                'query_summary': f"Authentication failed for user {request['user_id']}",
                'timestamp': timestamp_action
            }
    
    # ============== STEP 3: CLASSIFY THE ACTION ==================
    if classified_action is None and error_message is None:
        user_role = user['role'] if user else 'unknown'
        action_type = str(request['action_type']).upper()
        target_table = str(request['target_table']).lower()
        
        if action_type not in ('READ', 'INSERT', 'UPDATE', 'DELETE'):
            error_message = "Invalid action type"
            classified_action = {
                'user_id': user['id'],
                'user_role': user_role,
                'action_type': action_type,
                'target_table': target_table,
                'sensitivity_level': 'UNKNOWN',
                'query_summary': f"Invalid action type: {action_type}",
                'timestamp': timestamp_action
            }
        else:
            monitored_table = lookup_monitored_table(target_table)
            
            if monitored_table is None:
                error_message = "Table not in monitored scope"
                classified_action = {
                    'user_id': user['id'],
                    'user_role': user_role,
                    'action_type': action_type,
                    'target_table': target_table,
                    'sensitivity_level': 'UNKNOWN',
                    'query_summary': f"Unmonitored table access attempt: {target_table}",
                    'timestamp': timestamp_action
                }
            else:
                action_data = request.get('action_data', {})
                query_summary = generate_action_summary(action_type, target_table, action_data)
                
                classified_action = {
                    'user_id': user['id'],
                    'user_role': user_role,
                    'action_type': action_type,
                    'target_table': target_table,
                    'sensitivity_level': monitored_table['sensitivity_level'],
                    'query_summary': query_summary,
                    'timestamp': timestamp_action
                }
    
    # ============== STEP 4: EVALUATE POLICY ==================
    # Fix 2: Explicit policy eligibility gate
    is_valid_action = (
        classified_action is not None
        and error_message is None
        and classified_action['sensitivity_level'] != 'UNKNOWN'
    )
    
    if is_valid_action:
        policy_rule = lookup_policy_rule(classified_action['user_role'], classified_action['action_type'], classified_action['target_table'])
        
        if policy_rule is None:
            policy_allows = False
            policy_note = "No policy rule found; default deny"
        elif policy_rule['allowed'] == 1:
            policy_allows = True
            policy_note = policy_rule.get('policy_note', '')
        elif policy_rule['allowed'] == 0:
            policy_allows = False
            policy_note = policy_rule.get('policy_note', '')
        else:
            policy_allows = False
            policy_note = "Invalid policy configuration"
    else:
        policy_allows = False
    
    # ============== STEP 5: EXECUTION DECISION ==================
    if policy_allows:
        try:
            execution_result = execute_database_action(
                classified_action['action_type'],
                classified_action['target_table'],
                request.get('action_data', {})
            )
            execution_succeeded = True
            
        except Exception as database_exception:
            execution_result = None
            execution_succeeded = False
            error_message = str(database_exception)
        
        is_violation = detect_violation(classified_action, execution_succeeded)
        
        if is_violation:
            action_status = "VIOLATION_FLAGGED"
        else:
            action_status = "ALLOWED_EXECUTED"
    else:
        action_status = "DENIED_NOT_EXECUTED"
    
    # ============== STEP 6: ACTIVITY LOGGING ==================
    # Fix 1: Safety guarantee - classified_action must never be None before logging
    if classified_action is None:
        classified_action = {
            'user_id': 0,
            'user_role': 'unknown',
            'action_type': 'UNKNOWN',
            'target_table': 'unknown',
            'sensitivity_level': 'UNKNOWN',
            'query_summary': 'Unclassified internal DAM error',
            'timestamp': timestamp_action
        }
    
    status_mapping = {
        "ALLOWED_EXECUTED": "ALLOWED",
        "DENIED_NOT_EXECUTED": "DENIED",
        "VIOLATION_FLAGGED": "POLICY_VIOLATION"
    }
    
    log_entry = {
        'user_id': classified_action['user_id'],
        'user_role': classified_action['user_role'],
        'action_type': classified_action['action_type'],
        'table_name': classified_action['target_table'],
        'query_summary': classified_action['query_summary'],
        'status': status_mapping.get(action_status, action_status),
        'timestamp': timestamp_action
    }
    
    log_id = insert_activity_log(log_entry)
    
    # ============== STEP 7: VIOLATION RECORDING (IF APPLICABLE) ==================
    if action_status == "VIOLATION_FLAGGED":
        violation_severity = classify_violation_severity(classified_action)
        violation_reason = generate_violation_reason(classified_action, True)
        
        violation_record = {
            'log_id': log_id,
            'severity': violation_severity,
            'reason': violation_reason
        }
        
        insert_violation_record(violation_record)
    
    # ============== STEP 8: PREPARE RESPONSE ==================
    if action_status == "DENIED_NOT_EXECUTED":
        return {
            "status": "DENIED_NOT_EXECUTED",
            "error_message": error_message or "Action denied by DAM policy",
            "policy_note": policy_note
        }
        
    elif action_status == "ALLOWED_EXECUTED":
        if execution_succeeded:
            return {
                "status": "ALLOWED_EXECUTED",
                "result": execution_result,
                "message": "Action executed successfully"
            }
        else:
            return {
                "status": "ALLOWED_EXECUTED",
                "error_message": error_message,
                "message": "Action was allowed but database operation failed"
            }
        
    elif action_status == "VIOLATION_FLAGGED":
        return {
            "status": "VIOLATION_FLAGGED",
            "result": execution_result,
            "message": "Action executed but flagged for admin review"
        }
    
    return {"error": "Unexpected processing state"}