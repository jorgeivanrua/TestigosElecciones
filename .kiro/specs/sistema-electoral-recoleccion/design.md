# Documento de Diseño - Sistema Electoral de Recolección y Alertas Tempranas

## Visión General

El Sistema Electoral de Recolección y Alertas Tempranas es una aplicación web que gestiona el flujo completo de datos electorales desde la captura inicial hasta la consolidación departamental. El sistema implementa un flujo jerárquico de validación con trazabilidad completa y detección automática de discrepancias.

## Arquitectura

### Stack Tecnológico

- **Backend**: Python 3.9+ con Flask 2.x
- **Base de Datos**: SQLite con SQLAlchemy ORM
- **Frontend**: HTML5, CSS3, JavaScript vanilla con componentes modulares
- **Autenticación**: JWT (JSON Web Tokens)
- **Almacenamiento de Archivos**: Sistema de archivos local con opción de migración a cloud
- **Validación**: Marshmallow para serialización y validación de datos
- **Logging**: Python logging con rotación de archivos

### Arquitectura de Capas

```
┌─────────────────────────────────────┐
│           Frontend Layer            │
│  (HTML/CSS/JS + Templates Jinja2)   │
├─────────────────────────────────────┤
│            API Layer                │
│        (Flask Routes/Blueprints)    │
├─────────────────────────────────────┤
│          Service Layer              │
│     (Lógica de Negocio)            │
├─────────────────────────────────────┤
│          Data Access Layer          │
│      (SQLAlchemy Models/ORM)        │
├─────────────────────────────────────┤
│          Database Layer             │
│           (SQLite)                  │
└─────────────────────────────────────┘
```

### Estructura de Directorios

```
sistema-electoral/
├── app/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── location.py
│   │   ├── form_e14.py
│   │   ├── form_e24.py
│   │   ├── audit.py
│   │   └── report.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── e14.py
│   │   ├── e24.py
│   │   ├── coordination.py
│   │   ├── audit.py
│   │   └── admin.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── validation_service.py
│   │   ├── consolidation_service.py
│   │   ├── alert_service.py
│   │   └── report_service.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── auth/
│   │   ├── testigo/
│   │   ├── coordinador/
│   │   ├── auditor/
│   │   └── admin/
│   ├── static/
│   │   ├── css/
│   │   ├── js/
│   │   └── uploads/
│   └── utils/
│       ├── __init__.py
│       ├── decorators.py
│       ├── validators.py
│       └── helpers.py
├── config/
│   ├── __init__.py
│   ├── development.py
│   ├── production.py
│   └── testing.py
├── migrations/
├── tests/
└── requirements.txt
```

## Componentes y Interfaces

### 1. Módulo de Autenticación

**Componentes:**
- `AuthService`: Gestión de autenticación JWT
- `UserModel`: Modelo de usuario con roles
- `RolePermissionManager`: Control de acceso basado en roles

**Interfaces:**
```python
class AuthService:
    def authenticate(username: str, password: str) -> dict
    def generate_token(user: User) -> str
    def validate_token(token: str) -> User
    def refresh_token(token: str) -> str

class RolePermissionManager:
    def check_permission(user: User, resource: str, action: str) -> bool
    def get_accessible_locations(user: User) -> List[Location]
```

### 2. Módulo de Gestión E-14

**Componentes:**
- `E14Service`: Lógica de negocio para formularios E-14
- `E14Model`: Modelo de datos E-14
- `ImageUploadHandler`: Gestión de subida de imágenes
- `E14Validator`: Validaciones específicas E-14

**Interfaces:**
```python
class E14Service:
    def create_form(user: User, data: dict, image: File) -> E14Form
    def validate_form_data(data: dict) -> ValidationResult
    def submit_for_review(form_id: int, user: User) -> bool
    def get_forms_by_location(location: Location) -> List[E14Form]

class E14Validator:
    def validate_vote_totals(data: dict) -> ValidationResult
    def validate_image_requirements(image: File) -> ValidationResult
```

### 3. Módulo de Coordinación

**Componentes:**
- `CoordinationService`: Lógica de revisión y aprobación
- `E24Service`: Gestión de formularios E-24
- `DiscrepancyDetector`: Detección de discrepancias
- `ConsolidationService`: Consolidación de datos

**Interfaces:**
```python
class CoordinationService:
    def review_e14_form(coordinator: User, form_id: int, action: str, comments: str) -> bool
    def approve_form(form_id: int, coordinator: User) -> bool
    def reject_form(form_id: int, coordinator: User, reason: str) -> bool
    def modify_form_data(form_id: int, changes: dict, justification: str) -> bool

class DiscrepancyDetector:
    def compare_e14_e24(e14_data: dict, e24_data: dict) -> DiscrepancyReport
    def detect_anomalies(consolidated_data: dict) -> List[Anomaly]
```

### 4. Módulo de Alertas y Notificaciones

**Componentes:**
- `AlertService`: Sistema de alertas en tiempo real
- `NotificationManager`: Gestión de notificaciones
- `EscalationHandler`: Escalamiento automático

**Interfaces:**
```python
class AlertService:
    def create_discrepancy_alert(discrepancy: Discrepancy) -> Alert
    def create_timeout_alert(form_id: int, level: str) -> Alert
    def notify_coordinators(alert: Alert) -> bool
    def escalate_alert(alert_id: int) -> bool
```

## Modelos de Datos

### 1. Modelo de Usuario y Roles

