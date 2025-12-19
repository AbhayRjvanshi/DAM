// User Dashboard Controller - Capabilities-driven, DAM-safe
class UserDashboard {
    constructor() {
        this.currentUser = null;
        this.capabilities = [];
        this.capabilityMap = {};
        this.init();
    }
    
    async init() {
        // Verify authentication
        if (!localStorage.getItem('session_token')) {
            window.location.href = 'index.html';
            return;
        }
        
        try {
            await this.loadUserContext();
            await this.loadCapabilities();
            this.renderCapabilities();
            this.loadRecentActivity();
            this.bindEvents();
        } catch (error) {
            console.error('Dashboard initialization failed:', error);
            auth.logout();
        }
    }
    
    async loadUserContext() {
        const response = await api.getMe();
        if (response.success) {
            this.currentUser = response.data;
            
            // Update UI
            document.getElementById('userDisplay').textContent = 
                `${this.currentUser.username} (${this.currentUser.role})`;
            document.getElementById('userId').textContent = this.currentUser.user_id;
            document.getElementById('username').textContent = this.currentUser.username;
            document.getElementById('userRole').textContent = this.currentUser.role;
        } else {
            throw new Error('Failed to load user context');
        }
    }
    
    async loadCapabilities() {
        const response = await api.getCapabilities();
        if (response.success) {
            this.capabilities = response.data.capabilities;
            
            // Build lookup map
            this.capabilityMap = {};
            this.capabilities.forEach(c => {
                const action = c.action_type.toUpperCase();
                const table = c.table_name.toLowerCase();
                
                if (!this.capabilityMap[action]) {
                    this.capabilityMap[action] = {};
                }
                this.capabilityMap[action][table] = c;
            });
        } else {
            throw new Error('Failed to load capabilities');
        }
    }
    
