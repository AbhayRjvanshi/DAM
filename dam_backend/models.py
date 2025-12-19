# SQL schema / table definitions
import sqlite3
import os

DATABASE_PATH = '../dam.db'

def get_connection():
    """Get database connection"""
    db_path = os.path.join(os.path.dirname(__file__), DATABASE_PATH)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    """Create all DAM tables"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('admin', 'user')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create monitored_tables table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS monitored_tables (
            id INTEGER PRIMARY KEY,
            table_name TEXT UNIQUE NOT NULL,
            sensitivity_level TEXT NOT NULL CHECK (sensitivity_level IN ('LOW', 'MEDIUM', 'HIGH')),
            description TEXT
        )
    ''')
    
    # Create dam_policies table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dam_policies (
            id INTEGER PRIMARY KEY,
            role TEXT NOT NULL CHECK (role IN ('admin', 'user')),
            action_type TEXT NOT NULL CHECK (action_type IN ('read', 'INSERT', 'UPDATE', 'DELETE')),
            table_name TEXT NOT NULL,
            allowed INTEGER NOT NULL CHECK (allowed IN (0, 1)),
            policy_note TEXT,
            FOREIGN KEY (table_name) REFERENCES monitored_tables(table_name)
        )
    ''')
    
    # Create db_activity_logs table (includes auth events)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS db_activity_logs (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            user_role TEXT NOT NULL,
            action_type TEXT NOT NULL,
            table_name TEXT NOT NULL,
            query_summary TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('ALLOWED', 'DENIED', 'POLICY_VIOLATION')),
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create policy_violations table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS policy_violations (
            id INTEGER PRIMARY KEY,
            log_id INTEGER NOT NULL,
            severity TEXT NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH')),
            reason TEXT NOT NULL,
            FOREIGN KEY (log_id) REFERENCES db_activity_logs(id)
        )
    ''')
    
    conn.commit()
    conn.close()

def initialize_sample_data():
    """Initialize database with sample data"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Sample users (password is always '123456' for demo)
    cursor.execute("INSERT OR IGNORE INTO users (id, username, password_hash, role) VALUES (1, 'admin', '123456', 'admin')")
    cursor.execute("INSERT OR IGNORE INTO users (id, username, password_hash, role) VALUES (2, 'user', '123456', 'user')")
    
    # Sample monitored tables
    cursor.execute("INSERT OR IGNORE INTO monitored_tables (table_name, sensitivity_level, description) VALUES ('users', 'HIGH', 'User account information')")
    cursor.execute("INSERT OR IGNORE INTO monitored_tables (table_name, sensitivity_level, description) VALUES ('products', 'MEDIUM', 'Product catalog')")
    cursor.execute("INSERT OR IGNORE INTO monitored_tables (table_name, sensitivity_level, description) VALUES ('public_posts', 'LOW', 'Public content')")
    
    # Sample policies
    cursor.execute("INSERT OR IGNORE INTO dam_policies (role, action_type, table_name, allowed, policy_note) VALUES ('admin', 'read', 'users', 1, 'Admin can read users')")
    cursor.execute("INSERT OR IGNORE INTO dam_policies (role, action_type, table_name, allowed, policy_note) VALUES ('admin', 'DELETE', 'users', 1, 'Admin can delete users')")
    cursor.execute("INSERT OR IGNORE INTO dam_policies (role, action_type, table_name, allowed, policy_note) VALUES ('user', 'read', 'users', 0, 'Users cannot read user data')")
    cursor.execute("INSERT OR IGNORE INTO dam_policies (role, action_type, table_name, allowed, policy_note) VALUES ('user', 'DELETE', 'users', 0, 'Users cannot delete users')")
    cursor.execute("INSERT OR IGNORE INTO dam_policies (role, action_type, table_name, allowed, policy_note) VALUES ('user', 'read', 'products', 1, 'Users can read products')")
    
    conn.commit()
    conn.close()