# Admin API endpoints - Read-only observability layer
from database import get_db_connection

def get_activity_logs(limit=100, offset=0, user_id=None, table_name=None, status=None, from_date=None, to_date=None):
    """Fetch activity logs with filtering for admin dashboard"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        # Build query with filters
        query = "SELECT * FROM db_activity_logs WHERE 1=1"
        params = []
        
        if user_id:
            query += " AND user_id = ?"
            params.append(user_id)
        if table_name:
            query += " AND table_name = ?"
            params.append(table_name)
        if status:
            query += " AND status = ?"
            params.append(status)
        if from_date:
            query += " AND timestamp >= ?"
            params.append(from_date)
        if to_date:
            query += " AND timestamp <= ?"
            params.append(to_date)
            
        # Get total count
        count_query = query.replace("SELECT *", "SELECT COUNT(*)")
        cursor.execute(count_query, params)
        total = cursor.fetchone()[0]
        
        # Get paginated results
        query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        logs = [dict(row) for row in cursor.fetchall()]
        
        return {"total": total, "logs": logs}
    finally:
        conn.close()

def get_violations(severity=None, user_id=None, table_name=None, limit=50):
    """Fetch violations with linked activity logs"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        query = """
            SELECT v.id, v.log_id, v.severity, v.reason,
                   l.timestamp, l.user_id, l.action_type, l.table_name, l.status
            FROM policy_violations v
            JOIN db_activity_logs l ON v.log_id = l.id
            WHERE 1=1
        """
        params = []
        
        if severity:
            query += " AND v.severity = ?"
            params.append(severity)
        if user_id:
            query += " AND l.user_id = ?"
            params.append(user_id)
        if table_name:
            query += " AND l.table_name = ?"
            params.append(table_name)
            
        query += " ORDER BY l.timestamp DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        violations = []
        for row in rows:
            violations.append({
                "id": row["id"],
                "log_id": row["log_id"],
                "severity": row["severity"],
                "reason": row["reason"],
                "activity": {
                    "timestamp": row["timestamp"],
                    "user_id": row["user_id"],
                    "action_type": row["action_type"],
                    "table_name": row["table_name"],
                    "status": row["status"]
                }
            })
        
        return {"violations": violations}
    finally:
        conn.close()

def get_user_activity(user_id, from_date=None, to_date=None):
    """Fetch all activity for specific user"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        # Get user info
        cursor.execute("SELECT id, role FROM users WHERE id = ?", (user_id,))
        user_row = cursor.fetchone()
        if not user_row:
            return {"error": "User not found"}
        
        user = {"id": user_row["id"], "role": user_row["role"]}
        
        # Get user activity
        query = "SELECT timestamp, action_type, table_name, status FROM db_activity_logs WHERE user_id = ?"
        params = [user_id]
        
        if from_date:
            query += " AND timestamp >= ?"
            params.append(from_date)
        if to_date:
            query += " AND timestamp <= ?"
            params.append(to_date)
            
        query += " ORDER BY timestamp DESC"
        
        cursor.execute(query, params)
        activity = [dict(row) for row in cursor.fetchall()]
        
        return {"user": user, "activity": activity}
    finally:
        conn.close()

def get_policies():
    """Fetch all DAM policies for transparency"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT role, action_type, table_name, allowed, policy_note FROM dam_policies ORDER BY role, table_name, action_type")
        rows = cursor.fetchall()
        
        policies = []
        for row in rows:
            policies.append({
                "role": row["role"],
                "action_type": row["action_type"],
                "table_name": row["table_name"],
                "allowed": bool(row["allowed"]),
                "policy_note": row["policy_note"]
            })
        
        return {"policies": policies}
    finally:
        conn.close()

def get_system_health():
    """Fetch system health metrics"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        # Get latest log timestamp
        cursor.execute("SELECT MAX(timestamp) FROM db_activity_logs")
        last_log = cursor.fetchone()[0]
        
        # Get counts
        cursor.execute("SELECT COUNT(*) FROM db_activity_logs")
        activity_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM policy_violations")
        violation_count = cursor.fetchone()[0]
        
        return {
            "last_log_timestamp": last_log,
            "activity_log_count": activity_count,
            "violation_count": violation_count,
            "db_status": "CONNECTED",
            "logging_status": "OPERATIONAL"
        }
    finally:
        conn.close()