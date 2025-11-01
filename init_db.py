"""
Script de inicialización de la base de datos
"""
import os
from app import create_app, db

# Importar todos los modelos explícitamente
from app.models.enums import UserRole, LocationType, FormStatus
from app.models.user import User
from app.models.location import Location
from app.models.form_e14 import FormE14
from app.models.form_e24 import FormE24
from app.models.audit import AuditLog, Alert, DiscrepancyReport

def init_database():
    """Inicializar base de datos con datos básicos"""
    
    # Crear todas las tablas
    db.create_all()
    
    # Crear ubicaciones de ejemplo
    create_sample_locations()
    
    # Crear usuario administrador
    create_admin_user()
    
    # Crear usuarios de ejemplo
    create_sample_users()
    
    print("Base de datos inicializada exitosamente!")

def create_sample_locations():
    """Crear ubicaciones desde datos DIVIPOLA"""
    
    # Verificar si ya existen ubicaciones
    existing_count = Location.query.count()
    if existing_count > 0:
        print(f"Ya existen {existing_count} ubicaciones en la base de datos")
        return
    
    # Cargar datos DIVIPOLA
    success = load_divipola_data()
    if success:
        print("Datos DIVIPOLA cargados exitosamente")
    else:
        print("Error al cargar datos DIVIPOLA, creando ubicaciones de ejemplo...")
        create_fallback_locations()

def load_divipola_data():
    """Cargar datos de DIVIPOLA desde el archivo divipola.md"""
    
    # Verificar si el archivo existe
    divipola_file = 'divipola.md'
    if not os.path.exists(divipola_file):
        print(f"Archivo {divipola_file} no encontrado")
        return False
    
    print("Cargando datos DIVIPOLA...")
    
    try:
        locations_to_add = []
        departamentos_added = set()
        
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
                
                # Extraer coordenadas si están disponibles
                latitud = None
                longitud = None
                if len(parts) >= 7:
                    try:
                        longitud = float(parts[5].strip().replace(',', '.'))
                        latitud = float(parts[6].strip().replace(',', '.'))
                    except (ValueError, IndexError):
                        pass
                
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
        
        # Guardar en la base de datos
        for location in locations_to_add:
            db.session.add(location)
        
        db.session.commit()
        
        print(f"Datos DIVIPOLA cargados: {len(departamentos_added)} departamentos, {len(locations_to_add) - len(departamentos_added)} municipios")
        return True
        
    except Exception as e:
        db.session.rollback()
        print(f"Error al cargar datos DIVIPOLA: {str(e)}")
        return False

def create_fallback_locations():
    """Crear ubicaciones de ejemplo como fallback"""
    
    # Departamento
    dept = Location(
        departamento_codigo="01",
        nombre_completo="Departamento Central",
        tipo=LocationType.DEPARTAMENTO,
        total_votantes_registrados=500000
    )
    db.session.add(dept)
    
    # Municipio
    municipio = Location(
        departamento_codigo="01",
        municipio_codigo="001",
        nombre_completo="Municipio Capital",
        tipo=LocationType.MUNICIPIO,
        total_votantes_registrados=100000
    )
    db.session.add(municipio)
    
    # Puesto
    puesto = Location(
        departamento_codigo="01",
        municipio_codigo="001",
        puesto_codigo="0001",
        nombre_completo="Escuela Nacional Central",
        tipo=LocationType.PUESTO,
        total_votantes_registrados=2000
    )
    db.session.add(puesto)
    
    # Mesas
    for i in range(1, 6):
        mesa = Location(
            departamento_codigo="01",
            municipio_codigo="001",
            puesto_codigo="0001",
            mesa_codigo=f"{i:03d}",
            nombre_completo=f"Mesa {i:03d} - Escuela Nacional Central",
            tipo=LocationType.MESA,
            total_votantes_registrados=400
        )
        db.session.add(mesa)
    
    db.session.commit()
    print("Ubicaciones de ejemplo creadas como fallback")

def create_admin_user():
    """Crear usuario administrador"""
    
    # Verificar si ya existe
    admin = User.get_by_email("admin@sistema-electoral.gov")
    if admin:
        print("Usuario administrador ya existe")
        return
    
    admin = User(
        nombre="Administrador del Sistema",
        email="admin@sistema-electoral.gov",
        rol=UserRole.SISTEMAS,
        activo=True
    )
    admin.set_password("Admin123!")
    admin.save()
    
    print("Usuario administrador creado:")
    print("Email: admin@sistema-electoral.gov")
    print("Contraseña: Admin123!")

def create_sample_users():
    """Crear usuarios de ejemplo"""
    
    # Obtener ubicaciones (usar las primeras disponibles)
    departamento = Location.query.filter_by(tipo=LocationType.DEPARTAMENTO).first()
    municipio = Location.query.filter_by(tipo=LocationType.MUNICIPIO).first()
    puesto = Location.query.filter_by(tipo=LocationType.PUESTO).first()
    mesa1 = Location.query.filter_by(tipo=LocationType.MESA).first()
    
    # Coordinador Departamental
    coord_dept = User(
        nombre="Coordinador Departamental",
        email="coord.dept@sistema-electoral.gov",
        rol=UserRole.COORDINADOR_DEPARTAMENTAL,
        ubicacion_id=departamento.id if departamento else None,
        activo=True
    )
    coord_dept.set_password("Coord123!")
    coord_dept.save()
    
    # Coordinador Municipal
    coord_mun = User(
        nombre="Coordinador Municipal",
        email="coord.municipal@sistema-electoral.gov",
        rol=UserRole.COORDINADOR_MUNICIPAL,
        ubicacion_id=municipio.id if municipio else None,
        activo=True
    )
    coord_mun.set_password("Coord123!")
    coord_mun.save()
    
    # Coordinador de Puesto
    coord_puesto = User(
        nombre="Coordinador de Puesto",
        email="coord.puesto@sistema-electoral.gov",
        rol=UserRole.COORDINADOR_PUESTO,
        ubicacion_id=puesto.id if puesto else None,
        activo=True
    )
    coord_puesto.set_password("Coord123!")
    coord_puesto.save()
    
    # Testigo Electoral
    testigo = User(
        nombre="Testigo Electoral Mesa 001",
        email="testigo.001@sistema-electoral.gov",
        rol=UserRole.TESTIGO_ELECTORAL,
        ubicacion_id=mesa1.id if mesa1 else None,
        activo=True
    )
    testigo.set_password("Testigo123!")
    testigo.save()
    
    # Auditor
    auditor = User(
        nombre="Auditor del Sistema",
        email="auditor@sistema-electoral.gov",
        rol=UserRole.AUDITOR,
        activo=True
    )
    auditor.set_password("Auditor123!")
    auditor.save()
    
    print("Usuarios de ejemplo creados:")
    print("- Coordinador Departamental: coord.dept@sistema-electoral.gov / Coord123!")
    print("- Coordinador Municipal: coord.municipal@sistema-electoral.gov / Coord123!")
    print("- Coordinador de Puesto: coord.puesto@sistema-electoral.gov / Coord123!")
    print("- Testigo Electoral: testigo.001@sistema-electoral.gov / Testigo123!")
    print("- Auditor: auditor@sistema-electoral.gov / Auditor123!")

if __name__ == "__main__":
    app = create_app('development')
    
    with app.app_context():
        # Crear directorio de uploads si no existe
        upload_folder = app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)
        os.makedirs(os.path.join(upload_folder, 'e14_images'), exist_ok=True)
        os.makedirs(os.path.join(upload_folder, 'e24_images'), exist_ok=True)
        
        init_database()