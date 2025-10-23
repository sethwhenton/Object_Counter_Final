
from datetime import timedelta
from typing import Optional, List, Dict, Any, Union
from typing import Optional, List, Dict, Any, Union
import os
class Config:
    """Base configuration class"""
    
    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database settings
    DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///./app.db')
    OBJ_DETECT_ENV = os.environ.get('OBJ_DETECT_ENV', 'development')
    
    # File upload settings
    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff', 'webp'}
    
    # API settings
    API_TITLE = 'Object Counting API'
    API_VERSION = 'v1'
    
    @staticmethod
    def init_app(app) -> None:
        """Initialize app with this configuration"""
        pass

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False

class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    OBJ_DETECT_ENV = 'test'
    DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///./test_app.db')

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

def allowed_file(filename) -> None:
    """Check if uploaded file has allowed extension"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS