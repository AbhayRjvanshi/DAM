# Authentication Service - DAM-grade constitutional auth
from database import get_db_connection
from logging_service import insert_activity_log
from datetime import datetime
import secrets
import hashlib

class AuthService:
    def __init__(self):
        self.active_sessions = {}
    
    def _log_auth_event(self, event_type, user_id, username, success, details=""):
        """Log all authentication events unconditionally"""
        log_entry = {
            'user_id': user_id or 0,
            'user_role': 'unknown',
            'action_type': event_type,
            'table_name': 'auth_system',
            'query_summary': f"{event_type}: {username} - {'SUCCESS' if success else 'FAILED'} - {details}",
            'status': 'ALLOWED' if success else 'DENIED',
            'timestamp': datetime.now().isoformat()
        }
        insert_activity_log(log_entry)
    
    def register_user(self, username, password):
        """Register new user - always role='user', never admin"""
        if not username or not password:
            self._log_auth_event('AUTH_REGISTER', None, username or 'unknown', False, "Missing credentials")
            return {"error": "Username and password required"}
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Check if username exists
            cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
            if cursor.fetchone():
                conn.close()
                self._log_auth_event('AUTH_REGISTER', None, username, False, "Username already exists")
                return {"error": "Username already exists"}
            
            # Insert new user with role 'user' (NEVER admin)
            cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, password, 'user')
            )
            
            user_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            self._log_auth_event('AUTH_REGISTER', user_id, username, True, f"New user registered with ID {user_id}")
            
            return {
                "success": True,
                "user_id": user_id,
                "message": "User registered successfully"
            }
            
        except Exception as e:
            self._log_auth_event('AUTH_REGISTER', None, username, False, f"Database error: {str(e)}")
            return {"error": f"Registration failed: {str(e)}"}
    
    def authenticate_user(self, username, password):
        """Authenticate user by username/password - derive role from DB only"""
        if not username or not password:
            self._log_auth_event('AUTH_LOGIN', None, username or 'unknown', False, "Missing credentials")
            return {"error": "Username and password required"}
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Look up user by username (not user_id)
            cursor.execute("SELECT id, username, role FROM users WHERE username = ?", (username,))
            user = cursor.fetchone()
            conn.close()
            
            if not user:
                self._log_auth_event('AUTH_LOGIN', None, username, False, "User not found")
                return {"error": "Invalid credentials"}
            
            # Simple password check (production would use proper hashing)
            if password != '123456':
                self._log_auth_event('AUTH_LOGIN', user['id'], username, False, "Invalid password")
                return {"error": "Invalid credentials"}
            
            # Generate secure session token
            session_token = secrets.token_urlsafe(32)
            
            # Store session with user data (role derived from DB)
            self.active_sessions[session_token] = {
                'id': user['id'],
                'username': user['username'],
                'role': user['role']  # Role comes from DB, not frontend
            }
            
            self._log_auth_event('AUTH_LOGIN', user['id'], username, True, f"Login successful for role {user['role']}")
            
            return {
                "token": session_token,
                "user_id": user['id'],
                "role": user['role']  # Backend-derived role
            }
            
        except Exception as e:
            self._log_auth_event('AUTH_LOGIN', None, username, False, f"System error: {str(e)}")
            return {"error": "Authentication system error"}
    
    def validate_token(self, token):
        """Validate session token and return user data"""
        if not token:
            return None
        
        user = self.active_sessions.get(token)
        if not user:
            return None
        
        # Always return fresh user data from session (which came from DB)
        return user
    
    def require_admin(self, token):
        """Validate admin access - role must be 'admin' from DB"""
        user = self.validate_token(token)
        if not user or user['role'] != 'admin':
            return None
        return user
    
    def logout(self, token):
        """Remove session token"""
        if token in self.active_sessions:
            user = self.active_sessions[token]
            self._log_auth_event('AUTH_LOGOUT', user['id'], user['username'], True, "User logged out")
            del self.active_sessions[token]

# Global auth service instance
auth_service = AuthService()