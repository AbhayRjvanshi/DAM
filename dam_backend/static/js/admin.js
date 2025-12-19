// Admin Dashboard JS - Truth Controller (No Assumptions)
class AdminDashboard {
    constructor() {
        this.sessionToken = localStorage.getItem('session_token');
        this.currentPage = 'logs';
        this.init();
    }
    
    init() {
        if (!this.sessionToken) {
            this.redirectToLogin();
            return;
        }
        
        this.bindEvents();
        this.showPage('logs');
    }
    
    getAuthHeaders() {
        return {
            'Authorization': `Bearer ${this.sessionToken}`,
            'Content-Type': 'application/json'
        };
    }
    
    bindEvents() {
        // Navigation
        document.querySelectorAll('[data-page]').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const page = e.target.dataset.page;
                this.showPage(page);
            });
        });
        
        // Filters
        document.getElementById('filter-logs')?.addEventListener('click', () => this.loadActivityLogs());
        document.getElementById('filter-violations')?.addEventListener('click', () => this.loadViolations());
        document.getElementById('load-user-activity')?.addEventListener('click', () => this.loadUserActivity());
    }
    
    showPage(page) {
        // Update navigation state
        document.querySelectorAll('[data-page]').forEach(btn => btn.classList.remove('active'));
        document.querySelector(`[data-page="${page}"]`)?.classList.add('active');
        
        // Hide all pages
        document.querySelectorAll('[id^="page-"]').forEach(p => p.style.display = 'none');
        
        // Show selected page
        const pageElement = document.getElementById(`page-${page}`);
        if (pageElement) {
            pageElement.style.display = 'block';
            this.currentPage = page;
            
            // Load page data
            this.loadPageData(page);
        }
    }
    
    loadPageData(page) {
        switch(page) {
            case 'logs': this.loadActivityLogs(); break;
            case 'violations': this.loadViolations(); break;
            case 'policies': this.loadPolicies(); break;
            case 'capabilities': this.loadCapabilities(); break;
            case 'health': this.loadSystemHealth(); break;
        }
    }
    
    async makeRequest(url, options = {}) {
        this.showLoading(options.containerId);
        
        try {
            const response = await fetch(url, {
                headers: this.getAuthHeaders(),
                ...options
            });
            
            if (response.status === 403) {
                this.showError(options.containerId, 'Admin access required');
                return null;
            }
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            this.showError(options.containerId, `Request failed: ${error.message}`);
            return null;
        }
    }
    
    showLoading(containerId) {
        if (containerId) {
            document.getElementById(containerId).innerHTML = '<div class="loading">Loading...</div>';
        }
    }
    
    showError(containerId, message) {
        if (containerId) {
            document.getElementById(containerId).innerHTML = `<div class="error">Error: ${message}</div>`;
        }
    }
    
    showEmpty(containerId, message) {
        if (containerId) {
            document.getElementById(containerId).innerHTML = `<div class="empty-state">${message}</div>`;
        }
    }
    
    async loadActivityLogs() {
        const params = new URLSearchParams();
        
        // Get filter values (no assumptions about defaults)
        const userId = document.getElementById('filter-user')?.value;
        const table = document.getElementById('filter-table')?.value;
        const status = document.getElementById('filter-status')?.value;
        const from = document.getElementById('filter-from')?.value;
        const to = document.getElementById('filter-to')?.value;
        
        if (userId) params.append('user_id', userId);
        if (table) params.append('table_name', table);
        if (status) params.append('status', status);
        if (from) params.append('from', from);
        if (to) params.append('to', to);
        
        const data = await this.makeRequest(`/api/admin/activity-logs?${params}`, {
            containerId: 'logs-content'
        });
        
        if (!data) return;
        
        this.renderActivityLogs(data);
    }
    
    renderActivityLogs(data) {
        const container = document.getElementById('logs-content');
        
        if (!data.logs || data.logs.length === 0) {
            this.showEmpty('logs-content', 'No activity logs found');
            return;
        }
        
        let html = `<p>Total: ${data.total} logs</p><table>
            <tr><th>ID</th><th>Timestamp</th><th>User</th><th>Role</th><th>Action</th><th>Table</th><th>Status</th><th>Summary</th></tr>`;
        
        data.logs.forEach(log => {
            html += `<tr>
                <td>${log.id}</td>
                <td>${log.timestamp}</td>
                <td>${log.user_id}</td>
                <td>${log.user_role}</td>
                <td>${log.action_type}</td>
                <td>${log.table_name}</td>
                <td class="status-${log.status}">${log.status}</td>
                <td>${log.query_summary}</td>
            </tr>`;
        });
        html += '</table>';
        
        container.innerHTML = html;
    }
    
    async loadViolations() {
        const params = new URLSearchParams();
        
        const severity = document.getElementById('violation-severity')?.value;
        const userId = document.getElementById('violation-user')?.value;
        
        if (severity) params.append('severity', severity);
        if (userId) params.append('user_id', userId);
        
        const data = await this.makeRequest(`/api/admin/violations?${params}`, {
            containerId: 'violations-content'
        });
        
        if (!data) return;
        
        this.renderViolations(data);
    }
    
    renderViolations(data) {
        const container = document.getElementById('violations-content');
        
        if (!data.violations || data.violations.length === 0) {
            this.showEmpty('violations-content', 'No violations found');
            return;
        }
        
        let html = '<table><tr><th>ID</th><th>Severity</th><th>User</th><th>Action</th><th>Table</th><th>Timestamp</th><th>Reason</th></tr>';
        
        data.violations.forEach(v => {
            html += `<tr class="severity-${v.severity}">
                <td>${v.id}</td>
                <td>${v.severity}</td>
                <td>${v.activity.user_id}</td>
                <td>${v.activity.action_type}</td>
                <td>${v.activity.table_name}</td>
                <td>${v.activity.timestamp}</td>
                <td>${v.reason}</td>
            </tr>`;
        });
        html += '</table>';
        
        container.innerHTML = html;
    }
    
    async loadUserActivity() {
        const userId = document.getElementById('user-id')?.value;
        if (!userId) {
            this.showError('users-content', 'User ID required');
            return;
        }
        
        const params = new URLSearchParams();
        const from = document.getElementById('user-from')?.value;
        const to = document.getElementById('user-to')?.value;
        
        if (from) params.append('from', from);
        if (to) params.append('to', to);
        
        const data = await this.makeRequest(`/api/admin/users/${userId}/activity?${params}`, {
            containerId: 'users-content'
        });
        
        if (!data) return;
        
        this.renderUserActivity(data);
    }
    
    renderUserActivity(data) {
        const container = document.getElementById('users-content');
        
        if (data.error) {
            this.showError('users-content', data.error);
            return;
        }
        
        if (!data.activity || data.activity.length === 0) {
            container.innerHTML = `<h3>User ${data.user.id} (${data.user.role})</h3>
                <div class="empty-state">No activity found for this user</div>`;
            return;
        }
        
        let html = `<h3>User ${data.user.id} (${data.user.role})</h3>
            <table><tr><th>Timestamp</th><th>Action</th><th>Table</th><th>Status</th></tr>`;
        
        data.activity.forEach(a => {
            html += `<tr>
                <td>${a.timestamp}</td>
                <td>${a.action_type}</td>
                <td>${a.table_name}</td>
                <td class="status-${a.status}">${a.status}</td>
            </tr>`;
        });
        html += '</table>';
        
        container.innerHTML = html;
    }
    
    async loadPolicies() {
        const data = await this.makeRequest('/api/admin/policies', {
            containerId: 'policies-content'
        });
        
        if (!data) return;
        
        this.renderPolicies(data);
    }
    
    renderPolicies(data) {
        const container = document.getElementById('policies-content');
        
        if (!data.policies || data.policies.length === 0) {
            this.showEmpty('policies-content', 'No policies found');
            return;
        }
        
        let html = '<table><tr><th>Role</th><th>Action</th><th>Table</th><th>Allowed</th><th>Note</th></tr>';
        
        data.policies.forEach(p => {
            html += `<tr>
                <td>${p.role}</td>
                <td>${p.action_type}</td>
                <td>${p.table_name}</td>
                <td>${p.allowed ? 'YES' : 'NO'}</td>
                <td>${p.policy_note}</td>
            </tr>`;
        });
        html += '</table>';
        
        container.innerHTML = html;
    }
    
    async loadCapabilities() {
        const data = await this.makeRequest('/api/capabilities', {
            containerId: 'capabilities-content'
        });
        
        if (!data) return;
        
        this.renderCapabilities(data);
    }
    
    renderCapabilities(data) {
        const container = document.getElementById('capabilities-content');
        
        if (!data.capabilities || data.capabilities.length === 0) {
            this.showEmpty('capabilities-content', 'No capabilities declared');
            return;
        }
        
        let html = '<table><tr><th>Role</th><th>Action Type</th><th>Table Name</th><th>Attemptable</th><th>Policy Note</th><th>Generated At</th></tr>';
        
        data.capabilities.forEach(c => {
            const attemptableClass = c.attemptable ? 'attemptable-yes' : 'attemptable-no';
            html += `<tr>
                <td>${c.role}</td>
                <td>${c.action_type}</td>
                <td>${c.table_name}</td>
                <td class="${attemptableClass}">${c.attemptable ? 'YES' : 'NO'}</td>
                <td>${c.policy_note || ''}</td>
                <td>${c.generated_at || ''}</td>
            </tr>`;
        });
        html += '</table>';
        
        container.innerHTML = html;
    }
    
    async loadSystemHealth() {
        const data = await this.makeRequest('/api/admin/system-health', {
            containerId: 'health-content'
        });
        
        if (!data) return;
        
        this.renderSystemHealth(data);
    }
    
    renderSystemHealth(data) {
        const container = document.getElementById('health-content');
        
        const html = `
            <div>
                <h3>Database Status</h3>
                <p>Connection: <span class="health-${data.db_status === 'CONNECTED' ? 'good' : 'bad'}">${data.db_status}</span></p>
                <p>Logging: <span class="health-${data.logging_status === 'OPERATIONAL' ? 'good' : 'bad'}">${data.logging_status}</span></p>
                
                <h3>Activity Metrics</h3>
                <p>Total Activity Logs: ${data.activity_log_count}</p>
                <p>Total Violations: ${data.violation_count}</p>
                <p>Last Log: ${data.last_log_timestamp || 'None'}</p>
            </div>
        `;
        
        container.innerHTML = html;
    }
    
    logout() {
        localStorage.removeItem('session_token');
        localStorage.removeItem('user_role');
        this.redirectToLogin();
    }
    
    redirectToLogin() {
        window.location.href = '/';
    }
}

// Initialize dashboard when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new AdminDashboard();
});