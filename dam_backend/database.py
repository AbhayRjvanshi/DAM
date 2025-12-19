# Database connection utility for DAM system
import sqlite3
import os

def get_db_connection():
    """Get database connection for DAM system"""
    db_path = os.path.join(os.path.dirname(__file__), '..', 'dam.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # Enable dict-like access
    return conn

def execute_query_one(query, params=()):
    """Execute query and return single row or None"""
    conn = get_db_connection()
    try:
        cursor = conn.execute(query, params)
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def execute_query_all(query, params=()):
    """Execute query and return all rows"""
    conn = get_db_connection()
    try:
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()