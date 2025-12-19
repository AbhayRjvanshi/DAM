// API Client - Handles all backend communication
class APIClient {
    constructor() {
        this.baseURL = 'http://127.0.0.1:5000';
    }
    
    getAuthHeaders() {
        const token = localStorage.getItem('session_token');
        return {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
        };
    }
    
    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const config = {
            headers: this.getAuthHeaders(),
            ...options
        };
        
        try {
            const response = await fetch(url, config);
            const data = await response.json();
            
            if (response.status === 401) {
                // Token expired or invalid
                localStorage.removeItem('session_token');
                localStorage.removeItem('user_role');
                window.location.href = 'index.html';
                return null;
            }
            
            return { success: response.ok, data, status: response.status };
        } catch (error) {
            return { success: false, error: error.message };
        }
    }
    
    // Authentication
    async login(username, password) {
        return await fetch(`${this.baseURL}/api/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
    }
    
    async register(username, password) {
        return await fetch(`${this.baseURL}/api/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
    }
    
    async getMe() {
        return this.request('/api/me');
    }
    
    // User endpoints
    async getCapabilities() {
        return this.request('/api/capabilities');
    }
    
    async submitAction(actionType, targetTable, actionData = {}) {
        return this.request('/api/db-action', {
            method: 'POST',
            body: JSON.stringify({
                action_type: actionType,
                target_table: targetTable,
                action_data: actionData
            })
        });
    }
    
    async getMyActivity(limit = 50) {
        return this.request(`/api/my-activity?limit=${limit}`);
    }
    
    // Admin endpoints
    async getActivityLogs(filters = {}) {
        const params = new URLSearchParams(filters);
        return this.request(`/api/admin/activity-logs?${params}`);
    }
    
    async getViolations(filters = {}) {
        const params = new URLSearchParams(filters);
        return this.request(`/api/admin/violations?${params}`);
    }
    
    async getUserActivity(userId, filters = {}) {
        const params = new URLSearchParams(filters);
        return this.request(`/api/admin/users/${userId}/activity?${params}`);
    }
    
    async getPolicies() {
        return this.request('/api/admin/policies');
    }
    
    async getSystemHealth() {
        return this.request('/api/admin/system-health');
    }
}

// Global API instance
const api = new APIClient();