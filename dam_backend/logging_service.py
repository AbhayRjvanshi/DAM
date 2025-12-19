# Activity & violation logging - REAL IMPLEMENTATION
from database import get_db_connection

def insert_activity_log(log_entry):
    """
    REAL implementation replacing stub.
    Insert activity log record into db_activity_logs table.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        sql = """
            INSERT INTO db_activity_logs 
            (user_id, user_role, action_type, table_name, query_summary, status, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        cursor.execute(sql, (
            log_entry['user_id'],
            log_entry['user_role'], 
            log_entry['action_type'],
            log_entry['table_name'],
            log_entry['query_summary'],
            log_entry['status'],
            log_entry['timestamp']
        ))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def insert_violation_record(violation_record):
    """
    REAL implementation replacing stub.
    Insert violation record into policy_violations table.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        sql = """
            INSERT INTO policy_violations 
            (log_id, severity, reason)
            VALUES (?, ?, ?)
        """
        cursor.execute(sql, (
            violation_record['log_id'],
            violation_record['severity'],
            violation_record['reason']
        ))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()