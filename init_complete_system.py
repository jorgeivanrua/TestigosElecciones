#!/usr/bin/env python3
"""
Script completo para inicializar el sistema electoral con:
- Esquema de base de datos actualizado
- Datos DIVIPOLA
- Estructura electoral realista (puestos y mesas)
- Usuarios de ejemplo
- Datos electorales de prueba
"""
import os
import random
import sqlite3
from datetime import datetime, timedelta
from app import create_app, db
from app.models.location import Location
from app.models.user import User
from app.models.form_e14 import FormE14
from app.models.form_e24 import FormE24
from app.models.enums import LocationType, UserRole, FormStatus

def update_database_schema():
    """Actualizar esquema de base de datos"""
    
    print("🔧 Actualizando esquema de base de datos...")
    
    app = create_app()
    
    with app.app_context():
        # Crear todas las tablas primero
        print("📋 Creando tablas de base de datos...")
        db.create_all()
        
        # Verificar que las tablas se crearon correctamente
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()
        
        if 'locations' not in tables:
            print("❌ Error: Tabla 'locations' no fue creada")
            return False
        
        # Verificar columnas existentes
        columns = [col['name'] for col in inspector.get_columns('locations')]
        
        # Si las columnas de coordenadas no existen, agregarlas
        if 'latitud' not in columns or 'longitud' not in columns:
            print("➕ Agregando columnas de coordenadas...")
            
            # Obtener la ruta de la base de datos
            db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
            
            # Conectar directamente a SQLite para agregar columnas
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            try:
                if 'latitud' not in columns:
                    cursor.execute("ALTER TABLE locations ADD COLUMN latitud REAL")
                    print("   ✅ Columna 'latitud' agregada")
                
                if 'longitud' not in columns:
                    cursor.execute("ALTER TABLE locations ADD COLUMN longitud REAL")
                    print("   ✅ Columna 'longitud' agregada")
                
                conn.commit()
                
            except Exception as e:
                conn.rollback()
                print(f"❌ Error agregando columnas: {str(e)}")
                raise
            finally:
                conn.close()
        
        print("✅ Esquema actualizado exitosamente")
        return True

def load_divipola_data():
    """Cargar datos DIVIPOLA con coordenadas"""
    
    print("📍 Cargando datos DIVIPOLA...")
    
    divipola_file = 'divipola.md'
    if not os.path.exists(divipola_file):
        print(f"❌ Archivo {divipola_file} no encontrado")
        return False
    
    locations_to_add = []
    departamentos_added = set()
    
    try:
        with open(divipola_file, 'r', encoding='utf-8') as file:
            lines = file.readlines()
            
            # Saltar la primera línea (header)
            for line in lines[1:]:
                line = line.strip()
                if not line:
                    continue
                
                # Dividir por tabs
                parts = line.split('\t')
                if len(parts) < 4:
                    continue
                
                codigo_depto = parts[0].strip()
                nombre_depto = parts[1].strip()
                codigo_municipio = parts[2].strip()
                nombre_municipio = parts[3].strip()
                
                # Extraer coordenadas si están disponibles
                latitud = None
                longitud = None
                if len(parts) >= 7:
                    try:
                        longitud = float(parts[5].strip().replace(',', '.'))
                        latitud = float(parts[6].strip().replace(',', '.'))
                    except (ValueError, IndexError):
                        pass
                
                # Agregar departamento si no se ha agregado antes
                if codigo_depto not in departamentos_added:
                    dept_location = Location(
                        departamento_codigo=codigo_depto,
                        municipio_codigo=None,
                        puesto_codigo=None,
                        mesa_codigo=None,
                        nombre_completo=nombre_depto,
                        tipo=LocationType.DEPARTAMENTO,
                        activo=True
                    )
                    locations_to_add.append(dept_location)
                    departamentos_added.add(codigo_depto)
                
                # Agregar municipio
                muni_location = Location(
                    departamento_codigo=codigo_depto,
                    municipio_codigo=codigo_municipio,
                    puesto_codigo=None,
                    mesa_codigo=None,
                    nombre_completo=nombre_municipio,
                    tipo=LocationType.MUNICIPIO,
                    activo=True,
                    latitud=latitud,
                    longitud=longitud
                )
                locations_to_add.append(muni_location)
        
        # Verificar si ya existen datos
        existing_count = Location.query.count()
        if existing_count > 0:
            print(f"⚠️  Ya existen {existing_count} ubicaciones. Limpiando datos anteriores...")
            Location.query.delete()
            db.session.commit()
        
        # Guardar en la base de datos
        for location in locations_to_add:
            db.session.add(location)
        
        db.session.commit()
        
        print(f"✅ Datos DIVIPOLA cargados: {len(departamentos_added)} departamentos, {len(locations_to_add) - len(departamentos_added)} municipios")
        return True
        
    except Exception as e:
        db.session.rollback()
        print(f"❌ Error al cargar datos DIVIPOLA: {str(e)}")
        return False

