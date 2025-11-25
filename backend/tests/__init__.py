#!/usr/bin/python3
"""Tests package for Object Counting API
Comprehensive test suite for the restructured MySQL application
"""
import os
import sys

# Add the backend directory to the Python path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Set up test environment variables
os.environ['OBJ_DETECT_ENV'] = 'test'

# Mock pipeline for tests if dependencies are missing (e.g. libGL)
import sys
from unittest.mock import MagicMock

# Create a mock for models.pipeline
mock_pipeline_module = MagicMock()

class MockPipeline:
    def __init__(self):
        pass
    
    def count_objects(self, image, object_type, confidence_threshold=None):
         return {
             "count": 3,
             "total_segments": 10,
             "filtered_segments": 3,
             "processing_time": 0.5,
             "confidence_metrics": {"average_confidence": 0.9, "min_confidence": 0.8, "max_confidence": 0.95, "median_confidence": 0.9, "confidence_std": 0.05},
             "quality_assessment": {"quality_score": 0.9, "high_confidence": True, "sufficient_segments": True, "good_filtering": True, "recommendations": []},
             "confidence_threshold_used": 0.5
         }

mock_pipeline_module.ObjectCountingPipeline = MockPipeline
sys.modules['models.pipeline'] = mock_pipeline_module
# Also mock models package if needed, but app_restructured imports from models.pipeline
# We also need to ensure that when app_restructured imports it, it gets our mock
# even if it was already imported (unlikely here)

# Default to SQLite for tests
if not os.environ.get('DATABASE_URL') and 'mysql' not in os.environ.get('DB_ENGINE', ''):
    os.environ['DATABASE_URL'] = 'sqlite:///test_suite.db'
    os.environ['DB_ENGINE'] = 'sqlite'
    os.environ['OBJ_DETECT_MYSQL_DB'] = 'obj_detect_test_db' # Keep this for compatibility

# os.environ['OBJ_DETECT_MYSQL_USER'] = 'obj_detect_dev'
# os.environ['OBJ_DETECT_MYSQL_PWD'] = 'obj_detect_dev_pwd'
# os.environ['OBJ_DETECT_MYSQL_HOST'] = 'localhost'
# os.environ['OBJ_DETECT_MYSQL_DB'] = 'obj_detect_test_db'  # Use test database

# Test configuration
TEST_CONFIG = {
    'database': {
        'user': 'obj_detect_dev',
        'password': 'obj_detect_dev_pwd',
        'host': 'localhost',
        'database': 'obj_detect_test_db'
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


