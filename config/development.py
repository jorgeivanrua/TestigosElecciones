"""Configuración para desarrollo"""
import os
from datetime import timedelta

class DevelopmentConfig:
    """Configuración de desarrollo"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///sistema_electoral_dev.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT Configuration
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-change-in-production'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    
    # Upload Configuration
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER') or 'app/static/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    
    # Sistema Electoral Configuration
    DISCREPANCY_THRESHOLD = float(os.environ.get('DISCREPANCY_THRESHOLD', '0.05'))  # 5%
    TIMEOUT_HOURS = int(os.environ.get('TIMEOUT_HOURS', '24'))
    
    # Debug
    DEBUG = True
    TESTING = False