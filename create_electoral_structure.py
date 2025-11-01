#!/usr/bin/env python3
"""
Script para crear estructura electoral realista:
- Puestos de votación por municipio
- Mesas por puesto de votación
- Asignación de usuarios a ubicaciones específicas
"""
import random
from app import create_app, db
from app.models.location import Location
from app.models.user import User
from app.models.enums import LocationType, UserRole

# Datos realistas de puestos de votación por tipo de municipio
PUESTOS_POR_MUNICIPIO = {
    # Municipios grandes (más de 500,000 habitantes)
    'grandes': {
        'puestos': ['Escuela Nacional', 'Colegio Central', 'Universidad Pública', 'Centro Comunitario Norte', 
                   'Polideportivo Sur', 'Biblioteca Municipal', 'Casa de la Cultura', 'Centro Comercial',
                   'Iglesia San José', 'Parque Principal', 'Estadio Municipal', 'Plaza de Mercado'],
        'mesas_por_puesto': (8, 15)
    },
    # Municipios medianos (100,000 - 500,000 habitantes)
    'medianos': {
        'puestos': ['Escuela Principal', 'Colegio Municipal', 'Centro Comunitario', 'Casa de la Cultura',
                   'Polideportivo', 'Biblioteca', 'Iglesia Central', 'Plaza Principal'],
        'mesas_por_puesto': (4, 10)
    },
    # Municipios pequeños (menos de 100,000 habitantes)
    'pequeños': {
        'puestos': ['Escuela Rural', 'Colegio Local', 'Casa Comunal', 'Iglesia', 'Alcaldía'],
        'mesas_por_puesto': (2, 6)
    }
}

def clasificar_municipio(total_votantes):
    """Clasificar municipio por tamaño según votantes registrados"""
    if total_votantes > 300000:
        return 'grandes'
    elif total_votantes > 50000:
        return 'medianos'
    else:
        return 'pequeños'

