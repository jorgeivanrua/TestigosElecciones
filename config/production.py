"""Configuración para producción"""
import os
from datetime import timedelta

class ProductionConfig:
    """Configuración de producción"""
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT Configuration
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)  # Más corto en producción
    
    # Upload Configuration
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER') or '/var/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    
    # Sistema Electoral Configuration
    DISCREPANCY_THRESHOLD = float(os.environ.get('DISCREPANCY_THRESHOLD', '0.03'))  # 3% más estricto
    TIMEOUT_HOURS = int(os.environ.get('TIMEOUT_HOURS', '12'))  # Más rápido en producción
    
    # Security
    DEBUG = False
    TESTING = False