def create_electoral_structure():
    """Crear estructura electoral realista"""
    
    print("🏗️  Creando estructura electoral...")
    
    # Configuración de puestos por tipo de municipio
    PUESTOS_CONFIG = {
        'grandes': {
            'puestos': ['Escuela Nacional', 'Colegio Central', 'Universidad Pública', 'Centro Comunitario Norte', 
                       'Polideportivo Sur', 'Biblioteca Municipal', 'Casa de la Cultura', 'Centro Comercial'],
            'mesas_por_puesto': (8, 15),
            'num_puestos': (8, 12)
        },
        'medianos': {
            'puestos': ['Escuela Principal', 'Colegio Municipal', 'Centro Comunitario', 'Casa de la Cultura',
                       'Polideportivo', 'Biblioteca', 'Iglesia Central', 'Plaza Principal'],
            'mesas_por_puesto': (4, 10),
            'num_puestos': (4, 8)
        },
        'pequeños': {
            'puestos': ['Escuela Rural', 'Colegio Local', 'Casa Comunal', 'Iglesia', 'Alcaldía'],
            'mesas_por_puesto': (2, 6),
            'num_puestos': (2, 5)
        }
    }
    
    # Seleccionar municipios principales para crear estructura
    capitales = ['MEDELLÍN', 'BOGOTÁ, D.C.', 'SANTIAGO DE CALI', 'BARRANQUILLA', 'CARTAGENA DE INDIAS', 
                'BUCARAMANGA', 'PEREIRA', 'MANIZALES', 'IBAGUÉ', 'NEIVA', 'VILLAVICENCIO', 'PASTO',
                'MONTERÍA', 'VALLEDUPAR', 'POPAYÁN', 'TUNJA', 'ARMENIA', 'MOCOA', 'SANTA MARTA']
    
    municipios_principales = Location.query.filter(
        Location.tipo == LocationType.MUNICIPIO,
        Location.nombre_completo.in_(capitales)
    ).all()
    
    # Agregar algunos municipios adicionales
    otros_municipios = Location.query.filter(
        Location.tipo == LocationType.MUNICIPIO,
        ~Location.nombre_completo.in_(capitales)
    ).limit(10).all()
    
    municipios_seleccionados = municipios_principales + otros_municipios
    
    print(f"📊 Procesando {len(municipios_seleccionados)} municipios...")
    
    total_puestos = 0
    total_mesas = 0
    
    for municipio in municipios_seleccionados:
        # Asignar votantes registrados basado en el tipo de municipio
        if municipio.nombre_completo in capitales[:5]:  # Ciudades principales
            municipio.total_votantes_registrados = random.randint(300000, 800000)
            tipo_municipio = 'grandes'
        elif municipio.nombre_completo in capitales:  # Otras capitales
            municipio.total_votantes_registrados = random.randint(80000, 300000)
            tipo_municipio = 'medianos'
        else:  # Otros municipios
            municipio.total_votantes_registrados = random.randint(20000, 100000)
            tipo_municipio = 'pequeños'
        
        config = PUESTOS_CONFIG[tipo_municipio]
        
        # Determinar número de puestos
        min_puestos, max_puestos = config['num_puestos']
        num_puestos = random.randint(min_puestos, max_puestos)
        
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
            mesas_calculadas = max(1, votantes_puesto // 400)  # ~400 votantes por mesa
            num_mesas = min(max_mesas, max(mesas_calculadas, min_mesas))
            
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
    
    db.session.commit()
    
    print(f"✅ Estructura electoral creada: {total_puestos} puestos, {total_mesas} mesas")
    return total_puestos, total_mesas

def create_users():
    """Crear usuarios de ejemplo"""
    
    print("👥 Creando usuarios de ejemplo...")
    
    # Limpiar usuarios existentes (excepto admin)
    User.query.filter(User.email != 'admin@sistema-electoral.gov').delete()
    db.session.commit()
    
    usuarios_creados = 0
    
    # Obtener ubicaciones para asignar usuarios
    departamentos = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO).limit(5).all()
    municipios = Location.query.filter_by(tipo=LocationType.MUNICIPIO).limit(10).all()
    puestos = Location.query.filter_by(tipo=LocationType.PUESTO).limit(15).all()
    mesas = Location.query.filter_by(tipo=LocationType.MESA).limit(25).all()
    
    # Crear coordinadores departamentales
    for i, dept in enumerate(departamentos, 1):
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
        coord_puesto = User(
            nombre=f"Coordinador {puesto.nombre_completo}",
            email=f'coord.puesto.{puesto.puesto_codigo}.{puesto.municipio_codigo}@sistema-electoral.gov',
            rol=UserRole.COORDINADOR_PUESTO,
            ubicacion_id=puesto.id,
            activo=True
        )
        coord_puesto.set_password("Coord123!")
        db.session.add(coord_puesto)
        usuarios_creados += 1
    
    # Crear testigos electorales
    for i, mesa in enumerate(mesas, 1):
        testigo = User(
            nombre=f"Testigo Electoral {mesa.nombre_completo}",
            email=f'testigo.{mesa.mesa_codigo}.{mesa.puesto_codigo}.{mesa.municipio_codigo}@sistema-electoral.gov',
            rol=UserRole.TESTIGO_ELECTORAL,
            ubicacion_id=mesa.id,
            activo=True
        )
        testigo.set_password("Testigo123!")
        db.session.add(testigo)
        usuarios_creados += 1
    
    # Crear auditores
    for i in range(3):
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
    
    print(f"✅ {usuarios_creados} usuarios creados")
    return usuarios_creados

