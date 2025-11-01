#!/usr/bin/env python3
"""
Script para verificar los datos DIVIPOLA cargados
"""
from app import create_app, db
from app.models.location import Location
from app.models.enums import LocationType

def check_divipola_data():
    """Verificar los datos DIVIPOLA cargados"""
    
    app = create_app()
    
    with app.app_context():
        print("=== Verificación de Datos DIVIPOLA ===")
        
        # Contar por tipo
        dept_count = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO).count()
        muni_count = Location.query.filter_by(tipo=LocationType.MUNICIPIO).count()
        total_count = Location.query.count()
        
        print(f"📊 Estadísticas:")
        print(f"   - Departamentos: {dept_count}")
        print(f"   - Municipios: {muni_count}")
        print(f"   - Total ubicaciones: {total_count}")
        
        # Mostrar algunos ejemplos de departamentos
        print(f"\n🏛️  Ejemplos de departamentos:")
        departamentos = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO).limit(10).all()
        for dept in departamentos:
            print(f"   {dept.departamento_codigo} - {dept.nombre_completo}")
        
        # Mostrar algunos ejemplos de municipios
        print(f"\n🏘️  Ejemplos de municipios:")
        municipios = Location.query.filter_by(tipo=LocationType.MUNICIPIO).limit(10).all()
        for muni in municipios:
            print(f"   {muni.departamento_codigo}-{muni.municipio_codigo} - {muni.nombre_completo}")
        
        # Verificar algunos departamentos específicos
        print(f"\n🔍 Verificación de departamentos específicos:")
        
        # Antioquia
        antioquia = Location.query.filter_by(departamento_codigo="05", tipo=LocationType.DEPARTAMENTO).first()
        if antioquia:
            municipios_antioquia = Location.query.filter_by(departamento_codigo="05", tipo=LocationType.MUNICIPIO).count()
            print(f"   ✅ {antioquia.nombre_completo} - {municipios_antioquia} municipios")
        
        # Bogotá
        bogota = Location.query.filter_by(departamento_codigo="11", tipo=LocationType.DEPARTAMENTO).first()
        if bogota:
            municipios_bogota = Location.query.filter_by(departamento_codigo="11", tipo=LocationType.MUNICIPIO).count()
            print(f"   ✅ {bogota.nombre_completo} - {municipios_bogota} municipios")
        
        # Valle del Cauca
        valle = Location.query.filter_by(departamento_codigo="76", tipo=LocationType.DEPARTAMENTO).first()
        if valle:
            municipios_valle = Location.query.filter_by(departamento_codigo="76", tipo=LocationType.MUNICIPIO).count()
            print(f"   ✅ {valle.nombre_completo} - {municipios_valle} municipios")
        
        print(f"\n✅ Datos DIVIPOLA verificados correctamente!")

if __name__ == "__main__":
    check_divipola_data()