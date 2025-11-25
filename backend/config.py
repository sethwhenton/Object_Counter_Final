import os
from datetime import timedelta
from typing import Optional, List, Dict, Any, Union
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Base configuration class"""
    
    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database settings
    OBJ_DETECT_ENV = os.environ.get('OBJ_DETECT_ENV', 'development')
    
    # Construct DATABASE_URL if not present
    DATABASE_URL = os.environ.get('DATABASE_URL')
    
    if not DATABASE_URL:
        DB_ENGINE = os.environ.get('DB_ENGINE', 'mysql')
        
        if DB_ENGINE == 'sqlite':
            # Default SQLite DB
            db_path = os.environ.get('OBJ_DETECT_MYSQL_DB', 'dev.db')
            if not db_path.endswith('.db') and not db_path.endswith('.sqlite'):
                 db_path += '.db'
            DATABASE_URL = f"sqlite:///{db_path}"
        else:
            # MySQL Defaults
            USER = os.environ.get('OBJ_DETECT_MYSQL_USER', 'obj_detect_dev')
            PWD = os.environ.get('OBJ_DETECT_MYSQL_PWD', 'obj_detect_dev_pwd')
            HOST = os.environ.get('OBJ_DETECT_MYSQL_HOST', 'localhost')
            DB = os.environ.get('OBJ_DETECT_MYSQL_DB', 'obj_detect_dev_db')
            DATABASE_URL = f"mysql+pymysql://{USER}:{PWD}@{HOST}/{DB}"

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
    
    # Override DATABASE_URL for testing if not explicitly set
    # Prefer sqlite for testing unless configured otherwise
    if not os.environ.get('DATABASE_URL'):
        DB_NAME = os.environ.get('OBJ_DETECT_MYSQL_DB', 'obj_detect_test_db')
        # Use file-based sqlite for tests, ensuring it is a distinct file
        if not DB_NAME.endswith('.db') and not DB_NAME.endswith('.sqlite'):
             DB_NAME += '.db'
        DATABASE_URL = f"sqlite:///{DB_NAME}"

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
