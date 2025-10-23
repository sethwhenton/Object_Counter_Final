#!/usr/bin/python3
"""CI/CD Database Setup Script
Prepares SQLite database for GitLab CI/CD pipeline testing
"""
import os
import sys
from datetime import datetime


def setup_test_database():
    """Set up test database and initialize with required data"""
    print("🔧 Setting up test database...")
    
    try:
        # Configure environment for CI to use SQLite
        os.environ['OBJ_DETECT_ENV'] = 'test'
        database_url = os.environ.get('DATABASE_URL', 'sqlite:///./test_app.db')
        os.environ['DATABASE_URL'] = database_url
        
        # Import and initialize database
        from storage.database_functions import init_database
        init_database()
        
        print(f"✅ Test database initialized successfully at {database_url}!")
        return True
        
    except Exception as e:
        print(f"❌ Failed to set up test database: {e}")
        return False


def verify_database_setup():
    """Verify that database is properly set up"""
    print("🔍 Verifying database setup...")
    
    try:
        from storage.database_functions import get_all_object_types, count_outputs
        
        # Check object types
        object_types = get_all_object_types()
        print(f"✅ Found {len(object_types)} object types")
        
        # Check outputs count
        output_count = count_outputs()
        print(f"✅ Database has {output_count} outputs")
        
        # Verify required object types exist
        required_types = ['car', 'person', 'dog', 'cat', 'tree']
        existing_types = [ot.name for ot in object_types]
        
        for required_type in required_types:
            if required_type in existing_types:
                print(f"✅ Object type '{required_type}' exists")
            else:
                print(f"⚠️  Object type '{required_type}' missing")
        
        print("✅ Database verification completed!")
        return True
        
    except Exception as e:
        print(f"❌ Database verification failed: {e}")
        return False


def main():
    """Main setup function"""
    print("🚀 Starting CI/CD Database Setup")
    print(f"📅 Started at: {datetime.now().isoformat()}")
    print("=" * 50)
    
    # Step 1: Set up test database
    if not setup_test_database():
        sys.exit(1)
    
    # Step 2: Verify setup
    if not verify_database_setup():
        sys.exit(1)
    
    print("=" * 50)
    print("🎉 CI/CD Database Setup Completed Successfully!")
    print(f"📅 Completed at: {datetime.now().isoformat()}")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
