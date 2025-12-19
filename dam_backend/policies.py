# Policy lookup helpers - REAL IMPLEMENTATION (lookup_user) + STUBS
from database import execute_query_one

def lookup_user(user_id):
    """
    REAL implementation replacing stub.
    Must preserve exact stub contract.
    """
    query = """
        SELECT id, username, role
        FROM users
        WHERE id = ?
    """
    
    row = execute_query_one(query, (user_id,))
    
    if row is None:
        return None
    
    return {
        'id': row['id'],
        'username': row['username'],
        'role': row['role']
    }

def lookup_monitored_table(table_name):
    """
    REAL implementation replacing stub.
    Must preserve exact stub contract.
    """
    query = """
        SELECT table_name, sensitivity_level
        FROM monitored_tables
        WHERE table_name = ?
    """
    
    row = execute_query_one(query, (table_name,))
    
    if row is None:
        return None
    
    return {
        'table_name': row['table_name'],
        'sensitivity_level': row['sensitivity_level']
    }

def lookup_policy_rule(user_role, action_type, table_name):
    """
    REAL implementation replacing stub.
    Must preserve exact return contract.
    """
    query = """
        SELECT allowed, policy_note
        FROM dam_policies
        WHERE role = ?
          AND action_type = ?
          AND table_name = ?
    """
    
    row = execute_query_one(query, (user_role, action_type, table_name))
    
    if row is None:
        return None
    
    return {
        'allowed': row['allowed'],
        'policy_note': row['policy_note']
    }

def generate_action_summary(action_type, table_name, action_data):
    """
    STUB: Direct translation of GenerateActionSummary from pseudocode
    Generate human-readable description of the action
    """
    return f"{action_type} on {table_name}"