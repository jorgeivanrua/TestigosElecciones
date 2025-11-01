#!/usr/bin/env python3
"""
Script para limpiar datos de ejemplo y dejar solo datos DIVIPOLA reales
"""
from app import create_app, db
from app.models.location import Location
from app.models.enums import LocationType

def clean_sample_data():
    """Limpiar datos de ejemplo que no son parte de DIVIPOLA"""
    
    app = create_app()
    
    with app.app_context():
        print("=== Limpieza de Datos de Ejemplo ===")
        
        # Buscar y eliminar ubicaciones de ejemplo
        sample_locations = []
        
        # Departamento Central (código 01 con nombre "Departamento Central")
        dept_central = Location.query.filter_by(
            departamento_codigo="01",
            nombre_completo="Departamento Central",
            tipo=LocationType.DEPARTAMENTO
        ).all()
        sample_locations.extend(dept_central)
        
        # Municipio Capital (código 01-001 con nombre "Municipio Capital")
        muni_capital = Location.query.filter_by(
            departamento_codigo="01",
            municipio_codigo="001",
            nombre_completo="Municipio Capital",
            tipo=LocationType.MUNICIPIO
        ).all()
        sample_locations.extend(muni_capital)
        
        # Puestos y mesas de ejemplo
        puestos_ejemplo = Location.query.filter_by(
            departamento_codigo="01",
            municipio_codigo="001",
            tipo=LocationType.PUESTO
        ).all()
        sample_locations.extend(puestos_ejemplo)
        
        mesas_ejemplo = Location.query.filter_by(
            departamento_codigo="01",
            municipio_codigo="001",
            tipo=LocationType.MESA
        ).all()
        sample_locations.extend(mesas_ejemplo)
        
        if sample_locations:
            print(f"🗑️  Encontradas {len(sample_locations)} ubicaciones de ejemplo para eliminar:")
            for loc in sample_locations:
                print(f"   - {loc.get_full_hierarchy_name()}: {loc.nombre_completo}")
            
            # Eliminar automáticamente
            print("\n🗑️  Eliminando ubicaciones de ejemplo...")
            if True:
                for loc in sample_locations:
                    db.session.delete(loc)
                
                db.session.commit()
                print(f"✅ {len(sample_locations)} ubicaciones de ejemplo eliminadas")
                
                # Mostrar estadísticas actualizadas
                dept_count = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO).count()
                muni_count = Location.query.filter_by(tipo=LocationType.MUNICIPIO).count()
                puesto_count = Location.query.filter_by(tipo=LocationType.PUESTO).count()
                mesa_count = Location.query.filter_by(tipo=LocationType.MESA).count()
                total_count = Location.query.count()
                
                print(f"\n📊 Estadísticas actualizadas:")
                print(f"   - Departamentos: {dept_count}")
                print(f"   - Municipios: {muni_count}")
                print(f"   - Puestos: {puesto_count}")
                print(f"   - Mesas: {mesa_count}")
                print(f"   - Total ubicaciones: {total_count}")
            else:
                print("❌ Operación cancelada")
        else:
            print("✅ No se encontraron ubicaciones de ejemplo para eliminar")

if __name__ == "__main__":
    clean_sample_data()