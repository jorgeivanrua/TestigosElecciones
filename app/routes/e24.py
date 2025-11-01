"""
Rutas para gestión de formularios E-24
"""
from flask import Blueprint, request, jsonify, current_app
import json
from app.utils.decorators import (
    token_required, role_required, validate_json_input, 
    log_user_activity
)
from app.utils.validators import ElectoralValidators, DataSanitizer
from app.utils.helpers import ResponseFormatter, FileManager
from app.models.enums import UserRole, FormStatus
from app.models.form_e24 import FormE24
from app.models.audit import AuditLog
from app.models.enums import ModificationType

# Crear blueprint
e24_bp = Blueprint('e24', __name__)

@e24_bp.route('/forms', methods=['GET'])
@role_required(UserRole.COORDINADOR_PUESTO, UserRole.COORDINADOR_MUNICIPAL, 
               UserRole.COORDINADOR_DEPARTAMENTAL, UserRole.AUDITOR, UserRole.SISTEMAS)
def get_e24_forms(current_user):
    """Obtener formularios E-24"""
    try:
        departamento = request.args.get('departamento')
        municipio = request.args.get('municipio')
        puesto = request.args.get('puesto')
        estado = request.args.get('estado')
        
        # Construir query base
        query = FormE24.query
        
        # Filtrar por ubicación según rol del usuario
        if current_user.rol == UserRole.COORDINADOR_PUESTO:
            if current_user.ubicacion:
                query = query.filter_by(
                    departamento_codigo=current_user.ubicacion.departamento_codigo,
                    municipio_codigo=current_user.ubicacion.municipio_codigo,
                    puesto_codigo=current_user.ubicacion.puesto_codigo
                )
        elif current_user.rol == UserRole.COORDINADOR_MUNICIPAL:
            if current_user.ubicacion:
                query = query.filter_by(
                    departamento_codigo=current_user.ubicacion.departamento_codigo,
                    municipio_codigo=current_user.ubicacion.municipio_codigo
                )
        elif current_user.rol == UserRole.COORDINADOR_DEPARTAMENTAL:
            if current_user.ubicacion:
                query = query.filter_by(
                    departamento_codigo=current_user.ubicacion.departamento_codigo
                )
        
        # Aplicar filtros adicionales
        if departamento:
            query = query.filter_by(departamento_codigo=departamento)
        if municipio:
            query = query.filter_by(municipio_codigo=municipio)
        if puesto:
            query = query.filter_by(puesto_codigo=puesto)
        if estado:
            try:
                estado_enum = FormStatus(estado)
                query = query.filter_by(estado=estado_enum)
            except ValueError:
                return jsonify(ResponseFormatter.error(
                    "Estado inválido"
                )), 400
        
        forms = query.order_by(FormE24.created_at.desc()).all()
        forms_data = [form.to_dict(include_relations=True) for form in forms]
        
        return jsonify(ResponseFormatter.success(
            data=forms_data,
            message="Formularios E-24 obtenidos exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener formularios E-24: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@e24_bp.route('/forms', methods=['POST'])
@role_required(UserRole.COORDINADOR_PUESTO)
@log_user_activity("Crear formulario E-24")
def create_e24_form(current_user):
    """Crear formulario E-24"""
    try:
        # Verificar imagen
        if 'imagen' not in request.files:
            return jsonify(ResponseFormatter.error(
                "Imagen del formulario E-24 requerida"
            )), 400
        
        imagen_file = request.files['imagen']
        
        # Validar imagen
        image_validation = ElectoralValidators.validate_image_file(imagen_file)
        if not image_validation.is_valid:
            return jsonify(ResponseFormatter.error(
                "Imagen inválida",
                errors=image_validation.errors
            )), 400
        
        # Obtener códigos de ubicación
        departamento_codigo = request.form.get('departamento_codigo')
        municipio_codigo = request.form.get('municipio_codigo')
        puesto_codigo = request.form.get('puesto_codigo')
        
        if not all([departamento_codigo, municipio_codigo, puesto_codigo]):
            return jsonify(ResponseFormatter.error(
                "Códigos de departamento, municipio y puesto requeridos"
            )), 400
        
        # Validar códigos
        location_validation = ElectoralValidators.validate_location_codes(
            departamento_codigo, municipio_codigo, puesto_codigo
        )
        if not location_validation.is_valid:
            return jsonify(ResponseFormatter.error(
                "Códigos de ubicación inválidos",
                errors=location_validation.errors
            )), 400
        
        # Verificar que no exista ya un E-24 para este puesto
        existing_form = FormE24.get_by_puesto(
            departamento_codigo, municipio_codigo, puesto_codigo
        )
        if existing_form:
            return jsonify(ResponseFormatter.error(
                "Ya existe un formulario E-24 para este puesto"
            )), 400
        
        # Obtener datos digitados
        try:
            datos_digitados_str = request.form.get('datos_digitados')
            if not datos_digitados_str:
                return jsonify(ResponseFormatter.error(
                    "Datos digitados requeridos"
                )), 400
            
            datos_digitados = json.loads(datos_digitados_str)
        except json.JSONDecodeError:
            return jsonify(ResponseFormatter.error(
                "Formato JSON inválido en datos_digitados"
            )), 400
        
        # Validar datos
        validation = ElectoralValidators.validate_vote_data(datos_digitados)
        if not validation.is_valid:
            return jsonify(ResponseFormatter.error(
                "Datos de votación inválidos",
                errors=validation.errors
            )), 400
        
        # Guardar imagen
        upload_folder = current_app.config['UPLOAD_FOLDER']
        file_result = FileManager.save_uploaded_file(
            imagen_file, upload_folder, 'e24_images'
        )
        
        if not file_result['success']:
            return jsonify(ResponseFormatter.error(
                file_result['message']
            )), 400
        
        # Optimizar imagen
        FileManager.optimize_image(file_result['full_path'])
        
        # Crear formulario E-24
        form_e24 = FormE24(
            departamento_codigo=departamento_codigo,
            municipio_codigo=municipio_codigo,
            puesto_codigo=puesto_codigo,
            coordinador_puesto_id=current_user.id,
            imagen_url=file_result['file_path'],
            datos_digitados=datos_digitados,
            estado=FormStatus.DRAFT
        )
        
        form_e24.save()
        
        # Log de auditoría
        AuditLog.log_modification(
            formulario_id=form_e24.id,
            formulario_tipo='E24',
            usuario_id=current_user.id,
            tipo_modificacion=ModificationType.CREATE,
            justificacion="Formulario E-24 creado"
        )
        
        return jsonify(ResponseFormatter.success(
            data=form_e24.to_dict(include_relations=True),
            message="Formulario E-24 creado exitosamente"
        )), 201
        
    except Exception as e:
        current_app.logger.error(f"Error al crear formulario E-24: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@e24_bp.route('/forms/<int:form_id>/compare', methods=['GET'])
@role_required(UserRole.COORDINADOR_PUESTO, UserRole.COORDINADOR_MUNICIPAL, 
               UserRole.COORDINADOR_DEPARTAMENTAL, UserRole.AUDITOR, UserRole.SISTEMAS)
def compare_e24_with_e14(current_user, form_id):
    """Comparar formulario E-24 con totales E-14"""
    try:
        form = FormE24.get_by_id(form_id)
        if not form:
            return jsonify(ResponseFormatter.error(
                "Formulario E-24 no encontrado"
            )), 404
        
        # Realizar comparación
        comparison_result = form.compare_with_e14_totals()
        
        # Si hay discrepancias críticas, crear reporte
        if comparison_result.get('has_critical_discrepancies'):
            from app.models.audit import DiscrepancyReport
            report = DiscrepancyReport.create_from_comparison(
                form, comparison_result, current_user.id
            )
            comparison_result['discrepancy_report_id'] = report.id
        
        return jsonify(ResponseFormatter.success(
            data=comparison_result,
            message="Comparación realizada exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error en comparación E-24/E-14: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500