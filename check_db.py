"""
Script para verificar y crear la base de datos correctamente
"""
import os
from app import create_app, db
from app.models.user import User
from app.models.location import Location

def check_and_create_db():
    """Verificar y crear base de datos"""
    app = create_app('development')
    
    with app.app_context():
        print(f"Base de datos configurada: {app.config['SQLALCHEMY_DATABASE_URI']}")
        
        # Verificar si las tablas existen
        try:
            user_count = User.query.count()
            print(f"Tabla users existe. Total usuarios: {user_count}")
        except Exception as e:
            print(f"Error al acceder tabla users: {e}")
            print("Creando todas las tablas...")
            db.create_all()
            print("Tablas creadas exitosamente")
        
        # Verificar ubicaciones
        try:
            location_count = Location.query.count()
            print(f"Tabla locations existe. Total ubicaciones: {location_count}")
        except Exception as e:
            print(f"Error al acceder tabla locations: {e}")

if __name__ == "__main__":
    check_and_create_db()