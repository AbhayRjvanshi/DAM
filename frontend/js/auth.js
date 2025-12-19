// Authentication Controller - No enforcement, only identity + routing
class AuthController {
    constructor() {
        this.checkExistingSession();
    }
    
    async checkExistingSession() {
        const token = localStorage.getItem('session_token');
        
        if (token) {
            // Verify token with backend and get authoritative role
            try {
                const response = await api.getMe();
                if (response.success) {
                    // Redirect based on backend-provided role
                    if (response.data.role === 'admin') {
                        window.location.href = 'admin.html';
                    } else {
                        window.location.href = 'user.html';
                    }
                } else {
                    // Token invalid, clear and stay on login
                    localStorage.removeItem('session_token');
                }
            } catch (error) {
                // Network error, clear token
                localStorage.removeItem('session_token');
            }
        }
    }
    
    showError(message) {
        const errorDiv = document.getElementById('error');
        errorDiv.textContent = message;
        errorDiv.style.color = '#e74c3c';
        errorDiv.style.display = 'block';
    }
    
    showSuccess(message) {
        const errorDiv = document.getElementById('error');
        errorDiv.textContent = message;
        errorDiv.style.color = '#27ae60';
        errorDiv.style.display = 'block';
    }
    
    async login() {
        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;
        
        if (!username || !password) {
            this.showError('Username and password required');
            return;
        }
        
        try {
            const response = await api.login(username, password);
            const data = await response.json();
            
            if (data.token) {
                // Store only token - never trust role from frontend
                localStorage.setItem('session_token', data.token);
                
                // Get authoritative role from /api/me
                const meResponse = await api.getMe();
                if (meResponse.success) {
                    // Role-based routing (not enforcement)
                    if (meResponse.data.role === 'admin') {
                        window.location.href = 'admin.html';
                    } else {
                        window.location.href = 'user.html';
                    }
                } else {
                    this.showError('Failed to verify session');
                }
            } else {
                this.showError(data.error || 'Login failed');
            }
        } catch (error) {
            this.showError('Network error: ' + error.message);
        }
    }
    
    async register() {
        const username = document.getElementById('regUsername').value;
        const password = document.getElementById('regPassword').value;
        
        if (!username || !password) {
            this.showError('Username and password required');
            return;
        }
        
        try {
            const response = await api.register(username, password);
            const data = await response.json();
            
            if (data.success) {
                this.showSuccess(`User registered with ID: ${data.user_id}. You can now login.`);
                // Switch to login form
                document.getElementById('registerForm').style.display = 'none';
                document.getElementById('loginForm').style.display = 'block';
            } else {
                this.showError(data.error || 'Registration failed');
            }
        } catch (error) {
            this.showError('Network error: ' + error.message);
        }
    }
    
    logout() {
        localStorage.removeItem('session_token');
        window.location.href = 'index.html';
    }
}

// Global auth instance
const auth = new AuthController();