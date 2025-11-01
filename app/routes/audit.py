"""
Rutas para auditoría y trazabilidad
"""
from flask import Blueprint, request, jsonify, current_app
from app.utils.decorators import token_required, role_required, auditor_or_admin_required
from app.utils.helpers import ResponseFormatter
from app.models.enums import UserRole
from app.models.audit import AuditLog, DiscrepancyReport
from app.models.user import User

# Crear blueprint
audit_bp = Blueprint('audit', __name__)

@audit_bp.route('/logs', methods=['GET'])
@auditor_or_admin_required
def get_audit_logs(current_user):
    """Obtener logs de auditoría"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 50, type=int), 200)
        usuario_id = request.args.get('usuario_id', type=int)
        formulario_tipo = request.args.get('formulario_tipo')
        
        # Construir query
        query = AuditLog.query
        
        if usuario_id:
            query = query.filter_by(usuario_id=usuario_id)
        
        if formulario_tipo:
            query = query.filter_by(formulario_tipo=formulario_tipo)
        
        # Paginación
        pagination = query.order_by(AuditLog.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        logs_data = []
        for log in pagination.items:
            log_dict = log.to_dict(include_relations=True)
            logs_data.append(log_dict)
        
        return jsonify(ResponseFormatter.paginated(
            data=logs_data,
            page=page,
            per_page=per_page,
            total=pagination.total
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener logs de auditoría: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@audit_bp.route('/discrepancy-reports', methods=['GET'])
@auditor_or_admin_required
def get_discrepancy_reports(current_user):
    """Obtener reportes de discrepancias"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        criticas_only = request.args.get('criticas_only', 'false').lower() == 'true'
        
        # Construir query
        query = DiscrepancyReport.query
        
        if criticas_only:
            query = query.filter_by(tiene_discrepancias_criticas=True)
        
        # Paginación
        pagination = query.order_by(DiscrepancyReport.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        reports_data = []
        for report in pagination.items:
            report_dict = report.to_dict()
            if report.formulario_e24:
                report_dict['e24_info'] = report.formulario_e24.to_dict()
            reports_data.append(report_dict)
        
        return jsonify(ResponseFormatter.paginated(
            data=reports_data,
            page=page,
            per_page=per_page,
            total=pagination.total
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener reportes de discrepancias: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500