def crear_puestos_y_mesas():
    """Crear puestos de votación y mesas para municipios principales"""
    
    print("🏗️  Creando estructura electoral realista...")
    
    # Obtener municipios principales (con más votantes o capitales importantes)
    municipios_principales = Location.query.filter_by(tipo=LocationType.MUNICIPIO, activo=True).all()
    
    # Filtrar algunos municipios importantes para crear estructura completa
    municipios_seleccionados = []
    
    # Agregar capitales importantes
    capitales = ['MEDELLÍN', 'BOGOTÁ, D.C.', 'SANTIAGO DE CALI', 'BARRANQUILLA', 'CARTAGENA DE INDIAS', 
                'BUCARAMANGA', 'PEREIRA', 'MANIZALES', 'IBAGUÉ', 'NEIVA', 'VILLAVICENCIO', 'PASTO',
                'MONTERÍA', 'VALLEDUPAR', 'POPAYÁN', 'TUNJA', 'FLORENCIA', 'QUIBDÓ', 'RIOHACHA',
                'SANTA MARTA', 'SINCELEJO', 'ARMENIA', 'MOCOA', 'SAN ANDRÉS', 'LETICIA', 'INÍRIDA',
                'SAN JOSÉ DEL GUAVIARE', 'MITÚ', 'PUERTO CARREÑO', 'YOPAL', 'ARAUCA']
    
    for municipio in municipios_principales:
        if municipio.nombre_completo in capitales:
            municipios_seleccionados.append(municipio)
    
    # Agregar algunos municipios adicionales aleatoriamente
    otros_municipios = [m for m in municipios_principales if m not in municipios_seleccionados]
    municipios_seleccionados.extend(random.sample(otros_municipios, min(20, len(otros_municipios))))
    
    print(f"📊 Procesando {len(municipios_seleccionados)} municipios seleccionados...")
    
    total_puestos = 0
    total_mesas = 0
    
    for municipio in municipios_seleccionados:
        # Simular votantes registrados si no existe
        if not municipio.total_votantes_registrados:
            # Asignar votantes basado en el tipo de municipio
            if municipio.nombre_completo in capitales[:10]:  # Ciudades principales
                municipio.total_votantes_registrados = random.randint(200000, 800000)
            elif municipio.nombre_completo in capitales:  # Otras capitales
                municipio.total_votantes_registrados = random.randint(50000, 300000)
            else:  # Otros municipios
                municipio.total_votantes_registrados = random.randint(10000, 100000)
        
        # Clasificar municipio
        tipo_municipio = clasificar_municipio(municipio.total_votantes_registrados)
        config = PUESTOS_POR_MUNICIPIO[tipo_municipio]
        
        # Determinar número de puestos
        if tipo_municipio == 'grandes':
            num_puestos = random.randint(8, 12)
        elif tipo_municipio == 'medianos':
            num_puestos = random.randint(4, 8)
        else:
            num_puestos = random.randint(2, 5)
        
        # Crear puestos de votación
        puestos_nombres = random.sample(config['puestos'], min(num_puestos, len(config['puestos'])))
        
        for i, nombre_puesto in enumerate(puestos_nombres, 1):
            # Crear puesto
            puesto = Location(
                departamento_codigo=municipio.departamento_codigo,
                municipio_codigo=municipio.municipio_codigo,
                puesto_codigo=f"{i:03d}",
                mesa_codigo=None,
                nombre_completo=f"{nombre_puesto} - {municipio.nombre_completo}",
                tipo=LocationType.PUESTO,
                activo=True,
                latitud=municipio.latitud + random.uniform(-0.01, 0.01) if municipio.latitud else None,
                longitud=municipio.longitud + random.uniform(-0.01, 0.01) if municipio.longitud else None
            )
            
            # Calcular votantes por puesto
            votantes_puesto = municipio.total_votantes_registrados // num_puestos
            puesto.total_votantes_registrados = votantes_puesto
            
            db.session.add(puesto)
            db.session.flush()  # Para obtener el ID
            
            # Crear mesas para este puesto
            min_mesas, max_mesas = config['mesas_por_puesto']
            num_mesas = random.randint(min_mesas, max_mesas)
            
            # Ajustar número de mesas según votantes (aproximadamente 400 votantes por mesa)
            mesas_calculadas = max(1, votantes_puesto // 400)
            num_mesas = min(num_mesas, max(mesas_calculadas, min_mesas))
            
            for j in range(1, num_mesas + 1):
                mesa = Location(
                    departamento_codigo=municipio.departamento_codigo,
                    municipio_codigo=municipio.municipio_codigo,
                    puesto_codigo=f"{i:03d}",
                    mesa_codigo=f"{j:03d}",
                    nombre_completo=f"Mesa {j:03d} - {nombre_puesto}",
                    tipo=LocationType.MESA,
                    activo=True,
                    total_votantes_registrados=votantes_puesto // num_mesas,
                    latitud=puesto.latitud,
                    longitud=puesto.longitud
                )
                
                db.session.add(mesa)
                total_mesas += 1
            
            total_puestos += 1
        
        print(f"✅ {municipio.nombre_completo}: {num_puestos} puestos creados")
    
    # Guardar cambios
    db.session.commit()
    
    print(f"\n📈 Estructura electoral creada:")
    print(f"   - Puestos de votación: {total_puestos}")
    print(f"   - Mesas electorales: {total_mesas}")
    
    return total_puestos, total_mesas

def crear_usuarios_ejemplo():
    """Crear usuarios de ejemplo asignados a ubicaciones específicas"""
    
    print("\n👥 Creando usuarios de ejemplo...")
    
    # Obtener algunas ubicaciones para asignar usuarios
    departamentos = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO).limit(5).all()
    municipios = Location.query.filter_by(tipo=LocationType.MUNICIPIO).limit(10).all()
    puestos = Location.query.filter_by(tipo=LocationType.PUESTO).limit(15).all()
    mesas = Location.query.filter_by(tipo=LocationType.MESA).limit(20).all()
    
    usuarios_creados = 0
    
    # Crear coordinadores departamentales
    for i, dept in enumerate(departamentos, 1):
        if not User.query.filter_by(email=f'coord.dept.{dept.departamento_codigo}@sistema-electoral.gov').first():
            coord_dept = User(
                nombre=f"Coordinador Departamental {dept.nombre_completo}",
                email=f'coord.dept.{dept.departamento_codigo}@sistema-electoral.gov',
                rol=UserRole.COORDINADOR_DEPARTAMENTAL,
                ubicacion_id=dept.id,
                activo=True
            )
            coord_dept.set_password("Coord123!")
            db.session.add(coord_dept)
            usuarios_creados += 1
    
    # Crear coordinadores municipales
    for i, muni in enumerate(municipios, 1):
        if not User.query.filter_by(email=f'coord.muni.{muni.municipio_codigo}@sistema-electoral.gov').first():
            coord_muni = User(
                nombre=f"Coordinador Municipal {muni.nombre_completo}",
                email=f'coord.muni.{muni.municipio_codigo}@sistema-electoral.gov',
                rol=UserRole.COORDINADOR_MUNICIPAL,
                ubicacion_id=muni.id,
                activo=True
            )
            coord_muni.set_password("Coord123!")
            db.session.add(coord_muni)
            usuarios_creados += 1
    
    # Crear coordinadores de puesto
    for i, puesto in enumerate(puestos, 1):
        if not User.query.filter_by(email=f'coord.puesto.{puesto.puesto_codigo}@sistema-electoral.gov').first():
            coord_puesto = User(
                nombre=f"Coordinador {puesto.nombre_completo}",
                email=f'coord.puesto.{puesto.puesto_codigo}@sistema-electoral.gov',
                rol=UserRole.COORDINADOR_PUESTO,
                ubicacion_id=puesto.id,
                activo=True
            )
            coord_puesto.set_password("Coord123!")
            db.session.add(coord_puesto)
            usuarios_creados += 1
    
    # Crear testigos electorales
    for i, mesa in enumerate(mesas, 1):
        if not User.query.filter_by(email=f'testigo.{mesa.mesa_codigo}@sistema-electoral.gov').first():
            testigo = User(
                nombre=f"Testigo Electoral {mesa.nombre_completo}",
                email=f'testigo.{mesa.mesa_codigo}@sistema-electoral.gov',
                rol=UserRole.TESTIGO_ELECTORAL,
                ubicacion_id=mesa.id,
                activo=True
            )
            testigo.set_password("Testigo123!")
            db.session.add(testigo)
            usuarios_creados += 1
    
    # Crear algunos auditores
    for i in range(3):
        if not User.query.filter_by(email=f'auditor{i+1}@sistema-electoral.gov').first():
            auditor = User(
                nombre=f"Auditor del Sistema {i+1}",
                email=f'auditor{i+1}@sistema-electoral.gov',
                rol=UserRole.AUDITOR,
                activo=True
            )
            auditor.set_password("Auditor123!")
            db.session.add(auditor)
            usuarios_creados += 1
    
    db.session.commit()
    
    print(f"✅ {usuarios_creados} usuarios de ejemplo creados")
    
    return usuarios_creados

