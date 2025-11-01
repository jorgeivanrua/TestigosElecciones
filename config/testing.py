"""Configuración para testing"""
import os
from datetime import timedelta

class TestingConfig:
    """Configuración de testing"""
    SECRET_KEY = 'test-secret-key'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT Configuration
    JWT_SECRET_KEY = 'test-jwt-secret'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(hours=1)
    
    # Upload Configuration
    UPLOAD_FOLDER = 'tests/uploads'
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1MB para tests
    
    # Sistema Electoral Configuration
    DISCREPANCY_THRESHOLD = 0.1  # 10% más permisivo para tests
    TIMEOUT_HOURS = 1
    
    # Testing
    DEBUG = False
    TESTING = True
    WTF_CSRF_ENABLED = False