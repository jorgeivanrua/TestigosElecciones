"""
Rutas para gestión de formularios E-14
"""
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
import os
from app.utils.decorators import (
    token_required, role_required, validate_json_input, 
    log_user_activity, location_access_required
)
from app.utils.validators import ElectoralValidators, DataSanitizer
from app.utils.helpers import ResponseFormatter, FileManager
from app.models.enums import UserRole, FormStatus
from app.models.form_e14 import FormE14
from app.models.location import Location
from app.models.audit import AuditLog
from app.models.enums import ModificationType

# Crear blueprint
e14_bp = Blueprint('e14', __name__)

@e14_bp.route('/forms', methods=['GET'])
@token_required
def get_e14_forms(current_user):
    """Obtener formularios E-14 según el rol del usuario"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        estado = request.args.get('estado')
        ubicacion_id = request.args.get('ubicacion_id', type=int)
        
        # Construir query base según el rol
        if current_user.rol == UserRole.TESTIGO_ELECTORAL:
            # Testigos solo ven sus propios formularios
            query = FormE14.query.filter_by(usuario_id=current_user.id)
        else:
            # Otros roles ven formularios de sus ubicaciones accesibles
            accessible_locations = current_user.get_accessible_locations()
            location_ids = [loc.id for loc in accessible_locations]
            query = FormE14.query.filter(FormE14.ubicacion_id.in_(location_ids))
        
        # Aplicar filtros
        if estado:
            try:
                estado_enum = FormStatus(estado)
                query = query.filter_by(estado=estado_enum)
            except ValueError:
                return jsonify(ResponseFormatter.error(
                    "Estado inválido"
                )), 400
        
        if ubicacion_id:
            # Verificar acceso a la ubicación
            location = Location.get_by_id(ubicacion_id)
            if not location or not current_user.can_access_location(location):
                return jsonify(ResponseFormatter.error(
                    "No tiene acceso a esta ubicación"
                )), 403
            query = query.filter_by(ubicacion_id=ubicacion_id)
        
        # Paginación
        pagination = query.order_by(FormE14.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        forms_data = []
        for form in pagination.items:
            form_dict = form.to_dict(include_relations=True)
            forms_data.append(form_dict)
        
        return jsonify(ResponseFormatter.paginated(
            data=forms_data,
            page=page,
            per_page=per_page,
            total=pagination.total
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener formularios E-14: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@e14_bp.route('/forms/<int:form_id>', methods=['GET'])
@token_required
def get_e14_form(current_user, form_id):
    """Obtener formulario E-14 específico"""
    try:
        form = FormE14.get_by_id(form_id)
        if not form:
            return jsonify(ResponseFormatter.error(
                "Formulario no encontrado"
            )), 404
        
        # Verificar acceso
        if current_user.rol == UserRole.TESTIGO_ELECTORAL:
            if form.usuario_id != current_user.id:
                return jsonify(ResponseFormatter.error(
                    "No tiene acceso a este formulario"
                )), 403
        else:
            if not current_user.can_access_location(form.ubicacion):
                return jsonify(ResponseFormatter.error(
                    "No tiene acceso a este formulario"
                )), 403
        
        form_data = form.to_dict(include_relations=True)
        
        # Incluir historial de auditoría para coordinadores y superiores
        if current_user.rol in [UserRole.COORDINADOR_PUESTO, UserRole.COORDINADOR_MUNICIPAL, 
                               UserRole.COORDINADOR_DEPARTAMENTAL, UserRole.AUDITOR, UserRole.SISTEMAS]:
            audit_logs = AuditLog.get_by_formulario(form.id, 'E14')
            form_data['audit_history'] = [log.to_dict(include_relations=True) for log in audit_logs]
        
        return jsonify(ResponseFormatter.success(
            data=form_data,
            message="Formulario obtenido exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener formulario E-14: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@e14_bp.route('/forms', methods=['POST'])
@role_required(UserRole.TESTIGO_ELECTORAL)
@log_user_activity("Crear formulario E-14")
def create_e14_form(current_user):
    """Crear nuevo formulario E-14"""
    try:
        # Verificar que se envíen datos multipart (para imagen)
        if 'imagen' not in request.files:
            return jsonify(ResponseFormatter.error(
                "Imagen del formulario E-14 requerida"
            )), 400
        
        imagen_file = request.files['imagen']
        
        # Validar imagen
        image_validation = ElectoralValidators.validate_image_file(imagen_file)
        if not image_validation.is_valid:
            return jsonify(ResponseFormatter.error(
                "Imagen inválida",
                errors=image_validation.errors
            )), 400
        
        # Obtener datos del formulario
        form_data = {}
        for field in ['ubicacion_id', 'total_votantes', 'total_votos', 'votos_nulos', 'votos_no_marcados']:
            if field in request.form:
                try:
                    form_data[field] = int(request.form[field])
                except ValueError:
                    return jsonify(ResponseFormatter.error(
                        f"Campo {field} debe ser un número entero"
                    )), 400
        
        # Obtener votos por partidos y candidatos (JSON)
        try:
            if 'votos_partidos' in request.form:
                import json
                form_data['votos_partidos'] = json.loads(request.form['votos_partidos'])
            else:
                form_data['votos_partidos'] = {}
            
            if 'votos_candidatos' in request.form:
                form_data['votos_candidatos'] = json.loads(request.form['votos_candidatos'])
            else:
                form_data['votos_candidatos'] = {}
        except json.JSONDecodeError:
            return jsonify(ResponseFormatter.error(
                "Formato JSON inválido en votos_partidos o votos_candidatos"
            )), 400
        
        # Verificar ubicación
        if 'ubicacion_id' not in form_data:
            return jsonify(ResponseFormatter.error(
                "ubicacion_id requerido"
            )), 400
        
        location = Location.get_by_id(form_data['ubicacion_id'])
        if not location:
            return jsonify(ResponseFormatter.error(
                "Ubicación no encontrada"
            )), 400
        
        # Verificar acceso a la ubicación
        if not current_user.can_access_location(location):
            return jsonify(ResponseFormatter.error(
                "No tiene acceso a esta ubicación"
            )), 403
        
        # Verificar que no exista ya un formulario para esta mesa
        existing_form = FormE14.query.filter_by(
            ubicacion_id=form_data['ubicacion_id'],
            usuario_id=current_user.id
        ).first()
        
        if existing_form:
            return jsonify(ResponseFormatter.error(
                "Ya existe un formulario E-14 para esta mesa"
            )), 400
        
        # Sanitizar y validar datos
        sanitized_data = DataSanitizer.sanitize_vote_data(form_data)
        validation = ElectoralValidators.validate_vote_data(sanitized_data)
        
        if not validation.is_valid:
            return jsonify(ResponseFormatter.error(
                "Datos de votación inválidos",
                errors=validation.errors
            )), 400
        
        # Guardar imagen
        upload_folder = current_app.config['UPLOAD_FOLDER']
        file_result = FileManager.save_uploaded_file(
            imagen_file, upload_folder, 'e14_images'
        )
        
        if not file_result['success']:
            return jsonify(ResponseFormatter.error(
                file_result['message']
            )), 400
        
        # Optimizar imagen
        FileManager.optimize_image(file_result['full_path'])
        
        # Crear formulario E-14
        form_e14 = FormE14(
            usuario_id=current_user.id,
            ubicacion_id=sanitized_data['ubicacion_id'],
            total_votantes=sanitized_data['total_votantes'],
            total_votos=sanitized_data['total_votos'],
            votos_nulos=sanitized_data['votos_nulos'],
            votos_no_marcados=sanitized_data['votos_no_marcados'],
            votos_partidos=sanitized_data['votos_partidos'],
            votos_candidatos=sanitized_data['votos_candidatos'],
            imagen_url=file_result['file_path'],
            estado=FormStatus.DRAFT
        )
        
        form_e14.save()
        
        # Log de auditoría
        AuditLog.log_modification(
            formulario_id=form_e14.id,
            formulario_tipo='E14',
            usuario_id=current_user.id,
            tipo_modificacion=ModificationType.CREATE,
            justificacion="Formulario E-14 creado"
        )
        
        return jsonify(ResponseFormatter.success(
            data=form_e14.to_dict(include_relations=True),
            message="Formulario E-14 creado exitosamente"
        )), 201
        
    except Exception as e:
        current_app.logger.error(f"Error al crear formulario E-14: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@e14_bp.route('/forms/<int:form_id>', methods=['PUT'])
@role_required(UserRole.TESTIGO_ELECTORAL)
@log_user_activity("Actualizar formulario E-14")
def update_e14_form(current_user, form_id):
    """Actualizar formulario E-14 (solo en estado borrador)"""
    try:
        form = FormE14.get_by_id(form_id)
        if not form:
            return jsonify(ResponseFormatter.error(
                "Formulario no encontrado"
            )), 404
        
        # Verificar propiedad
        if form.usuario_id != current_user.id:
            return jsonify(ResponseFormatter.error(
                "No tiene acceso a este formulario"
            )), 403
        
        # Solo se puede editar en estado borrador
        if form.estado != FormStatus.DRAFT:
            return jsonify(ResponseFormatter.error(
                "Solo se pueden editar formularios en estado borrador"
            )), 400
        
        # Procesar datos (similar a create pero sin imagen obligatoria)
        form_data = {}
        
        # Si hay nueva imagen
        if 'imagen' in request.files:
            imagen_file = request.files['imagen']
            if imagen_file.filename:
                # Validar nueva imagen
                image_validation = ElectoralValidators.validate_image_file(imagen_file)
                if not image_validation.is_valid:
                    return jsonify(ResponseFormatter.error(
                        "Imagen inválida",
                        errors=image_validation.errors
                    )), 400
                
                # Guardar nueva imagen
                upload_folder = current_app.config['UPLOAD_FOLDER']
                file_result = FileManager.save_uploaded_file(
                    imagen_file, upload_folder, 'e14_images'
                )
                
                if not file_result['success']:
                    return jsonify(ResponseFormatter.error(
                        file_result['message']
                    )), 400
                
                # Eliminar imagen anterior
                if form.imagen_url:
                    FileManager.delete_file(form.imagen_url, upload_folder)
                
                # Optimizar nueva imagen
                FileManager.optimize_image(file_result['full_path'])
                form.imagen_url = file_result['file_path']
        
        # Actualizar datos numéricos
        for field in ['total_votantes', 'total_votos', 'votos_nulos', 'votos_no_marcados']:
            if field in request.form:
                try:
                    setattr(form, field, int(request.form[field]))
                except ValueError:
                    return jsonify(ResponseFormatter.error(
                        f"Campo {field} debe ser un número entero"
                    )), 400
        
        # Actualizar votos por partidos y candidatos
        try:
            if 'votos_partidos' in request.form:
                import json
                form.votos_partidos = json.loads(request.form['votos_partidos'])
            
            if 'votos_candidatos' in request.form:
                form.votos_candidatos = json.loads(request.form['votos_candidatos'])
        except json.JSONDecodeError:
            return jsonify(ResponseFormatter.error(
                "Formato JSON inválido en votos_partidos o votos_candidatos"
            )), 400
        
        # Validar datos actualizados
        validation_data = {
            'total_votantes': form.total_votantes,
            'total_votos': form.total_votos,
            'votos_nulos': form.votos_nulos,
            'votos_no_marcados': form.votos_no_marcados,
            'votos_partidos': form.votos_partidos,
            'votos_candidatos': form.votos_candidatos
        }
        
        validation = ElectoralValidators.validate_vote_data(validation_data)
        if not validation.is_valid:
            return jsonify(ResponseFormatter.error(
                "Datos de votación inválidos",
                errors=validation.errors
            )), 400
        
        form.save()
        
        # Log de auditoría
        AuditLog.log_modification(
            formulario_id=form.id,
            formulario_tipo='E14',
            usuario_id=current_user.id,
            tipo_modificacion=ModificationType.UPDATE,
            justificacion="Formulario E-14 actualizado"
        )
        
        return jsonify(ResponseFormatter.success(
            data=form.to_dict(include_relations=True),
            message="Formulario E-14 actualizado exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al actualizar formulario E-14: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@e14_bp.route('/forms/<int:form_id>/submit', methods=['POST'])
@role_required(UserRole.TESTIGO_ELECTORAL)
@log_user_activity("Enviar formulario E-14 para revisión")
def submit_e14_form(current_user, form_id):
    """Enviar formulario E-14 para revisión"""
    try:
        form = FormE14.get_by_id(form_id)
        if not form:
            return jsonify(ResponseFormatter.error(
                "Formulario no encontrado"
            )), 404
        
        # Verificar propiedad
        if form.usuario_id != current_user.id:
            return jsonify(ResponseFormatter.error(
                "No tiene acceso a este formulario"
            )), 403
        
        # Intentar enviar para revisión
        try:
            form.submit_for_review()
            
            # Log de auditoría
            AuditLog.log_modification(
                formulario_id=form.id,
                formulario_tipo='E14',
                usuario_id=current_user.id,
                tipo_modificacion=ModificationType.SUBMIT,
                justificacion="Formulario E-14 enviado para revisión"
            )
            
            return jsonify(ResponseFormatter.success(
                data=form.to_dict(include_relations=True),
                message="Formulario enviado para revisión exitosamente"
            )), 200
            
        except ValueError as e:
            return jsonify(ResponseFormatter.error(
                str(e)
            )), 400
        
    except Exception as e:
        current_app.logger.error(f"Error al enviar formulario E-14: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@e14_bp.route('/forms/<int:form_id>/approve', methods=['POST'])
@role_required(UserRole.COORDINADOR_PUESTO, UserRole.COORDINADOR_MUNICIPAL, 
               UserRole.COORDINADOR_DEPARTAMENTAL, UserRole.SISTEMAS)
@log_user_activity("Aprobar formulario E-14")
def approve_e14_form(current_user, form_id):
    """Aprobar formulario E-14"""
    try:
        form = FormE14.get_by_id(form_id)
        if not form:
            return jsonify(ResponseFormatter.error(
                "Formulario no encontrado"
            )), 404
        
        # Verificar acceso a la ubicación
        if not current_user.can_access_location(form.ubicacion):
            return jsonify(ResponseFormatter.error(
                "No tiene acceso a este formulario"
            )), 403
        
        # Obtener comentarios opcionales
        data = request.get_json() or {}
        comentarios = data.get('comentarios')
        
        try:
            form.approve(current_user.id, comentarios)
            
            return jsonify(ResponseFormatter.success(
                data=form.to_dict(include_relations=True),
                message="Formulario aprobado exitosamente"
            )), 200
            
        except ValueError as e:
            return jsonify(ResponseFormatter.error(
                str(e)
            )), 400
        
    except Exception as e:
        current_app.logger.error(f"Error al aprobar formulario E-14: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@e14_bp.route('/forms/<int:form_id>/reject', methods=['POST'])
@role_required(UserRole.COORDINADOR_PUESTO, UserRole.COORDINADOR_MUNICIPAL, 
               UserRole.COORDINADOR_DEPARTAMENTAL, UserRole.SISTEMAS)
@validate_json_input('comentarios')
@log_user_activity("Rechazar formulario E-14")
def reject_e14_form(current_user, form_id, validated_data):
    """Rechazar formulario E-14"""
    try:
        form = FormE14.get_by_id(form_id)
        if not form:
            return jsonify(ResponseFormatter.error(
                "Formulario no encontrado"
            )), 404
        
        # Verificar acceso a la ubicación
        if not current_user.can_access_location(form.ubicacion):
            return jsonify(ResponseFormatter.error(
                "No tiene acceso a este formulario"
            )), 403
        
        comentarios = validated_data['comentarios']
        
        try:
            form.reject(current_user.id, comentarios)
            
            return jsonify(ResponseFormatter.success(
                data=form.to_dict(include_relations=True),
                message="Formulario rechazado exitosamente"
            )), 200
            
        except ValueError as e:
            return jsonify(ResponseFormatter.error(
                str(e)
            )), 400
        
    except Exception as e:
        current_app.logger.error(f"Error al rechazar formulario E-14: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500

@e14_bp.route('/consolidation', methods=['GET'])
@role_required(UserRole.COORDINADOR_MUNICIPAL, UserRole.COORDINADOR_DEPARTAMENTAL, 
               UserRole.AUDITOR, UserRole.SISTEMAS)
def get_e14_consolidation(current_user):
    """Obtener consolidación de formularios E-14"""
    try:
        departamento = request.args.get('departamento')
        municipio = request.args.get('municipio')
        puesto = request.args.get('puesto')
        
        # Obtener formularios aprobados según la jerarquía
        formularios = FormE14.get_approved_by_location_hierarchy(
            departamento=departamento,
            municipio=municipio,
            puesto=puesto
        )
        
        if not formularios:
            return jsonify(ResponseFormatter.success(
                data={
                    'consolidated_data': {},
                    'statistics': {},
                    'forms_count': 0
                },
                message="No hay formularios aprobados para consolidar"
            )), 200
        
        # Consolidar datos
        from app.utils.helpers import DataProcessor
        consolidated_data = DataProcessor.consolidate_e14_data(formularios)
        statistics = DataProcessor.calculate_statistics(consolidated_data)
        
        return jsonify(ResponseFormatter.success(
            data={
                'consolidated_data': consolidated_data,
                'statistics': statistics,
                'forms_count': len(formularios),
                'location_filter': {
                    'departamento': departamento,
                    'municipio': municipio,
                    'puesto': puesto
                }
            },
            message="Consolidación obtenida exitosamente"
        )), 200
        
    except Exception as e:
        current_app.logger.error(f"Error en consolidación E-14: {str(e)}")
        return jsonify(ResponseFormatter.error(
            "Error interno del servidor"
        )), 500