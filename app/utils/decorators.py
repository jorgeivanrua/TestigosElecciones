"""
Decoradores para autenticación y autorización
"""
from functools import wraps
from flask import jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app.services.auth_service import AuthService
from app.models.enums import UserRole

def token_required(f):
    """Decorador que requiere token JWT válido"""
    @wraps(f)
    @jwt_required()
    def decorated_function(*args, **kwargs):
        try:
            # Verificar si el token está en lista negra
            jti = get_jwt()['jti']
            if AuthService.is_token_blacklisted(jti):
                return jsonify({
                    'success': False,
                    'message': 'Token inválido o expirado'
                }), 401
            
            # Obtener usuario actual
            current_user_id = get_jwt_identity()
            current_user = AuthService.get_current_user(current_user_id)
            
            if not current_user or not current_user.activo:
                return jsonify({
                    'success': False,
                    'message': 'Usuario no encontrado o inactivo'
                }), 401
            
            # Agregar usuario a kwargs para uso en la función
            kwargs['current_user'] = current_user
            
            return f(*args, **kwargs)
            
        except Exception as e:
            return jsonify({
                'success': False,
                'message': 'Error de autenticación'
            }), 401
    
    return decorated_function

def role_required(*allowed_roles):
    """Decorador que requiere roles específicos"""
    def decorator(f):
        @wraps(f)
        @token_required
        def decorated_function(*args, **kwargs):
            current_user = kwargs.get('current_user')
            
            if not current_user:
                return jsonify({
                    'success': False,
                    'message': 'Usuario no autenticado'
                }), 401
            
            # Verificar si el usuario tiene uno de los roles permitidos
            if current_user.rol not in allowed_roles:
                return jsonify({
                    'success': False,
                    'message': 'Permisos insuficientes'
                }), 403
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def permission_required(resource, action):
    """Decorador que requiere permisos específicos"""
    def decorator(f):
        @wraps(f)
        @token_required
        def decorated_function(*args, **kwargs):
            current_user = kwargs.get('current_user')
            
            if not current_user:
                return jsonify({
                    'success': False,
                    'message': 'Usuario no autenticado'
                }), 401
            
            # Verificar permisos
            if not AuthService.validate_user_permissions(current_user, resource, action):
                return jsonify({
                    'success': False,
                    'message': f'No tiene permisos para {action} en {resource}'
                }), 403
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def location_access_required(location_param='location_id'):
    """Decorador que verifica acceso a ubicación específica"""
    def decorator(f):
        @wraps(f)
        @token_required
        def decorated_function(*args, **kwargs):
            current_user = kwargs.get('current_user')
            
            if not current_user:
                return jsonify({
                    'success': False,
                    'message': 'Usuario no autenticado'
                }), 401
            
            # Obtener ID de ubicación de los parámetros
            location_id = kwargs.get(location_param) or request.json.get(location_param)
            
            if location_id:
                from app.models.location import Location
                location = Location.get_by_id(location_id)
                
                if location and not current_user.can_access_location(location):
                    return jsonify({
                        'success': False,
                        'message': 'No tiene acceso a esta ubicación'
                    }), 403
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def admin_required(f):
    """Decorador que requiere rol de administrador (sistemas)"""
    @wraps(f)
    @role_required(UserRole.SISTEMAS)
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    
    return decorated_function

def auditor_or_admin_required(f):
    """Decorador que requiere rol de auditor o administrador"""
    @wraps(f)
    @role_required(UserRole.AUDITOR, UserRole.SISTEMAS)
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    
    return decorated_function

def coordinator_or_higher_required(f):
    """Decorador que requiere rol de coordinador o superior"""
    @wraps(f)
    @role_required(
        UserRole.COORDINADOR_PUESTO,
        UserRole.COORDINADOR_MUNICIPAL,
        UserRole.COORDINADOR_DEPARTAMENTAL,
        UserRole.AUDITOR,
        UserRole.SISTEMAS
    )
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    
    return decorated_function

def log_user_activity(action_description):
    """Decorador para registrar actividad del usuario"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Ejecutar función original
            result = f(*args, **kwargs)
            
            # Registrar actividad si hay usuario autenticado
            current_user = kwargs.get('current_user')
            if current_user:
                try:
                    from app.models.audit import AuditLog
                    from app.models.enums import ModificationType
                    
                    # Obtener información de la request
                    ip_address = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
                    user_agent = request.headers.get('User-Agent', '')
                    
                    AuditLog.log_modification(
                        formulario_id=0,  # 0 para actividades generales
                        formulario_tipo='ACTIVITY',
                        usuario_id=current_user.id,
                        tipo_modificacion=ModificationType.UPDATE,
                        justificacion=action_description,
                        ip_address=ip_address,
                        user_agent=user_agent[:500]  # Limitar longitud
                    )
                except Exception as e:
                    # No fallar si no se puede registrar la actividad
                    pass
            
            return result
        
        return decorated_function
    return decorator

def validate_json_input(*required_fields):
    """Decorador para validar entrada JSON"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not request.is_json:
                return jsonify({
                    'success': False,
                    'message': 'Content-Type debe ser application/json'
                }), 400
            
            data = request.get_json()
            if not data:
                return jsonify({
                    'success': False,
                    'message': 'Datos JSON requeridos'
                }), 400
            
            # Verificar campos requeridos
            missing_fields = []
            for field in required_fields:
                if field not in data or data[field] is None:
                    missing_fields.append(field)
            
            if missing_fields:
                return jsonify({
                    'success': False,
                    'message': f'Campos requeridos faltantes: {", ".join(missing_fields)}'
                }), 400
            
            # Agregar datos validados a kwargs
            kwargs['validated_data'] = data
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator