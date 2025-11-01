#!/usr/bin/env python3
"""
Script simple para inicializar datos de DIVIPOLA
"""
import os
from app import create_app, db
from app.models.location import Location
from app.models.enums import LocationType

def load_divipola_data():
    """Cargar datos de DIVIPOLA desde el archivo divipola.md"""
    
    # Verificar si el archivo existe
    divipola_file = 'divipola.md'
    if not os.path.exists(divipola_file):
        print(f"❌ Error: No se encontró el archivo {divipola_file}")
        return False
    
    print("📁 Leyendo archivo divipola.md...")
    
    locations_to_add = []
    departamentos_added = set()
    
    try:
        with open(divipola_file, 'r', encoding='utf-8') as file:
            lines = file.readlines()
            
            # Saltar la primera línea (header)
            for line_num, line in enumerate(lines[1:], 2):
                line = line.strip()
                if not line:
                    continue
                
                # Dividir por tabs
                parts = line.split('\t')
                if len(parts) < 4:
                    print(f"⚠️  Línea {line_num} ignorada: formato incorrecto")
                    continue
                
                codigo_depto = parts[0].strip()
                nombre_depto = parts[1].strip()
                codigo_municipio = parts[2].strip()
                nombre_municipio = parts[3].strip()
                
                # Agregar departamento si no se ha agregado antes
                if codigo_depto not in departamentos_added:
                    dept_location = {
                        'departamento_codigo': codigo_depto,
                        'municipio_codigo': None,
                        'puesto_codigo': None,
                        'mesa_codigo': None,
                        'nombre_completo': nombre_depto,
                        'tipo': LocationType.DEPARTAMENTO
                    }
                    locations_to_add.append(dept_location)
                    departamentos_added.add(codigo_depto)
                
                # Agregar municipio
                muni_location = {
                    'departamento_codigo': codigo_depto,
                    'municipio_codigo': codigo_municipio,
                    'puesto_codigo': None,
                    'mesa_codigo': None,
                    'nombre_completo': nombre_municipio,
                    'tipo': LocationType.MUNICIPIO
                }
                locations_to_add.append(muni_location)
        
        print(f"📊 Se procesaron {len(locations_to_add)} ubicaciones")
        print(f"   - Departamentos: {len(departamentos_added)}")
        print(f"   - Municipios: {len(locations_to_add) - len(departamentos_added)}")
        
        # Verificar si ya existen datos
        existing_count = Location.query.count()
        if existing_count > 0:
            print(f"⚠️  Ya existen {existing_count} ubicaciones en la base de datos")
            print("   Los datos existentes se mantendrán, solo se agregarán nuevos")
        
        # Cargar datos en la base de datos
        added_count = 0
        skipped_count = 0
        
        for location_data in locations_to_add:
            # Verificar si ya existe
            existing = Location.query.filter_by(
                departamento_codigo=location_data['departamento_codigo'],
                municipio_codigo=location_data['municipio_codigo'],
                tipo=location_data['tipo']
            ).first()
            
            if existing:
                skipped_count += 1
                continue
            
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
            added_count += 1
        
        # Confirmar cambios
        db.session.commit()
        
        print(f"✅ Proceso completado:")
        print(f"   - Ubicaciones agregadas: {added_count}")
        print(f"   - Ubicaciones existentes (omitidas): {skipped_count}")
        print(f"   - Total en base de datos: {Location.query.count()}")
        
        return True
        
    except Exception as e:
        db.session.rollback()
        print(f"❌ Error durante la carga: {str(e)}")
        return False

def main():
    """Función principal"""
    print("=== Inicialización de Datos DIVIPOLA ===")
    
    # Crear aplicación Flask
    app = create_app()
    
    with app.app_context():
        # Verificar que las tablas existan
        try:
            db.create_all()
            print("✅ Tablas de base de datos verificadas")
        except Exception as e:
            print(f"❌ Error al verificar base de datos: {str(e)}")
            return
        
        # Cargar datos
        success = load_divipola_data()
        
        if success:
            print("\n🎉 ¡Datos DIVIPOLA cargados exitosamente!")
        else:
            print("\n❌ Error al cargar datos DIVIPOLA")

if __name__ == "__main__":
    main()