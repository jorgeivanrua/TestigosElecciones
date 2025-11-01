"""
Script para debuggear la configuración de base de datos
"""
import os
from app import create_app, db
from sqlalchemy import inspect

def debug_database():
    """Debuggear configuración de base de datos"""
    app = create_app('development')
    
    with app.app_context():
        print(f"DATABASE_URL desde .env: {os.environ.get('DATABASE_URL')}")
        print(f"SQLALCHEMY_DATABASE_URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
        
        # Verificar conexión
        try:
            inspector = inspect(db.engine)
            tables = inspector.get_table_names()
            print(f"Tablas encontradas: {tables}")
            
            if 'users' in tables:
                print("✓ Tabla 'users' existe")
                # Verificar estructura
                columns = inspector.get_columns('users')
                print(f"Columnas en 'users': {[col['name'] for col in columns]}")
            else:
                print("✗ Tabla 'users' NO existe")
                print("Creando todas las tablas...")
                db.create_all()
                print("Tablas creadas")
                
        except Exception as e:
            print(f"Error al inspeccionar base de datos: {e}")

if __name__ == "__main__":
    debug_database()