```python
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.Enum(UserRole), nullable=False)
    ubicacion_id = db.Column(db.Integer, db.ForeignKey('location.id'))
    activo = db.Column(db.Boolean, default=True)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relaciones
    ubicacion = db.relationship('Location', backref='usuarios')
    formularios_e14 = db.relationship('FormE14', backref='testigo')
```

### 2. Modelo Geográfico

```python
class Location(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    departamento_codigo = db.Column(db.String(10), nullable=False)
    municipio_codigo = db.Column(db.String(10))
    puesto_codigo = db.Column(db.String(10))
    mesa_codigo = db.Column(db.String(10))
    nombre_completo = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.Enum(LocationType), nullable=False)
    
    # Índices para consultas eficientes
    __table_args__ = (
        db.Index('idx_location_codes', 'departamento_codigo', 'municipio_codigo', 'puesto_codigo'),
    )
```

### 3. Modelo Formulario E-14

```python
class FormE14(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    ubicacion_id = db.Column(db.Integer, db.ForeignKey('location.id'), nullable=False)
    
    # Datos electorales
    total_votantes = db.Column(db.Integer, nullable=False)
    votos_nulos = db.Column(db.Integer, nullable=False)
    votos_no_marcados = db.Column(db.Integer, nullable=False)
    total_votos = db.Column(db.Integer, nullable=False)
    votos_partidos = db.Column(db.JSON, nullable=False)
    votos_candidatos = db.Column(db.JSON, nullable=False)
    
    # Metadatos
    imagen_url = db.Column(db.String(255), nullable=False)
    estado = db.Column(db.Enum(FormStatus), default=FormStatus.DRAFT)
    fecha_reporte = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relaciones
    ubicacion = db.relationship('Location', backref='formularios_e14')
    modificaciones = db.relationship('AuditLog', backref='formulario_e14')
```

### 4. Sistema de Auditoría

```python
class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    formulario_id = db.Column(db.Integer, nullable=False)
    formulario_tipo = db.Column(db.String(10), nullable=False)  # 'E14' o 'E24'
    usuario_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    campo_modificado = db.Column(db.String(100))
    valor_anterior = db.Column(db.Text)
    valor_nuevo = db.Column(db.Text)
    tipo_modificacion = db.Column(db.Enum(ModificationType), nullable=False)
    justificacion = db.Column(db.Text)
    fecha_modificacion = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relaciones
    usuario = db.relationship('User', backref='modificaciones')
```

## Manejo de Errores

### Estrategia de Manejo de Errores

1. **Errores de Validación**: Capturados en el service layer y retornados como ValidationResult
2. **Errores de Base de Datos**: Manejados con rollback automático y logging
3. **Errores de Autenticación**: Respuestas HTTP 401/403 con mensajes específicos
4. **Errores de Sistema**: Logging completo con notificación a administradores

### Clases de Error Personalizadas

```python
class ElectoralSystemError(Exception):
    """Excepción base del sistema electoral"""
    pass

class ValidationError(ElectoralSystemError):
    """Error de validación de datos"""
    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message

class PermissionError(ElectoralSystemError):
    """Error de permisos de usuario"""
    pass

class DiscrepancyError(ElectoralSystemError):
    """Error por discrepancias críticas"""
    pass
```

## Estrategia de Testing

### Niveles de Testing

1. **Unit Tests**: Testing de servicios y validadores individuales
2. **Integration Tests**: Testing de flujos completos E-14/E-24
3. **API Tests**: Testing de endpoints REST
4. **UI Tests**: Testing de interfaces críticas con Selenium

### Cobertura de Testing

- **Validaciones de Datos**: 100% cobertura de reglas de negocio
- **Flujos de Aprobación**: Testing de todos los estados posibles
- **Sistema de Alertas**: Testing de condiciones de disparo
- **Seguridad**: Testing de autenticación y autorización

### Datos de Prueba

```python
class TestDataFactory:
    @staticmethod
    def create_test_user(role: UserRole) -> User:
        # Crear usuario de prueba
        
    @staticmethod
    def create_test_e14_form(valid: bool = True) -> dict:
        # Crear datos E-14 de prueba
        
    @staticmethod
    def create_test_location_hierarchy() -> List[Location]:
        # Crear jerarquía geográfica de prueba
```

## Consideraciones de Seguridad

### Autenticación y Autorización

- **JWT Tokens**: Expiración configurable, refresh tokens
- **Role-Based Access Control**: Permisos granulares por recurso
- **Session Management**: Invalidación automática por inactividad
- **Password Security**: Hashing con bcrypt, políticas de contraseñas

### Protección de Datos

- **Audit Trail**: Logging completo de todas las modificaciones
- **Data Encryption**: Encriptación de datos sensibles en reposo
- **Input Validation**: Sanitización de todas las entradas
- **File Upload Security**: Validación de tipos y tamaños de archivo

### Monitoreo de Seguridad

- **Failed Login Attempts**: Bloqueo temporal por intentos fallidos
- **Suspicious Activity**: Detección de patrones anómalos
- **Data Integrity Checks**: Verificación periódica de consistencia
- **Access Logging**: Registro completo de accesos al sistema

## Configuración y Despliegue

### Variables de Configuración

```python
class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    
    # Configuración de alertas
    DISCREPANCY_THRESHOLD = 0.05  # 5% diferencia para alertas
    TIMEOUT_HOURS = 24  # Horas para escalamiento
```

### Estructura de Base de Datos

La base de datos SQLite será inicializada con:
- Esquema completo de tablas
- Índices para optimización de consultas
- Datos maestros (departamentos, municipios)
- Usuario administrador inicial
- Configuración de sistema por defecto