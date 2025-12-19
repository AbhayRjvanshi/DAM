#!/usr/bin/env python3
"""
Database Initialization Script
Creates tables and populates sample data
"""

from models import create_tables, initialize_sample_data

def main():
    print("Creating database tables...")
    create_tables()
    print("Tables created successfully")
    
    print("Initializing sample data...")
    initialize_sample_data()
    print("Sample data initialized successfully")
    
    print("Database initialization complete")

if __name__ == '__main__':
    main()