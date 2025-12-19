// Admin Dashboard Controller - Read-only constitutional ledger
class AdminDashboard {
    constructor() {
        this.currentUser = null;
        this.currentPage = 1;
        this.pageSize = 20;
        this.totalRecords = 0;
        this.init();
    }
    
    async init() {
        // Verify admin authentication
        if (!localStorage.getItem('session_token') || localStorage.getItem('user_role') !== 'admin') {
            window.location.href = 'index.html';
            return;
        }
        
        try {
            await this.loadUserContext();
            this.loadPageData('logs'); // Load default page
        } catch (error) {
            console.error('Admin dashboard initialization failed:', error);
            auth.logout();
        }
    }
    
    async loadUserContext() {
        const response = await api.getMe();
        if (response.success) {
            this.currentUser = response.data;
            document.getElementById('adminDisplay').textContent = 
                `${this.currentUser.username} (${this.currentUser.role})`;
        } else {
            throw new Error('Failed to load admin context');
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
    
    showLoading(containerId) {
        document.getElementById(containerId).innerHTML = '<div class="loading">Loading...</div>';
    }
    
    showError(containerId, message) {
        document.getElementById(containerId).innerHTML = `<div class="error">Error: ${message}</div>`;
    }
    
    showEmpty(containerId, message, subtitle = '') {
        const subtitleHtml = subtitle ? `<p>${subtitle}</p>` : '';
        document.getElementById(containerId).innerHTML = 
            `<div class="empty-state"><h3>${message}</h3>${subtitleHtml}</div>`;
    }
    
    clearFilters() {
        document.getElementById('filter-user').value = '';
        document.getElementById('filter-table').value = '';
        document.getElementById('filter-status').value = '';
        document.getElementById('filter-from').value = '';
        document.getElementById('filter-to').value = '';
        document.getElementById('filter-search').value = '';
        this.currentPage = 1;
        this.loadActivityLogs();
    }
    
    clearViolationFilters() {
        document.getElementById('violation-severity').value = '';
        document.getElementById('violation-user').value = '';
        this.loadViolations();
    }
    
    async loadActivityLogs(page = 1) {
        this.showLoading('logs-content');
        this.currentPage = page;
        
        const filters = {
            limit: this.pageSize,
            offset: (page - 1) * this.pageSize
        };
        
        const userId = document.getElementById('filter-user')?.value;
        const table = document.getElementById('filter-table')?.value;
        const status = document.getElementById('filter-status')?.value;
        const from = document.getElementById('filter-from')?.value;
        const to = document.getElementById('filter-to')?.value;
        const search = document.getElementById('filter-search')?.value;
        
        if (userId) filters.user_id = userId;
        if (table) filters.table_name = table;
        if (status) filters.status = status;
        if (from) filters.from = from;
        if (to) filters.to = to;
        if (search) filters.search = search;
        
        try {
            const response = await api.getActivityLogs(filters);
            if (response.success) {
                this.totalRecords = response.data.total || 0;
                this.renderActivityLogs(response.data);
                this.renderPagination('logs-pagination', this.totalRecords);
                this.renderStats(response.data);
            } else {
                this.showError('logs-content', response.error || 'Failed to load activity logs');
            }
        } catch (error) {
            this.showError('logs-content', error.message);
        }
    }
    
    renderActivityLogs(data) {
        const container = document.getElementById('logs-content');
        
        if (!data.logs || data.logs.length === 0) {
            this.showEmpty('logs-content', 'No Activity Logs Found', 
                'Try adjusting your filters or check back later for new activity.');
            document.getElementById('logs-pagination').style.display = 'none';
            return;
        }
        
        let html = '<table><tr><th>ID</th><th>Timestamp</th><th>User</th><th>Role</th><th>Action</th><th>Table</th><th>Status</th><th>Summary</th></tr>';
        
        data.logs.forEach(log => {
            const timestamp = new Date(log.timestamp).toLocaleString();
            html += `<tr>
                <td>#${log.id}</td>
                <td>${timestamp}</td>
                <td>${log.user_id}</td>
                <td><span class="role-badge role-${log.user_role}">${log.user_role}</span></td>
                <td>${log.action_type}</td>
                <td>${log.table_name}</td>
                <td class="status-${log.status}">${log.status}</td>
                <td title="${log.query_summary}">${this.truncateText(log.query_summary, 50)}</td>
            </tr>`;
        });
        html += '</table>';
        
        container.innerHTML = html;
        document.getElementById('logs-pagination').style.display = 'flex';
    }
    
    renderStats(data) {
        const container = document.getElementById('logs-stats');
        const stats = {
            total: data.total || 0,
            allowed: data.logs?.filter(l => l.status === 'ALLOWED').length || 0,
            denied: data.logs?.filter(l => l.status === 'DENIED').length || 0,
            violations: data.logs?.filter(l => l.status === 'POLICY_VIOLATION').length || 0
        };
        
        container.innerHTML = `
            <div class="stat-card">
                <div class="stat-number">${stats.total}</div>
                <div class="stat-label">Total Logs</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" style="color: #27ae60;">${stats.allowed}</div>
                <div class="stat-label">Allowed</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" style="color: #e74c3c;">${stats.denied}</div>
                <div class="stat-label">Denied</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" style="color: #f39c12;">${stats.violations}</div>
                <div class="stat-label">Violations</div>
            </div>
        `;
    }
    
    renderPagination(containerId, totalRecords) {
        const container = document.getElementById(containerId);
        const totalPages = Math.ceil(totalRecords / this.pageSize);
        
        if (totalPages <= 1) {
            container.style.display = 'none';
            return;
        }
        
        let html = `
            <button ${this.currentPage === 1 ? 'disabled' : ''} 
                    onclick="adminDashboard.loadActivityLogs(${this.currentPage - 1})">
                Previous
            </button>
            <span class="pagination-info">
                Page ${this.currentPage} of ${totalPages} (${totalRecords} total)
            </span>
            <button ${this.currentPage === totalPages ? 'disabled' : ''} 
                    onclick="adminDashboard.loadActivityLogs(${this.currentPage + 1})">
                Next
            </button>
        `;
        
        container.innerHTML = html;
        container.style.display = 'flex';
    }
    
    truncateText(text, maxLength) {
        return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
    }
    
    async loadViolations() {
        this.showLoading('violations-content');
        
        const filters = {};
        const severity = document.getElementById('violation-severity')?.value;
        const userId = document.getElementById('violation-user')?.value;
        
        if (severity) filters.severity = severity;
        if (userId) filters.user_id = userId;
        
        try {
            const response = await api.getViolations(filters);
            if (response.success) {
                this.renderViolations(response.data);
            } else {
                this.showError('violations-content', response.error || 'Failed to load violations');
            }
        } catch (error) {
            this.showError('violations-content', error.message);
        }
    }
    
    renderViolations(data) {
        const container = document.getElementById('violations-content');
        
        if (!data.violations || data.violations.length === 0) {
            this.showEmpty('violations-content', 'No Policy Violations Found', 
                'This is good news! No actions have been flagged for administrative review.');
            return;
        }
        
        let html = '<table><tr><th>ID</th><th>Severity</th><th>User</th><th>Action</th><th>Table</th><th>Timestamp</th><th>Reason</th></tr>';
        
        data.violations.forEach(v => {
            const timestamp = new Date(v.activity.timestamp).toLocaleString();
            html += `<tr class="severity-${v.severity}">
                <td>#${v.id}</td>
                <td><span class="severity-badge severity-${v.severity}">${v.severity}</span></td>
                <td>${v.activity.user_id}</td>
                <td>${v.activity.action_type}</td>
                <td>${v.activity.table_name}</td>
                <td>${timestamp}</td>
                <td title="${v.reason}">${this.truncateText(v.reason, 60)}</td>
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
        
        this.showLoading('users-content');
        
        const filters = {};
        const from = document.getElementById('user-from')?.value;
        const to = document.getElementById('user-to')?.value;
        
        if (from) filters.from = from;
        if (to) filters.to = to;
        
        try {
            const response = await api.getUserActivity(userId, filters);
            if (response.success) {
                this.renderUserActivity(response.data);
            } else {
                this.showError('users-content', response.error || 'Failed to load user activity');
            }
        } catch (error) {
            this.showError('users-content', error.message);
        }
    }
    
    renderUserActivity(data) {
        const container = document.getElementById('users-content');
        
        if (data.error) {
            this.showError('users-content', data.error);
            return;
        }
        
        if (!data.activity || data.activity.length === 0) {
            container.innerHTML = `
                <div class="alert alert-info">
                    <strong>User ${data.user.id} (${data.user.role})</strong><br>
                    No activity found for this user in the selected time period.
                </div>
                <div class="empty-state">
                    <h3>No Activity Records</h3>
                    <p>This user has not performed any monitored actions, or the actions fall outside your selected date range.</p>
                </div>
            `;
            return;
        }
        
        let html = `
            <div class="alert alert-success">
                <strong>User ${data.user.id} (${data.user.role})</strong><br>
                Found ${data.activity.length} activity records
            </div>
        `;
        html += '<table><tr><th>Timestamp</th><th>Action</th><th>Table</th><th>Status</th><th>Summary</th></tr>';
        
        data.activity.forEach(a => {
            const timestamp = new Date(a.timestamp).toLocaleString();
            html += `<tr>
                <td>${timestamp}</td>
                <td>${a.action_type}</td>
                <td>${a.table_name}</td>
                <td class="status-${a.status}">${a.status}</td>
                <td title="${a.query_summary}">${this.truncateText(a.query_summary, 50)}</td>
            </tr>`;
        });
        html += '</table>';
        
        container.innerHTML = html;
    }
    
    async loadPolicies() {
        this.showLoading('policies-content');
        
        try {
            const response = await api.getPolicies();
            if (response.success) {
                this.renderPolicies(response.data);
            } else {
                this.showError('policies-content', response.error || 'Failed to load policies');
            }
        } catch (error) {
            this.showError('policies-content', error.message);
        }
    }
    
    renderPolicies(data) {
        const container = document.getElementById('policies-content');
        
        if (!data.policies || data.policies.length === 0) {
            this.showEmpty('policies-content', 'No policies found');
            return;
        }
        
        let html = '<table><tr><th>Role</th><th>Action</th><th>Table</th><th>Allowed</th><th>Note</th></tr>';
        
        data.policies.forEach(p => {
            const allowedClass = p.allowed ? 'attemptable-yes' : 'attemptable-no';
            html += `<tr>
                <td>${p.role}</td>
                <td>${p.action_type}</td>
                <td>${p.table_name}</td>
                <td class="${allowedClass}">${p.allowed ? 'YES' : 'NO'}</td>
                <td>${p.policy_note}</td>
            </tr>`;
        });
        html += '</table>';
        
        container.innerHTML = html;
    }
    
    async loadCapabilities() {
        this.showLoading('capabilities-content');
        
        try {
            const response = await api.getCapabilities();
            if (response.success) {
                this.renderCapabilities(response.data);
            } else {
                this.showError('capabilities-content', response.error || 'Failed to load capabilities');
            }
        } catch (error) {
            this.showError('capabilities-content', error.message);
        }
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
        this.showLoading('health-content');
        
        try {
            const response = await api.getSystemHealth();
            if (response.success) {
                this.renderSystemHealth(response.data);
            } else {
                this.showError('health-content', response.error || 'Failed to load system health');
            }
        } catch (error) {
            this.showError('health-content', error.message);
        }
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
}