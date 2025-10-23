#!/usr/bin/python3
"""Tests package for Object Counting API
Comprehensive test suite for the application using SQLite-backed storage
"""
import os
import sys

# Add the backend directory to the Python path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Set up test environment variables
test_database_url = os.environ.get('DATABASE_URL', 'sqlite:///./test_app.db')
os.environ['DATABASE_URL'] = test_database_url
os.environ['OBJ_DETECT_ENV'] = 'test'

# Test configuration
TEST_CONFIG = {
    'database': {
        'url': test_database_url,
        'env': 'test'
    },
    'api': {
        'base_url': 'http://localhost:5000',
        'timeout': 30
    },
    'test_data': {
        'sample_image_path': 'test_data/sample_image.jpg',
        'sample_object_types': ['car', 'person', 'dog', 'cat', 'tree']
    }
}


