-- Database Activity Monitoring (DAM) System - Schema Design
-- Compatible with SQLite and PostgreSQL
-- Created: December 18, 2025
-- Updated: Allow 'unknown' user_role for authentication failure logging

-- ============================================================================
-- TABLE 1: users (Identity & Privilege)
-- ============================================================================
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'user')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- TABLE 2: monitored_tables (Monitored Database Objects)
-- ============================================================================
CREATE TABLE monitored_tables (
    id INTEGER PRIMARY KEY,
    table_name TEXT UNIQUE NOT NULL,
    sensitivity_level TEXT NOT NULL CHECK (sensitivity_level IN ('LOW', 'MEDIUM', 'HIGH')),
    description TEXT
);

-- ============================================================================
-- TABLE 3: dam_policies (Role-Based Policy Rules)
-- ============================================================================
CREATE TABLE dam_policies (
    id INTEGER PRIMARY KEY,
    role TEXT NOT NULL CHECK (role IN ('admin', 'user')),
    action_type TEXT NOT NULL CHECK (action_type IN ('READ', 'INSERT', 'UPDATE', 'DELETE')),
    table_name TEXT NOT NULL,
    allowed INTEGER NOT NULL CHECK (allowed IN (0, 1)),
    policy_note TEXT,
    FOREIGN KEY (table_name) REFERENCES monitored_tables(table_name)
);

-- ============================================================================
-- TABLE 4: db_activity_logs (Central Audit Trail - HEART OF DAM)
-- ============================================================================
-- Updated: Allow 'unknown' user_role for authentication failures
CREATE TABLE db_activity_logs (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    user_role TEXT NOT NULL CHECK (user_role IN ('admin', 'user', 'unknown')),
    action_type TEXT NOT NULL CHECK (action_type IN ('READ', 'INSERT', 'UPDATE', 'DELETE', 'UNKNOWN')),
    table_name TEXT NOT NULL,
    query_summary TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('ALLOWED', 'DENIED', 'POLICY_VIOLATION')),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- TABLE 5: policy_violations (Violation Tracking)
-- ============================================================================
CREATE TABLE policy_violations (
    id INTEGER PRIMARY KEY,
    log_id INTEGER NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH')),
    reason TEXT NOT NULL,
    FOREIGN KEY (log_id) REFERENCES db_activity_logs(id)
);

-- ============================================================================
-- INDICES (Performance on frequently queried columns)
-- ============================================================================
CREATE INDEX idx_activity_logs_user_id ON db_activity_logs(user_id);
CREATE INDEX idx_activity_logs_timestamp ON db_activity_logs(timestamp);
CREATE INDEX idx_activity_logs_table_name ON db_activity_logs(table_name);
CREATE INDEX idx_activity_logs_status ON db_activity_logs(status);
CREATE INDEX idx_violations_log_id ON policy_violations(log_id);

-- ============================================================================
-- SAMPLE DATA (For Testing & Documentation)
-- ============================================================================

-- Sample users
INSERT INTO users (username, password_hash, role) VALUES
('admin', 'hash_admin_password_here', 'admin'),
('john_user', 'hash_john_password_here', 'user'),
('jane_user', 'hash_jane_password_here', 'user');

-- Sample monitored tables
INSERT INTO monitored_tables (table_name, sensitivity_level, description) VALUES
('users', 'HIGH', 'User account information and credentials'),
('logs', 'HIGH', 'System logs and audit trails'),
('products', 'MEDIUM', 'Product catalog and inventory'),
('orders', 'MEDIUM', 'Customer orders and transactions'),
('public_posts', 'LOW', 'Public user-generated content');

-- Sample DAM policies
INSERT INTO dam_policies (role, action_type, table_name, allowed, policy_note) VALUES
-- Admin can do anything
('admin', 'READ', 'users', 1, 'Admin can read user data'),
('admin', 'INSERT', 'users', 1, 'Admin can create users'),
('admin', 'UPDATE', 'users', 1, 'Admin can modify users'),
('admin', 'DELETE', 'users', 1, 'Admin can delete users'),

-- Regular users have restrictions
('user', 'READ', 'users', 0, 'Users cannot read other user data'),
('user', 'INSERT', 'users', 0, 'Users cannot create user accounts'),
('user', 'UPDATE', 'users', 0, 'Users cannot modify user data'),
('user', 'DELETE', 'users', 0, 'Users cannot delete user data'),

-- Users can read/insert to certain tables
('user', 'READ', 'products', 1, 'Users can view products'),
('user', 'READ', 'public_posts', 1, 'Users can read public posts'),
('user', 'INSERT', 'public_posts', 1, 'Users can create public posts'),

-- Logs are restricted
('admin', 'READ', 'logs', 1, 'Admin can read audit logs'),
('user', 'READ', 'logs', 0, 'Users cannot read audit logs'),

-- Additional admin policies
('admin', 'READ', 'products', 1, 'Admin can read products');