    renderCapabilities() {
        const container = document.getElementById('capabilities');
        container.innerHTML = '';
        
        if (this.capabilities.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <h3>No Capabilities Available</h3>
                    <p>No actions are currently defined for your role. Contact your administrator if this seems incorrect.</p>
                </div>
            `;
            return;
        }
        
        this.capabilities.forEach(c => {
            const cssClass = c.attemptable ? 'allowed' : 'denied';
            
            const div = document.createElement('div');
            div.className = `capability ${cssClass}`;
            
            div.innerHTML = `
                <strong>${c.action_type} ${c.table_name}</strong><br>
                <small>${c.policy_note || 'No policy defined'}</small>
            `;
            
            container.appendChild(div);
        });
    }
    
    getCapability(actionType, tableName) {
        const action = actionType.toUpperCase();
        const table = tableName.toLowerCase();
        return this.capabilityMap[action]?.[table] || null;
    }
    
    updateActionAttemptability() {
        const actionType = document.getElementById('actionType').value;
        const table = document.getElementById('targetTable').value;
        const submitBtn = document.querySelector('#actionForm button[type="submit"]');
        
        if (!actionType || !table) {
            submitBtn.disabled = true;
            this.showActionHint('');
            return;
        }
        
        const cap = this.getCapability(actionType, table);
        
        if (!cap) {
            submitBtn.disabled = true;
            this.showActionHint('No policy information available');
            return;
        }
        
        if (!cap.attemptable) {
            submitBtn.disabled = true;
            this.showActionHint(`Not attemptable: ${cap.policy_note}`);
        } else {
            submitBtn.disabled = false;
            this.showActionHint(`Attemptable: ${cap.policy_note}`);
        }
    }
    
    showActionHint(message) {
        const hint = document.getElementById('actionHint');
        hint.textContent = message;
        hint.style.display = message ? 'block' : 'none';
    }
    
    bindEvents() {
        // Wire action form dropdowns to capabilities
        document.getElementById('actionType').addEventListener('change', () => this.updateActionAttemptability());
        document.getElementById('targetTable').addEventListener('change', () => this.updateActionAttemptability());
        
        // Handle action form submission
        document.getElementById('actionForm').addEventListener('submit', (e) => this.handleActionSubmit(e));
    }
    
    async handleActionSubmit(e) {
        e.preventDefault();
        
        const actionType = document.getElementById('actionType').value;
        const targetTable = document.getElementById('targetTable').value;
        const actionData = document.getElementById('actionData').value;
        
        const data = actionData ? { data: actionData } : {};
        
        try {
            const response = await api.submitAction(actionType, targetTable, data);
            
            if (response.success) {
                this.displayActionResult(response.data);
            } else {
                this.displayActionResult({ error: response.error || 'Request failed' });
            }
            
            // Refresh activity after action
            setTimeout(() => {
                this.loadRecentActivity();
                if (document.getElementById('page-history').style.display !== 'none') {
                    this.loadMyActivity();
                }
            }, 1000);
            
        } catch (error) {
            this.displayActionResult({ error: 'Network error: ' + error.message });
        }
    }
    
    displayActionResult(result) {
        const resultDiv = document.getElementById('actionResult');
        let html = '';
        let cssClass = '';
        
        if (result.error) {
            cssClass = 'error';
            html = `<strong>Error:</strong> ${result.error}`;
        } else if (result.status === 'ALLOWED_EXECUTED') {
            cssClass = 'success';
            html = `<strong>Status:</strong> Action Completed Successfully<br>`;
            html += `<strong>Message:</strong> ${result.message || 'Your request was processed'}`;
            if (result.result && result.result.rows) {
                html += `<br><strong>Records Found:</strong> ${result.result.count || result.result.rows.length}`;
            }
        } else if (result.status === 'DENIED_NOT_EXECUTED') {
            cssClass = 'error';
            html = `<strong>Status:</strong> Action Denied<br>`;
            html += `<strong>Reason:</strong> ${result.error_message || 'Not permitted by current policy'}`;
            if (result.policy_note) {
                html += `<br><strong>Policy:</strong> ${result.policy_note}`;
            }
        } else if (result.status === 'VIOLATION_FLAGGED') {
            cssClass = 'violation';
            html = `<strong>Status:</strong> Action Completed (Flagged for Review)<br>`;
            html += `<strong>Message:</strong> ${result.message || 'Your request was processed successfully'}`;
            if (result.result && result.result.rows) {
                html += `<br><strong>Records Found:</strong> ${result.result.count || result.result.rows.length}`;
            }
        }
        
        resultDiv.innerHTML = `<div class="result ${cssClass}">${html}</div>`;
    }
    
    async loadRecentActivity() {
        try {
            const response = await api.getMyActivity(5);
            
            if (response.success) {
                this.renderRecentActivity(response.data);
            } else {
                document.getElementById('recentActivity').innerHTML = 
                    `<div class="error">Error: ${response.error}</div>`;
            }
        } catch (error) {
            document.getElementById('recentActivity').innerHTML = 
                `<div class="error">Error loading activity: ${error.message}</div>`;
        }
    }
    
    renderRecentActivity(data) {
        const container = document.getElementById('recentActivity');
        
        if (!data.logs || data.logs.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <h3>No Recent Activity</h3>
                    <p>You haven't performed any monitored actions yet. Try submitting an action to see it appear here.</p>
                </div>
            `;
            return;
        }
        
        let html = '<table><tr><th>Time</th><th>Action</th><th>Table</th><th>Status</th></tr>';
        
        data.logs.slice(0, 5).forEach(log => {
            html += `<tr>
                <td>${new Date(log.timestamp).toLocaleString()}</td>
                <td>${log.action_type}</td>
                <td>${log.table_name}</td>
                <td class="status-${log.status}">${log.status}</td>
            </tr>`;
        });
        html += '</table>';
        
        container.innerHTML = html;
    }
    
    async loadMyActivity() {
        try {
            const response = await api.getMyActivity(50);
            
            if (response.success) {
                this.renderMyActivity(response.data);
            } else {
                document.getElementById('activityHistory').innerHTML = 
                    `<div class="error">Error: ${response.error}</div>`;
            }
        } catch (error) {
            document.getElementById('activityHistory').innerHTML = 
                `<div class="error">Error loading activity: ${error.message}</div>`;
        }
    }
    
    renderMyActivity(data) {
        const container = document.getElementById('activityHistory');
        
        if (!data.logs || data.logs.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <h3>No Activity History</h3>
                    <p>You haven't performed any monitored actions yet. All your database interactions will appear here once you start using the system.</p>
                </div>
            `;
            return;
        }
        
        let html = `
            <div class="alert alert-info">
                <strong>Activity Summary:</strong> ${data.total} total actions recorded
            </div>
        `;
        
        html += '<table><tr><th>Timestamp</th><th>Action</th><th>Table</th><th>Status</th><th>Summary</th></tr>';
        
        data.logs.forEach(log => {
            html += `<tr>
                <td>${new Date(log.timestamp).toLocaleString()}</td>
                <td>${log.action_type}</td>
                <td>${log.table_name}</td>
                <td class="status-${log.status}">${log.status}</td>
                <td title="${log.query_summary}">${this.truncateText(log.query_summary, 50)}</td>
            </tr>`;
        });
        html += '</table>';
        
        container.innerHTML = html;
    }
    
    truncateText(text, maxLength) {
        return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
    }
}