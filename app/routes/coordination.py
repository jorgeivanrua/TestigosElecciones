"""
Rutas para coordinación y gestión de flujos
"""
from flask import Blueprint, request, jsonify, current_app
from app.utils.decorators import token_required, role_required, log_user_activity
from app.utils.helpers import ResponseFormatter, DataProcessor
from app.models.enums import UserRole, FormStatus
from app.models.form_e14 import FormE14
from app.models.form_e24 import FormE24
from app.models.audit import Alert

# Crear blueprint
coordination_bp = Blueprint('coordination', __name__)

@coordination_bp.route('/dashboard', methods=['GET'])
@role_required(UserRole.COORDINADOR_PUESTO, UserRole.COORDINADOR_MUNICIPAL, 
               UserRole.COORDINADOR_DEPARTAMENTAL)
def get_coordination_dashboard(current_user):
    """Obtener dashboard de coordinación"""
    try:
        # Obtener ubicaciones accesibles
        accessible_locations = current_user.get_accessible_locations()
        location_ids = [loc.id for loc in accessible_locations]
        
        # Estadísticas de formularios E-14
        e14_stats = {
            'total': FormE14.query.filter(FormE14.ubicacion_id.in_(location_ids)).count(),
            'pending': FormE14.query.filter(
                FormE14.ubicacion_id.in_(location_ids),
                FormE14.estado.in_([FormStatus.SUBMITTED, FormStatus.UNDER_REVIEW])
            ).count(),
            'approved': FormE14.query.filter(
                FormE14.ubicacion_id.in_(location_ids),
                FormE14.estado == FormStatus.APPROVED
            ).count(),
            'rejected': FormE14.query.filter(
                FormE14.ubicacion_id.in_(location_ids),
                FormE14.estado == FormStatus.REJECTED
            ).count()
        }
        
        # Alertas activas
        active_alerts = Alert.get_active_alerts()
        alerts_for_user = [
            alert for alert in active_alerts 
            if not alert.ubicacion_id or alert.ubicacion_id in location_ids
        ]
        
        # Formularios pendientes de revisión
        pending_forms = FormE14.get_pending_review(location_ids)
        
        dashboard_data = {
            'user_info': current_user.to_dict(),
            'accessible_locations_count': len(accessible_locations),
            'e14_statistics': e14_stats,
            'active_alerts_count': len(alerts_for_user),
            'pending_forms_count': len(pending_forms),
            'recent_alerts': [alert.to_dict(include_relations=True) for alert in alerts_for_user[:5]],
            'recent_pending_forms': [form.to_dict(include_relations=True) for form in pending_forms[:10]]
        }
        
        return jsonify(ResponseFormatter.success(
            data=dashboard_data,
            message="Dashboard obtenido exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error en dashboard de coordinación: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@coordination_bp.route('/pending-forms', methods=['GET'])
@role_required(UserRole.COORDINADOR_PUESTO, UserRole.COORDINADOR_MUNICIPAL, 
               UserRole.COORDINADOR_DEPARTAMENTAL)
def get_pending_forms(current_user):
    """Obtener formularios pendientes de revisión"""
    try:
        # Obtener ubicaciones accesibles
        accessible_locations = current_user.get_accessible_locations()
        location_ids = [loc.id for loc in accessible_locations]
        
        # Filtros
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        
        # Obtener formularios pendientes
        query = FormE14.query.filter(
            FormE14.ubicacion_id.in_(location_ids),
            FormE14.estado.in_([FormStatus.SUBMITTED, FormStatus.UNDER_REVIEW])
        ).order_by(FormE14.created_at.asc())  # Más antiguos primero
        
        pagination = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        forms_data = []
        for form in pagination.items:
            form_dict = form.to_dict(include_relations=True)
            # Agregar tiempo de espera
            from datetime import datetime
            waiting_hours = (datetime.utcnow() - form.created_at).total_seconds() / 3600
            form_dict['waiting_hours'] = round(waiting_hours, 1)
            forms_data.append(form_dict)
        
        return jsonify(ResponseFormatter.paginated(
            data=forms_data,
            page=page,
            per_page=per_page,
            total=pagination.total
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener formularios pendientes: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@coordination_bp.route('/alerts', methods=['GET'])
@token_required
def get_alerts(current_user):
    """Obtener alertas del sistema"""
    try:
        # Filtros
        severidad = request.args.get('severidad')
        estado = request.args.get('estado', 'active')
        
        # Obtener alertas según el rol
        if current_user.rol in [UserRole.AUDITOR, UserRole.SISTEMAS]:
            # Acceso completo a todas las alertas
            alerts = Alert.get_active_alerts()
        else:
            # Solo alertas de ubicaciones accesibles
            accessible_locations = current_user.get_accessible_locations()
            location_ids = [loc.id for loc in accessible_locations]
            alerts = []
            for alert in Alert.get_active_alerts():
                if not alert.ubicacion_id or alert.ubicacion_id in location_ids:
                    alerts.append(alert)
        
        # Filtrar por severidad si se especifica
        if severidad:
            from app.models.enums import AlertSeverity
            try:
                severidad_enum = AlertSeverity(severidad)
                alerts = [alert for alert in alerts if alert.severidad == severidad_enum]
            except ValueError:
                return jsonify(ResponseFormatter.error(
                    "Severidad inválida"
                )), 400
        
        alerts_data = [alert.to_dict(include_relations=True) for alert in alerts]
        
        return jsonify(ResponseFormatter.success(
            data=alerts_data,
            message="Alertas obtenidas exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener alertas: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500