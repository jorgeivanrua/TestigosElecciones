"""
Rutas de autenticación y gestión de usuarios
"""
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app.services.auth_service import AuthService
from app.utils.decorators import (
    validate_json_input, admin_required, token_required, 
    log_user_activity, role_required
)
from app.utils.validators import ElectoralValidators, DataSanitizer
from app.utils.helpers import ResponseFormatter
from app.models.enums import UserRole
from app.models.user import User
from app.models.location import Location

# Crear blueprint
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
@validate_json_input('email', 'password')
def login(validated_data):
    """Iniciar sesión"""
    try:
        email = validated_data['email'].lower().strip()
        password = validated_data['password']
        
        # Validar formato de email
        if not ElectoralValidators.validate_email(email):
            return jsonify(ResponseFormatter.error(
                "Formato de email inválido"
            )), 400
        
        # Autenticar usuario
        result = AuthService.authenticate_user(email, password)
        
        if result['success']:
            return jsonify(ResponseFormatter.success(
                data={
                    'user': result['user'],
                    'tokens': result['tokens']
                },
                message="Inicio de sesión exitoso"
            )), 200
        else:
            return jsonify(ResponseFormatter.error(
                result['message']
            )), 401
            
    except Exception as e:
        current_app.logger.error(f"Error en login: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refrescar token de acceso"""
    try:
        current_user_id = get_jwt_identity()
        result = AuthService.refresh_access_token(current_user_id)
        
        if result['success']:
            return jsonify(ResponseFormatter.success(
                data=result['tokens'],
                message="Token refrescado exitosamente"
            )), 200
        else:
            return jsonify(ResponseFormatter.error(
                result['message']
            )), 401
            
    except Exception as e:
        current_app.logger.error(f"Error en refresh: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/logout', methods=['POST'])
@token_required
@log_user_activity("Cerrar sesión")
def logout(current_user):
    """Cerrar sesión"""
    try:
        jti = get_jwt()['jti']
        result = AuthService.logout_user(jti)
        
        return jsonify(ResponseFormatter.success(
            message="Sesión cerrada exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error en logout: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/profile', methods=['GET'])
@token_required
def get_profile(current_user):
    """Obtener perfil del usuario actual"""
    try:
        # Obtener ubicaciones accesibles
        accessible_locations = current_user.get_accessible_locations()
        
        profile_data = current_user.to_dict()
        profile_data['accessible_locations'] = [
            {
                'id': loc.id,
                'nombre': loc.nombre_completo,
                'tipo': loc.tipo.value,
                'codigo': loc.get_full_hierarchy_name()
            }
            for loc in accessible_locations
        ]
        
        return jsonify(ResponseFormatter.success(
            data=profile_data,
            message="Perfil obtenido exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener perfil: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/change-password', methods=['POST'])
@token_required
@validate_json_input('current_password', 'new_password')
@log_user_activity("Cambiar contraseña")
def change_password(current_user, validated_data):
    """Cambiar contraseña del usuario actual"""
    try:
        current_password = validated_data['current_password']
        new_password = validated_data['new_password']
        
        # Verificar contraseña actual
        if not current_user.check_password(current_password):
            return jsonify(ResponseFormatter.error(
                "Contraseña actual incorrecta"
            )), 400
        
        # Validar nueva contraseña
        password_validation = ElectoralValidators.validate_password_strength(new_password)
        if not password_validation.is_valid:
            return jsonify(ResponseFormatter.error(
                "Contraseña no cumple los requisitos",
                errors=password_validation.errors
            )), 400
        
        # Cambiar contraseña
        current_user.set_password(new_password)
        current_user.save()
        
        return jsonify(ResponseFormatter.success(
            message="Contraseña cambiada exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al cambiar contraseña: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/reset-password', methods=['POST'])
@validate_json_input('email')
def reset_password(validated_data):
    """Resetear contraseña de usuario"""
    try:
        email = validated_data['email'].lower().strip()
        
        # Validar formato de email
        if not ElectoralValidators.validate_email(email):
            return jsonify(ResponseFormatter.error(
                "Formato de email inválido"
            )), 400
        
        result = AuthService.reset_password(email)
        
        return jsonify(ResponseFormatter.success(
            data={'temporary_password': result.get('temporary_password')} if result.get('temporary_password') else None,
            message=result['message']
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al resetear contraseña: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

# Rutas de gestión de usuarios (solo para administradores)

@auth_bp.route('/users', methods=['GET'])
@admin_required
def get_users(current_user):
    """Obtener lista de usuarios"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        rol_filter = request.args.get('rol')
        activo_filter = request.args.get('activo')
        
        # Construir query
        query = User.query
        
        if rol_filter:
            try:
                rol_enum = UserRole(rol_filter)
                query = query.filter_by(rol=rol_enum)
            except ValueError:
                return jsonify(ResponseFormatter.error(
                    "Rol inválido"
                )), 400
        
        if activo_filter is not None:
            activo_bool = activo_filter.lower() in ('true', '1', 'yes')
            query = query.filter_by(activo=activo_bool)
        
        # Paginación
        pagination = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        users_data = []
        for user in pagination.items:
            user_dict = user.to_dict()
            if user.ubicacion:
                user_dict['ubicacion_nombre'] = user.ubicacion.nombre_completo
            users_data.append(user_dict)
        
        return jsonify(ResponseFormatter.paginated(
            data=users_data,
            page=page,
            per_page=per_page,
            total=pagination.total
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener usuarios: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/users', methods=['POST'])
@admin_required
@validate_json_input('nombre', 'email', 'rol')
@log_user_activity("Crear usuario")
def create_user(current_user, validated_data):
    """Crear nuevo usuario"""
    try:
        # Sanitizar datos
        user_data = DataSanitizer.sanitize_user_data(validated_data)
        
        # Validar datos
        validation = ElectoralValidators.validate_user_data(user_data)
        if not validation.is_valid:
            return jsonify(ResponseFormatter.error(
                "Datos de usuario inválidos",
                errors=validation.errors
            )), 400
        
        # Verificar que la ubicación existe si se proporciona
        if user_data.get('ubicacion_id'):
            location = Location.get_by_id(user_data['ubicacion_id'])
            if not location:
                return jsonify(ResponseFormatter.error(
                    "Ubicación no encontrada"
                )), 400
        
        # Crear usuario
        result = AuthService.create_user(user_data, current_user.id)
        
        if result['success']:
            return jsonify(ResponseFormatter.success(
                data={
                    'user': result['user'],
                    'temporary_password': result.get('temporary_password')
                },
                message="Usuario creado exitosamente"
            )), 201
        else:
            return jsonify(ResponseFormatter.error(
                result['message']
            )), 400
            
    except Exception as e:
        current_app.logger.error(f"Error al crear usuario: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/users/<int:user_id>', methods=['GET'])
@admin_required
def get_user(current_user, user_id):
    """Obtener usuario por ID"""
    try:
        user = User.get_by_id(user_id)
        if not user:
            return jsonify(ResponseFormatter.error(
                "Usuario no encontrado"
            )), 404
        
        user_data = user.to_dict()
        if user.ubicacion:
            user_data['ubicacion_nombre'] = user.ubicacion.nombre_completo
        
        return jsonify(ResponseFormatter.success(
            data=user_data,
            message="Usuario obtenido exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener usuario: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/users/<int:user_id>', methods=['PUT'])
@admin_required
@log_user_activity("Actualizar usuario")
def update_user(current_user, user_id, validated_data=None):
    """Actualizar usuario"""
    try:
        if not request.is_json:
            return jsonify(ResponseFormatter.error(
                "Content-Type debe ser application/json"
            )), 400
        
        data = request.get_json()
        if not data:
            return jsonify(ResponseFormatter.error(
                "Datos JSON requeridos"
            )), 400
        
        # Sanitizar datos
        user_data = DataSanitizer.sanitize_user_data(data)
        
        # Validar datos
        validation = ElectoralValidators.validate_user_data(user_data, is_update=True)
        if not validation.is_valid:
            return jsonify(ResponseFormatter.error(
                "Datos de usuario inválidos",
                errors=validation.errors
            )), 400
        
        # Verificar que la ubicación existe si se proporciona
        if user_data.get('ubicacion_id'):
            location = Location.get_by_id(user_data['ubicacion_id'])
            if not location:
                return jsonify(ResponseFormatter.error(
                    "Ubicación no encontrada"
                )), 400
        
        # Actualizar usuario
        result = AuthService.update_user(user_id, user_data, current_user.id)
        
        if result['success']:
            return jsonify(ResponseFormatter.success(
                data=result['user'],
                message="Usuario actualizado exitosamente"
            )), 200
        else:
            return jsonify(ResponseFormatter.error(
                result['message']
            )), 400
            
    except Exception as e:
        current_app.logger.error(f"Error al actualizar usuario: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/users/<int:user_id>/deactivate', methods=['POST'])
@admin_required
@validate_json_input('justificacion')
@log_user_activity("Desactivar usuario")
def deactivate_user(current_user, user_id, validated_data):
    """Desactivar usuario"""
    try:
        justificacion = validated_data['justificacion']
        
        if not justificacion.strip():
            return jsonify(ResponseFormatter.error(
                "Justificación requerida"
            )), 400
        
        result = AuthService.deactivate_user(user_id, current_user.id, justificacion)
        
        if result['success']:
            return jsonify(ResponseFormatter.success(
                message="Usuario desactivado exitosamente"
            )), 200
        else:
            return jsonify(ResponseFormatter.error(
                result['message']
            )), 400
            
    except Exception as e:
        current_app.logger.error(f"Error al desactivar usuario: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/users/<int:user_id>/activity', methods=['GET'])
@role_required(UserRole.AUDITOR, UserRole.SISTEMAS)
def get_user_activity(current_user, user_id):
    """Obtener actividad de usuario"""
    try:
        days = request.args.get('days', 30, type=int)
        days = min(max(days, 1), 365)  # Limitar entre 1 y 365 días
        
        activity_data = AuthService.get_user_activity_summary(user_id, days)
        
        if activity_data:
            return jsonify(ResponseFormatter.success(
                data=activity_data,
                message="Actividad obtenida exitosamente"
            )), 200
        else:
            return jsonify(ResponseFormatter.error(
                "Usuario no encontrado"
            )), 404
            
    except Exception as e:
        current_app.logger.error(f"Error al obtener actividad: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@auth_bp.route('/locations', methods=['GET'])
@token_required
def get_locations(current_user):
    """Obtener ubicaciones disponibles"""
    try:
        tipo = request.args.get('tipo')
        departamento = request.args.get('departamento')
        municipio = request.args.get('municipio')
        puesto = request.args.get('puesto')
        
        # Obtener ubicaciones accesibles para el usuario
        accessible_locations = current_user.get_accessible_locations()
        
        # Filtrar por tipo si se especifica
        if tipo:
            from app.models.enums import LocationType
            try:
                tipo_enum = LocationType(tipo)
                accessible_locations = [loc for loc in accessible_locations if loc.tipo == tipo_enum]
            except ValueError:
                return jsonify(ResponseFormatter.error(
                    "Tipo de ubicación inválido"
                )), 400
        
        # Filtrar por jerarquía
        if departamento:
            accessible_locations = [loc for loc in accessible_locations if loc.departamento_codigo == departamento]
        
        if municipio:
            accessible_locations = [loc for loc in accessible_locations if loc.municipio_codigo == municipio]
        
        if puesto:
            accessible_locations = [loc for loc in accessible_locations if loc.puesto_codigo == puesto]
        
        locations_data = []
        for location in accessible_locations:
            locations_data.append({
                'id': location.id,
                'nombre_completo': location.nombre_completo,
                'tipo': location.tipo.value,
                'departamento_codigo': location.departamento_codigo,
                'municipio_codigo': location.municipio_codigo,
                'puesto_codigo': location.puesto_codigo,
                'mesa_codigo': location.mesa_codigo,
                'codigo_completo': location.get_full_hierarchy_name(),
                'total_votantes_registrados': location.total_votantes_registrados
            })
        
        return jsonify(ResponseFormatter.success(
            data=locations_data,
            message="Ubicaciones obtenidas exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener ubicaciones: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500