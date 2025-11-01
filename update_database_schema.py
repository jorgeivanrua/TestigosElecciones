#!/usr/bin/env python3
"""
Script para actualizar el esquema de la base de datos
Agregar columnas de coordenadas y reestructurar datos
"""
import sqlite3
import os
from app import create_app, db
from app.models.location import Location
from app.models.enums import LocationType

def update_database_schema():
    """Actualizar esquema de base de datos"""
    
    app = create_app()
    
    with app.app_context():
        print("🔧 Actualizando esquema de base de datos...")
        
        # Obtener la ruta de la base de datos
        db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
        
        # Conectar directamente a SQLite para hacer cambios de esquema
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        try:
            # Verificar si las columnas ya existen
            cursor.execute("PRAGMA table_info(locations)")
            columns = [column[1] for column in cursor.fetchall()]
            
            # Agregar columnas de coordenadas si no existen
            if 'latitud' not in columns:
                print("➕ Agregando columna 'latitud'...")
                cursor.execute("ALTER TABLE locations ADD COLUMN latitud REAL")
            
            if 'longitud' not in columns:
                print("➕ Agregando columna 'longitud'...")
                cursor.execute("ALTER TABLE locations ADD COLUMN longitud REAL")
            
            # Confirmar cambios
            conn.commit()
            print("✅ Esquema actualizado exitosamente")
            
        except Exception as e:
            conn.rollback()
            print(f"❌ Error actualizando esquema: {str(e)}")
            raise
        finally:
            conn.close()

def update_coordinates_from_divipola():
    """Actualizar coordenadas desde archivo DIVIPOLA"""
    
    print("📍 Actualizando coordenadas desde DIVIPOLA...")
    
    divipola_file = 'divipola.md'
    if not os.path.exists(divipola_file):
        print(f"❌ Archivo {divipola_file} no encontrado")
        return
    
    updated_count = 0
    
    with open(divipola_file, 'r', encoding='utf-8') as file:
        lines = file.readlines()
        
        # Saltar la primera línea (header)
        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue
            
            # Dividir por tabs
            parts = line.split('\t')
            if len(parts) < 7:
                continue
            
            codigo_depto = parts[0].strip()
            codigo_municipio = parts[2].strip()
            
            try:
                longitud = float(parts[5].strip().replace(',', '.'))
                latitud = float(parts[6].strip().replace(',', '.'))
            except (ValueError, IndexError):
                continue
            
            # Buscar el municipio en la base de datos
            municipio = Location.query.filter_by(
                departamento_codigo=codigo_depto,
                municipio_codigo=codigo_municipio,
                tipo=LocationType.MUNICIPIO
            ).first()
            
            if municipio:
                municipio.latitud = latitud
                municipio.longitud = longitud
                updated_count += 1
    
    db.session.commit()
    print(f"✅ {updated_count} municipios actualizados con coordenadas")

def main():
    """Función principal"""
    print("=== Actualización de Esquema de Base de Datos ===")
    
    app = create_app()
    
    with app.app_context():
        try:
            # Actualizar esquema
            update_database_schema()
            
            # Actualizar coordenadas
            update_coordinates_from_divipola()
            
            print("\n🎉 ¡Base de datos actualizada exitosamente!")
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            raise

if __name__ == "__main__":
    main()