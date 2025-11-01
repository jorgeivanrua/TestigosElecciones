"""
Rutas de administración del sistema
"""
from flask import Blueprint, request, jsonify, current_app
from app.utils.decorators import admin_required, validate_json_input, log_user_activity
from app.utils.helpers import ResponseFormatter
from app.models.location import Location
from app.models.enums import LocationType
from app.models.user import User

# Crear blueprint
admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/locations', methods=['POST'])
@admin_required
@validate_json_input('nombre_completo', 'tipo', 'departamento_codigo')
@log_user_activity("Crear ubicación")
def create_location(current_user, validated_data):
    """Crear nueva ubicación"""
    try:
        # Validar tipo de ubicación
        try:
            tipo_enum = LocationType(validated_data['tipo'])
        except ValueError:
            return jsonify(ResponseFormatter.error(
                "Tipo de ubicación inválido"
            )), 400
        
        # Crear ubicación
        location = Location(
            nombre_completo=validated_data['nombre_completo'],
            tipo=tipo_enum,
            departamento_codigo=validated_data['departamento_codigo'],
            municipio_codigo=validated_data.get('municipio_codigo'),
            puesto_codigo=validated_data.get('puesto_codigo'),
            mesa_codigo=validated_data.get('mesa_codigo'),
            total_votantes_registrados=validated_data.get('total_votantes_registrados', 0),
            activo=validated_data.get('activo', True)
        )
        
        location.save()
        
        return jsonify(ResponseFormatter.success(
            data=location.to_dict(),
            message="Ubicación creada exitosamente"
        )), 201
        
    except Exception as e:
        current_app.logger.error(f"Error al crear ubicación: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@admin_bp.route('/system-stats', methods=['GET'])
@admin_required
def get_system_stats(current_user):
    """Obtener estadísticas del sistema"""
    try:
        from app.models.form_e14 import FormE14
        from app.models.form_e24 import FormE24
        from app.models.audit import Alert
        
        stats = {
            'users': {
                'total': User.query.count(),
                'active': User.query.filter_by(activo=True).count(),
                'by_role': {}
            },
            'locations': {
                'total': Location.query.count(),
                'by_type': {}
            },
            'forms_e14': {
                'total': FormE14.query.count(),
                'by_status': {}
            },
            'forms_e24': {
                'total': FormE24.query.count(),
                'by_status': {}
            },
            'alerts': {
                'active': Alert.get_active_alerts().__len__(),
                'total': Alert.query.count()
            }
        }
        
        # Estadísticas por rol
        from app.models.enums import UserRole
        for role in UserRole:
            count = User.query.filter_by(rol=role, activo=True).count()
            stats['users']['by_role'][role.value] = count
        
        # Estadísticas por tipo de ubicación
        for tipo in LocationType:
            count = Location.query.filter_by(tipo=tipo, activo=True).count()
            stats['locations']['by_type'][tipo.value] = count
        
        return jsonify(ResponseFormatter.success(
            data=stats,
            message="Estadísticas obtenidas exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener estadísticas: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500