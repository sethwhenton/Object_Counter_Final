#!/usr/bin/python3
"""create a unique Storage instance for the application"""
from .engine.engine import Engine
from .base_model import BaseModel
from .inputs import Input
from .object_types import ObjectType
from .outputs import Output
from os import getenv
import sys
import os

# Try to get configuration
try:
    # Attempt to import Config from config module in parent directory
    # This assumes we are running from backend directory or it is in path
    from config import Config
    db_url = Config.DATABASE_URL
except ImportError:
    # Fallback if config cannot be imported directly
    # This might happen if running specific tests inside storage
    db_url = None

# Initialize database engine
database = Engine(url=db_url)
database.reload()

# Import models after engine is initialized to avoid circular imports
from .base_model import Base
from .inputs import Input
from .object_types import ObjectType
from .outputs import Output
