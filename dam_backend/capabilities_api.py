# Capabilities API - Declare attemptable actions (no enforcement)
from database import get_db_connection
from datetime import datetime

def get_user_capabilities(user_id, user_role):
    """
    Declare what actions user may attempt (not what will succeed)
    Pure declarative data - no enforcement logic
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        # Get all monitored tables
        cursor.execute("SELECT table_name FROM monitored_tables")
        tables = [row['table_name'] for row in cursor.fetchall()]
        
        # Get policies for this role
        cursor.execute("""
            SELECT action_type, table_name, allowed, policy_note 
            FROM dam_policies 
            WHERE role = ?
        """, (user_role,))
        policies = cursor.fetchall()
        
        # Build policy lookup
        policy_map = {}
        for policy in policies:
            key = (policy['action_type'], policy['table_name'])
            policy_map[key] = {
                'allowed': bool(policy['allowed']),
                'note': policy['policy_note']
            }
        
        # Generate capabilities matrix
        capabilities = []
        action_types = ['read', 'INSERT', 'UPDATE', 'DELETE']
        
        for table in tables:
            for action in action_types:
                # Convert to match database case
                action_db = action.upper() if action != 'read' else 'READ'
                key = (action_db, table)
                policy = policy_map.get(key)
                
                if policy:
                    # Explicit policy exists
                    capabilities.append({
                        'action_type': action,
                        'table_name': table,
                        'attemptable': policy['allowed'],
                        'note': policy['note'] if policy['allowed'] else f"Policy restricts {action} on {table}"
                    })
                else:
                    # No policy = default deny (but still attemptable)
                    capabilities.append({
                        'action_type': action,
                        'table_name': table,
                        'attemptable': False,
                        'note': f"No policy defined for {action} on {table}"
                    })
        
        return {
            'user': {
                'id': user_id,
                'role': user_role
            },
            'capabilities': capabilities,
            'generated_at': datetime.now().isoformat()
        }
        
    finally:
        conn.close()