def mostrar_estadisticas():
    """Mostrar estadísticas de la estructura creada"""
    
    print("\n📊 Estadísticas de la estructura electoral:")
    
    # Contar por tipo
    dept_count = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO, activo=True).count()
    muni_count = Location.query.filter_by(tipo=LocationType.MUNICIPIO, activo=True).count()
    puesto_count = Location.query.filter_by(tipo=LocationType.PUESTO, activo=True).count()
    mesa_count = Location.query.filter_by(tipo=LocationType.MESA, activo=True).count()
    
    print(f"   📍 Departamentos: {dept_count}")
    print(f"   🏘️  Municipios: {muni_count}")
    print(f"   🏢 Puestos de votación: {puesto_count}")
    print(f"   🗳️  Mesas electorales: {mesa_count}")
    print(f"   📋 Total ubicaciones: {dept_count + muni_count + puesto_count + mesa_count}")
    
    # Contar usuarios por rol
    user_counts = {}
    for role in UserRole:
        count = User.query.filter_by(rol=role, activo=True).count()
        user_counts[role.value] = count
    
    print(f"\n👥 Usuarios por rol:")
    for role, count in user_counts.items():
        print(f"   - {role}: {count}")
    
    print(f"   📋 Total usuarios: {sum(user_counts.values())}")
    
    # Mostrar algunos ejemplos
    print(f"\n🔍 Ejemplos de estructura:")
    
    # Mostrar un departamento con su jerarquía
    dept_ejemplo = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO).first()
    if dept_ejemplo:
        municipios_dept = Location.query.filter_by(
            departamento_codigo=dept_ejemplo.departamento_codigo,
            tipo=LocationType.MUNICIPIO
        ).count()
        
        puestos_dept = Location.query.filter_by(
            departamento_codigo=dept_ejemplo.departamento_codigo,
            tipo=LocationType.PUESTO
        ).count()
        
        mesas_dept = Location.query.filter_by(
            departamento_codigo=dept_ejemplo.departamento_codigo,
            tipo=LocationType.MESA
        ).count()
        
        print(f"   🏛️  {dept_ejemplo.nombre_completo}:")
        print(f"      - Municipios: {municipios_dept}")
        print(f"      - Puestos: {puestos_dept}")
        print(f"      - Mesas: {mesas_dept}")

def main():
    """Función principal"""
    print("=== Creación de Estructura Electoral Realista ===")
    
    app = create_app()
    
    with app.app_context():
        try:
            # Verificar que existan datos base
            dept_count = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO).count()
            if dept_count == 0:
                print("❌ No se encontraron departamentos. Ejecute primero init_db.py")
                return
            
            # Crear estructura electoral
            total_puestos, total_mesas = crear_puestos_y_mesas()
            
            # Crear usuarios de ejemplo
            usuarios_creados = crear_usuarios_ejemplo()
            
            # Mostrar estadísticas
            mostrar_estadisticas()
            
            print(f"\n🎉 ¡Estructura electoral creada exitosamente!")
            print(f"   - {total_puestos} puestos de votación")
            print(f"   - {total_mesas} mesas electorales")
            print(f"   - {usuarios_creados} usuarios de ejemplo")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error: {str(e)}")
            raise

if __name__ == "__main__":
    main()