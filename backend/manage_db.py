#!/usr/bin/python3
"""
Database Management CLI
Allows initializing the database and other management tasks
"""
import argparse
import os
import sys

# Ensure backend is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from storage.database_functions import init_database
from config import Config

def main():
    parser = argparse.ArgumentParser(description='Database Management Tool')
    parser.add_argument('action', choices=['init'], help='Action to perform')
    
    args = parser.parse_args()
    
    print(f"Using database: {Config.DATABASE_URL}")
    
    if args.action == 'init':
        print("Initializing database...")
        try:
            init_database()
            print("Database initialized successfully.")
        except Exception as e:
            print(f"Error initializing database: {e}")
            sys.exit(1)

if __name__ == '__main__':
    main()
