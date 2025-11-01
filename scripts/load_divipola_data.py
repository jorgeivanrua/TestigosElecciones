#!/usr/bin/env python3
"""
Script para cargar datos de DIVIPOLA a la base de datos
"""
import os
import sys
import csv
from io import StringIO

# Agregar el directorio raíz al path para importar la aplicación
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models.location import Location
from app.models.enums import LocationType

def parse_divipola_file(file_path):
    """
    Parsear el archivo divipola.md y extraer los datos
    """
    locations = []
    
    with open(file_path, 'r', encoding='utf-8') as file:
        # Leer todas las líneas
        lines = file.readlines()
        
        # Saltar la primera línea que es el header
        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue
                
            # Dividir por tabs
            parts = line.split('\t')
            if len(parts) >= 7:
                codigo_depto = parts[0].strip()
                nombre_depto = parts[1].strip()
                codigo_municipio = parts[2].strip()
                nombre_municipio = parts[3].strip()
                tipo_entidad = parts[4].strip()
                longitud = parts[5].strip()
                latitud = parts[6].strip()
                
                # Agregar departamento si no existe
                dept_key = codigo_depto
                if not any(loc['key'] == dept_key for loc in locations):
                    locations.append({
                        'key': dept_key,
                        'departamento_codigo': codigo_depto,
                        'municipio_codigo': None,
                        'puesto_codigo': None,
                        'mesa_codigo': None,
                        'nombre_completo': nombre_depto,
                        'tipo': LocationType.DEPARTAMENTO,
                        'longitud': None,
                        'latitud': None
                    })
                
                # Agregar municipio
                muni_key = f"{codigo_depto}-{codigo_municipio}"
                if not any(loc['key'] == muni_key for loc in locations):
                    try:
                        longitud_float = float(longitud) if longitud else None
                        latitud_float = float(latitud) if latitud else None
                    except ValueError:
                        longitud_float = None
                        latitud_float = None
                        
                    locations.append({
                        'key': muni_key,
                        'departamento_codigo': codigo_depto,
                        'municipio_codigo': codigo_municipio,
                        'puesto_codigo': None,
                        'mesa_codigo': None,
                        'nombre_completo': nombre_municipio,
                        'tipo': LocationType.MUNICIPIO,
                        'longitud': longitud_float,
                        'latitud': latitud_float
                    })
    
    return locations

def load_divipola_data():
    """
    Cargar datos de DIVIPOLA a la base de datos
    """
    app = create_app()
    
    with app.app_context():
        print("Iniciando carga de datos DIVIPOLA...")
        
        # Verificar si ya existen datos
        existing_count = Location.query.count()
        if existing_count > 0:
            print(f"Ya existen {existing_count} ubicaciones en la base de datos.")
            response = input("¿Desea continuar y agregar/actualizar datos? (s/n): ")
            if response.lower() != 's':
                print("Operación cancelada.")
                return
        
        # Parsear archivo DIVIPOLA
        divipola_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'divipola.md')
        if not os.path.exists(divipola_file):
            print(f"Error: No se encontró el archivo {divipola_file}")
            return
        
        print(f"Parseando archivo: {divipola_file}")
        locations_data = parse_divipola_file(divipola_file)
        
        print(f"Se encontraron {len(locations_data)} ubicaciones para cargar.")
        
        # Cargar datos en la base de datos
        loaded_count = 0
        updated_count = 0
        
        for location_data in locations_data:
            # Verificar si la ubicación ya existe
            existing_location = Location.query.filter_by(
                departamento_codigo=location_data['departamento_codigo'],
                municipio_codigo=location_data['municipio_codigo'],
                tipo=location_data['tipo']
            ).first()
            
            if existing_location:
                # Actualizar ubicación existente
                existing_location.nombre_completo = location_data['nombre_completo']
                updated_count += 1
            else:
                # Crear nueva ubicación
                new_location = Location(
                    departamento_codigo=location_data['departamento_codigo'],
                    municipio_codigo=location_data['municipio_codigo'],
                    puesto_codigo=location_data['puesto_codigo'],
                    mesa_codigo=location_data['mesa_codigo'],
                    nombre_completo=location_data['nombre_completo'],
                    tipo=location_data['tipo'],
                    activo=True
                )
                db.session.add(new_location)
                loaded_count += 1
        
        try:
            db.session.commit()
            print(f"✅ Datos cargados exitosamente:")
            print(f"   - Nuevas ubicaciones: {loaded_count}")
            print(f"   - Ubicaciones actualizadas: {updated_count}")
            print(f"   - Total en base de datos: {Location.query.count()}")
            
            # Mostrar estadísticas por tipo
            dept_count = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO).count()
            muni_count = Location.query.filter_by(tipo=LocationType.MUNICIPIO).count()
            
            print(f"\nEstadísticas:")
            print(f"   - Departamentos: {dept_count}")
            print(f"   - Municipios: {muni_count}")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error al cargar datos: {str(e)}")
            raise

def main():
    """Función principal"""
    print("=== Carga de Datos DIVIPOLA ===")
    load_divipola_data()
    print("=== Proceso Completado ===")

if __name__ == "__main__":
    main()