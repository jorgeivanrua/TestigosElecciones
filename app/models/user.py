"""
Modelo de usuarios del sistema electoral
"""
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, create_refresh_token
from app import db
from app.models.base import BaseModel
from app.models.enums import UserRole

class User(BaseModel):
    """Modelo de usuario con roles y autenticación"""
    __tablename__ = 'users'
    
    # Información personal
    nombre = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # Rol y permisos
    rol = db.Column(db.Enum(UserRole), nullable=False, index=True)
    
    # Ubicación asignada
    ubicacion_id = db.Column(db.Integer, db.ForeignKey('locations.id'), nullable=True)
    
    # Estado del usuario
    activo = db.Column(db.Boolean, default=True, index=True)
    ultimo_acceso = db.Column(db.DateTime, nullable=True)
    intentos_fallidos = db.Column(db.Integer, default=0)
    bloqueado_hasta = db.Column(db.DateTime, nullable=True)
    
    # Relaciones
    ubicacion = db.relationship('Location', backref='usuarios', lazy=True)
    
    def set_password(self, password):
        """Establecer contraseña hasheada"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verificar contraseña"""
        return check_password_hash(self.password_hash, password)
    
    def generate_tokens(self):
        """Generar tokens JWT de acceso y refresh"""
        access_token = create_access_token(identity=self.id)
        refresh_token = create_refresh_token(identity=self.id)
        return {
            'access_token': access_token,
            'refresh_token': refresh_token
        }
    
    def is_blocked(self):
        """Verificar si el usuario está bloqueado"""
        if self.bloqueado_hasta:
            return datetime.utcnow() < self.bloqueado_hasta
        return False
    
    def increment_failed_attempts(self):
        """Incrementar intentos fallidos de login"""
        self.intentos_fallidos += 1
        if self.intentos_fallidos >= 5:
            # Bloquear por 30 minutos después de 5 intentos fallidos
            from datetime import timedelta
            self.bloqueado_hasta = datetime.utcnow() + timedelta(minutes=30)
        db.session.commit()
    
    def reset_failed_attempts(self):
        """Resetear intentos fallidos después de login exitoso"""
        self.intentos_fallidos = 0
        self.bloqueado_hasta = None
        self.ultimo_acceso = datetime.utcnow()
        db.session.commit()
    
    def get_accessible_locations(self):
        """Obtener ubicaciones accesibles según el rol del usuario"""
        from app.models.location import Location
        
        if self.rol == UserRole.SISTEMAS or self.rol == UserRole.AUDITOR:
            # Acceso completo a todas las ubicaciones
            return Location.query.filter_by(activo=True).all()
        
        elif self.rol == UserRole.COORDINADOR_DEPARTAMENTAL:
            # Acceso a todo el departamento
            if self.ubicacion and self.ubicacion.departamento_codigo:
                return Location.query.filter_by(
                    departamento_codigo=self.ubicacion.departamento_codigo,
                    activo=True
                ).all()
        
        elif self.rol == UserRole.COORDINADOR_MUNICIPAL:
            # Acceso a todo el municipio
            if self.ubicacion and self.ubicacion.municipio_codigo:
                return Location.query.filter_by(
                    departamento_codigo=self.ubicacion.departamento_codigo,
                    municipio_codigo=self.ubicacion.municipio_codigo,
                    activo=True
                ).all()
        
        elif self.rol == UserRole.COORDINADOR_PUESTO:
            # Acceso a todo el puesto
            if self.ubicacion and self.ubicacion.puesto_codigo:
                return Location.query.filter_by(
                    departamento_codigo=self.ubicacion.departamento_codigo,
                    municipio_codigo=self.ubicacion.municipio_codigo,
                    puesto_codigo=self.ubicacion.puesto_codigo,
                    activo=True
                ).all()
        
        elif self.rol == UserRole.TESTIGO_ELECTORAL:
            # Acceso solo a su mesa asignada
            if self.ubicacion:
                return [self.ubicacion]
        
        return []
    
    def can_access_location(self, location):
        """Verificar si el usuario puede acceder a una ubicación específica"""
        accessible_locations = self.get_accessible_locations()
        return location in accessible_locations
    
    def has_permission(self, resource, action):
        """Verificar permisos específicos del usuario"""
        permissions = {
            UserRole.SISTEMAS: ['*'],  # Acceso completo
            UserRole.AUDITOR: ['read_all', 'audit_all'],
            UserRole.COORDINADOR_DEPARTAMENTAL: ['read_department', 'approve_municipal', 'generate_reports'],
            UserRole.COORDINADOR_MUNICIPAL: ['read_municipal', 'approve_puesto', 'consolidate_data'],
            UserRole.COORDINADOR_PUESTO: ['read_puesto', 'approve_e14', 'manage_e24'],
            UserRole.TESTIGO_ELECTORAL: ['create_e14', 'read_own']
        }
        
        user_permissions = permissions.get(self.rol, [])
        return '*' in user_permissions or f"{action}_{resource}" in user_permissions
    
    @classmethod
    def authenticate(cls, email, password):
        """Autenticar usuario con email y contraseña"""
        user = cls.query.filter_by(email=email, activo=True).first()
        
        if not user:
            return None
        
        if user.is_blocked():
            return None
        
        if user.check_password(password):
            user.reset_failed_attempts()
            return user
        else:
            user.increment_failed_attempts()
            return None
    
    @classmethod
    def get_by_email(cls, email):
        """Obtener usuario por email"""
        return cls.query.filter_by(email=email).first()
    
    @classmethod
    def get_active_users(cls):
        """Obtener usuarios activos"""
        return cls.query.filter_by(activo=True).all()
    
    @classmethod
    def get_users_by_role(cls, role):
        """Obtener usuarios por rol"""
        return cls.query.filter_by(rol=role, activo=True).all()
    
    def to_dict(self, include_sensitive=False):
        """Convertir a diccionario, opcionalmente incluyendo datos sensibles"""
        data = super().to_dict()
        
        # Remover datos sensibles por defecto
        if not include_sensitive:
            data.pop('password_hash', None)
            data.pop('intentos_fallidos', None)
            data.pop('bloqueado_hasta', None)
        
        # Agregar información de ubicación
        if self.ubicacion:
            data['ubicacion_nombre'] = self.ubicacion.nombre_completo
            data['ubicacion_tipo'] = self.ubicacion.tipo.value
        
        return data
    
    def __repr__(self):
        return f'<User {self.email} ({self.rol.value})>'