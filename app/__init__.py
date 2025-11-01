"""
Sistema Electoral de Recolección y Alertas Tempranas (E-14/E-24)
Aplicación Flask principal
"""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
import logging
from logging.handlers import RotatingFileHandler
import os

# Inicializar extensiones
db = SQLAlchemy()
jwt = JWTManager()
migrate = Migrate()

def create_app(config_name='development'):
    """Factory para crear la aplicación Flask"""
    app = Flask(__name__)
    
    # Cargar configuración
    if config_name == 'development':
        from config.development import DevelopmentConfig
        app.config.from_object(DevelopmentConfig)
    elif config_name == 'production':
        from config.production import ProductionConfig
        app.config.from_object(ProductionConfig)
    elif config_name == 'testing':
        from config.testing import TestingConfig
        app.config.from_object(TestingConfig)
    
    # Inicializar extensiones con la app
    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    
    # Registrar blueprints
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.e14 import e14_bp
    from app.routes.e24 import e24_bp
    from app.routes.coordination import coordination_bp
    from app.routes.audit import audit_bp
    from app.routes.admin import admin_bp
    from app.routes.location import location_bp
    
    # Blueprint principal para vistas web
    app.register_blueprint(main_bp)
    
    # Blueprints de API
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(e14_bp, url_prefix='/api/e14')
    app.register_blueprint(e24_bp, url_prefix='/api/e24')
    app.register_blueprint(coordination_bp, url_prefix='/api/coordination')
    app.register_blueprint(audit_bp, url_prefix='/api/audit')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(location_bp)
    
    # Configurar logging
    if not app.debug and not app.testing:
        if not os.path.exists('logs'):
            os.mkdir('logs')
        file_handler = RotatingFileHandler('logs/sistema_electoral.log',
                                         maxBytes=10240, backupCount=10)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('Sistema Electoral startup')
    
    return app