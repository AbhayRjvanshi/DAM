# DAM Web Server - Flask API for frontend
from flask import Flask, request, jsonify, render_template_string, render_template
from flask_cors import CORS
from dam_processor import process_database_action
from admin_api import get_activity_logs, get_violations, get_user_activity, get_policies, get_system_health
from auth_service import auth_service

app = Flask(__name__)
# Strict CORS - no wildcards with credentials
CORS(app, origins=["http://127.0.0.1:5500"], 
     allow_headers=["Authorization", "Content-Type"],
     methods=["GET", "POST"],
     supports_credentials=True)

@app.route('/api/login', methods=['POST'])
def login():
    """Constitutional authentication endpoint"""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    result = auth_service.authenticate_user(username, password)
    
    if "error" in result:
        return jsonify(result), 401
    
    return jsonify(result)

@app.route('/api/register', methods=['POST'])
def register():
    """Constitutional user registration - never creates admin"""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    result = auth_service.register_user(username, password)
    
    if "error" in result:
        return jsonify(result), 400
    
    return jsonify(result)

def require_auth():
    """Constitutional authentication check"""
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return None
    
    token = auth_header.split(' ')[1]
    return auth_service.validate_token(token)

def require_admin():
    """Constitutional admin authorization check"""
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return None
    
    token = auth_header.split(' ')[1]
    return auth_service.require_admin(token)

# User endpoints
@app.route('/api/db-action', methods=['POST'])
def db_action():
    """Process database action through DAM"""
    user = require_auth()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    
    data = request.json
    data['user_id'] = user['id']  # Ensure user_id matches session
    
    response = process_database_action(data)
    return jsonify(response)

@app.route('/api/me')
def get_me():
    """Get current user context"""
    user = require_auth()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    
    return jsonify({
        "user_id": user['id'],
        "username": user['username'],
        "role": user['role']
    })

@app.route('/api/capabilities')
def get_capabilities():
    """Get user's attemptable actions (not enforcement)"""
    user = require_auth()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    
    from capabilities_api import get_user_capabilities
    capabilities = get_user_capabilities(user['id'], user['role'])
    return jsonify(capabilities)

@app.route('/api/my-activity')
def user_activity_logs():
    """Get user's own activity logs"""
    user = require_auth()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    
    # Force scope to self
    logs = get_activity_logs(
        limit=int(request.args.get('limit', 50)),
        offset=int(request.args.get('offset', 0)),
        user_id=user['id']  # Force to own logs only
    )
    return jsonify(logs)

# Admin endpoints
@app.route('/api/admin/activity-logs')
def admin_activity_logs():
    """Admin: Get all activity logs with filtering"""
    admin = require_admin()
    if not admin:
        return jsonify({"error": "Admin access required"}), 403
    
    logs = get_activity_logs(
        limit=int(request.args.get('limit', 100)),
        offset=int(request.args.get('offset', 0)),
        user_id=request.args.get('user_id'),
        table_name=request.args.get('table_name'),
        status=request.args.get('status'),
        from_date=request.args.get('from'),
        to_date=request.args.get('to')
    )
    return jsonify(logs)

@app.route('/api/admin/violations')
def admin_violations():
    """Admin: Get violations with filtering"""
    admin = require_admin()
    if not admin:
        return jsonify({"error": "Admin access required"}), 403
    
    violations = get_violations(
        severity=request.args.get('severity'),
        user_id=request.args.get('user_id'),
        table_name=request.args.get('table_name'),
        limit=int(request.args.get('limit', 50))
    )
    return jsonify(violations)

@app.route('/api/admin/users/<int:user_id>/activity')
def admin_user_activity(user_id):
    """Admin: Get specific user's activity"""
    admin = require_admin()
    if not admin:
        return jsonify({"error": "Admin access required"}), 403
    
    activity = get_user_activity(
        user_id=user_id,
        from_date=request.args.get('from'),
        to_date=request.args.get('to')
    )
    return jsonify(activity)

@app.route('/api/admin/policies')
def admin_policies():
    """Admin: Get all policies"""
    admin = require_admin()
    if not admin:
        return jsonify({"error": "Admin access required"}), 403
    
    policies = get_policies()
    return jsonify(policies)

@app.route('/api/admin/system-health')
def admin_system_health():
    """Admin: Get system health metrics"""
    admin = require_admin()
    if not admin:
        return jsonify({"error": "Admin access required"}), 403
    
    health = get_system_health()
    return jsonify(health)

# Frontend routes
@app.route('/dashboard/admin')
def admin_dashboard():
    """Admin dashboard route"""
    return render_template('admin_dashboard.html')

@app.route('/dashboard/user')
def user_dashboard():
    """User dashboard route"""
    return render_template('user_dashboard.html')

@app.route('/')
def index():
    """Landing page with login"""
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>DAM System</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .container { max-width: 400px; margin: 0 auto; }
            input, button { padding: 10px; margin: 5px 0; width: 100%; }
            button { background: #007cba; color: white; border: none; cursor: pointer; }
            .error { color: red; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>DAM System</h1>
            <div id="error" class="error"></div>
            
            <div id="loginForm">
                <h2>Login</h2>
                <input type="text" id="username" placeholder="Username" />
                <input type="password" id="password" placeholder="Password" />
                <button onclick="login()">Login</button>
                <p><a href="#" onclick="showRegister()">Register new user account</a></p>
            </div>
            
            <div id="registerForm" style="display:none;">
                <h2>Register</h2>
                <input type="text" id="regUsername" placeholder="Username" />
                <input type="password" id="regPassword" placeholder="Password" />
                <button onclick="register()">Register</button>
                <p><a href="#" onclick="showLogin()">Back to login</a></p>
            </div>
        </div>
        
        <script>
            function showRegister() {
                document.getElementById('loginForm').style.display = 'none';
                document.getElementById('registerForm').style.display = 'block';
                document.getElementById('error').textContent = '';
            }
            
            function showLogin() {
                document.getElementById('registerForm').style.display = 'none';
                document.getElementById('loginForm').style.display = 'block';
                document.getElementById('error').textContent = '';
            }
            
            async function login() {
                const username = document.getElementById('username').value;
                const password = document.getElementById('password').value;
                
                const response = await fetch('/api/login', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({username: username, password: password})
                });
                
                const data = await response.json();
                if (data.token) {
                    localStorage.setItem('session_token', data.token);
                    localStorage.setItem('user_role', data.role);
                    
                    if (data.role === 'admin') {
                        window.location.href = '/dashboard/admin';
                    } else {
                        window.location.href = '/dashboard/user';
                    }
                } else {
                    document.getElementById('error').textContent = data.error;
                }
            }
            
            async function register() {
                const username = document.getElementById('regUsername').value;
                const password = document.getElementById('regPassword').value;
                
                const response = await fetch('/api/register', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({username: username, password: password})
                });
                
                const data = await response.json();
                if (data.success) {
                    document.getElementById('error').style.color = 'green';
                    document.getElementById('error').textContent = `User registered with ID: ${data.user_id}. You can now login.`;
                    showLogin();
                } else {
                    document.getElementById('error').textContent = data.error;
                }
            }
        </script>
    </body>
    </html>
    ''')

if __name__ == '__main__':
    app.run(debug=True, port=5000)