def create_sample_electoral_data():
    """Crear datos electorales de ejemplo"""
    
    print("🗳️  Creando datos electorales de ejemplo...")
    
    # Partidos políticos de ejemplo
    partidos = [
        "Partido Liberal", "Partido Conservador", "Centro Democrático", 
        "Cambio Radical", "Polo Democrático", "Alianza Verde", "Partido de la U"
    ]
    
    # Obtener algunas mesas con testigos asignados
    testigos = User.query.filter_by(rol=UserRole.TESTIGO_ELECTORAL, activo=True).limit(10).all()
    
    formularios_creados = 0
    
    for testigo in testigos:
        if not testigo.ubicacion:
            continue
        
        mesa = testigo.ubicacion
        total_votantes = mesa.total_votantes_registrados or 400
        
        # Simular participación electoral (60-85%)
        participacion = random.uniform(0.60, 0.85)
        total_votos = int(total_votantes * participacion)
        
        # Distribuir votos
        votos_nulos = random.randint(1, max(1, total_votos // 50))  # 1-2% nulos
        votos_no_marcados = random.randint(0, max(1, total_votos // 100))  # 0-1% no marcados
        votos_validos = total_votos - votos_nulos - votos_no_marcados
        
        # Distribuir votos entre partidos
        votos_partidos = {}
        votos_restantes = votos_validos
        
        for i, partido in enumerate(partidos[:-1]):
            if votos_restantes <= 0:
                votos_partidos[partido] = 0
            else:
                # Distribución aleatoria pero realista
                max_votos = min(votos_restantes, int(votos_validos * 0.4))  # Máximo 40% por partido
                votos = random.randint(0, max_votos)
                votos_partidos[partido] = votos
                votos_restantes -= votos
        
        # El último partido recibe los votos restantes
        votos_partidos[partidos[-1]] = max(0, votos_restantes)
        
        # Crear formulario E-14
        formulario = FormE14(
            usuario_id=testigo.id,
            ubicacion_id=mesa.id,
            total_votantes=total_votantes,
            votos_nulos=votos_nulos,
            votos_no_marcados=votos_no_marcados,
            total_votos=total_votos,
            votos_partidos=votos_partidos,
            votos_candidatos={},  # Por simplicidad, vacío por ahora
            imagen_url=f"/uploads/e14_images/mesa_{mesa.mesa_codigo}_ejemplo.jpg",
            estado=random.choice([FormStatus.DRAFT, FormStatus.SUBMITTED, FormStatus.APPROVED]),
            fecha_reporte=datetime.now() - timedelta(hours=random.randint(1, 48))
        )
        
        db.session.add(formulario)
        formularios_creados += 1
    
    db.session.commit()
    
    print(f"✅ {formularios_creados} formularios E-14 de ejemplo creados")
    return formularios_creados

def show_statistics():
    """Mostrar estadísticas del sistema"""
    
    print("\n📊 Estadísticas del Sistema Electoral:")
    
    # Ubicaciones
    dept_count = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO, activo=True).count()
    muni_count = Location.query.filter_by(tipo=LocationType.MUNICIPIO, activo=True).count()
    puesto_count = Location.query.filter_by(tipo=LocationType.PUESTO, activo=True).count()
    mesa_count = Location.query.filter_by(tipo=LocationType.MESA, activo=True).count()
    
    print(f"   📍 Ubicaciones:")
    print(f"      - Departamentos: {dept_count}")
    print(f"      - Municipios: {muni_count}")
    print(f"      - Puestos de votación: {puesto_count}")
    print(f"      - Mesas electorales: {mesa_count}")
    print(f"      - Total: {dept_count + muni_count + puesto_count + mesa_count}")
    
    # Usuarios
    user_counts = {}
    for role in UserRole:
        count = User.query.filter_by(rol=role, activo=True).count()
        user_counts[role.value] = count
    
    print(f"\n   👥 Usuarios:")
    for role, count in user_counts.items():
        print(f"      - {role}: {count}")
    print(f"      - Total: {sum(user_counts.values())}")
    
    # Formularios
    e14_count = FormE14.query.count()
    e24_count = FormE24.query.count()
    
    print(f"\n   📋 Formularios:")
    print(f"      - Formularios E-14: {e14_count}")
    print(f"      - Formularios E-24: {e24_count}")
    
    # Estados de formularios E-14
    if e14_count > 0:
        print(f"   📊 Estados E-14:")
        for status in FormStatus:
            count = FormE14.query.filter_by(estado=status).count()
            if count > 0:
                print(f"      - {status.value}: {count}")

def main():
    """Función principal"""
    print("=== Inicialización Completa del Sistema Electoral ===")
    
    app = create_app()
    
    with app.app_context():
        try:
            # 1. Actualizar esquema de base de datos
            if not update_database_schema():
                print("❌ Error actualizando esquema")
                return
            
            # 2. Cargar datos DIVIPOLA
            if not load_divipola_data():
                print("❌ Error cargando datos DIVIPOLA")
                return
            
            # 3. Crear estructura electoral
            total_puestos, total_mesas = create_electoral_structure()
            
            # 4. Crear usuarios
            usuarios_creados = create_users()
            
            # 5. Crear datos electorales de ejemplo
            formularios_creados = create_sample_electoral_data()
            
            # 6. Mostrar estadísticas
            show_statistics()
            
            print(f"\n🎉 ¡Sistema Electoral inicializado exitosamente!")
            print(f"   - {total_puestos} puestos de votación")
            print(f"   - {total_mesas} mesas electorales")
            print(f"   - {usuarios_creados} usuarios")
            print(f"   - {formularios_creados} formularios de ejemplo")
            
            print(f"\n🔑 Credenciales de acceso:")
            print(f"   - Admin: admin@sistema-electoral.gov / Admin123!")
            print(f"   - Coordinadores: coord.*@sistema-electoral.gov / Coord123!")
            print(f"   - Testigos: testigo.*@sistema-electoral.gov / Testigo123!")
            print(f"   - Auditores: auditor*@sistema-electoral.gov / Auditor123!")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error: {str(e)}")
            raise

if __name__ == "__main__":
    main()