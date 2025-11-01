"""
Modelo de formularios E-14 (Testigos Electorales)
"""
import json
from sqlalchemy.ext.hybrid import hybrid_property
from app import db
from app.models.base import BaseModel
from app.models.enums import FormStatus

class FormE14(BaseModel):
    """Modelo para formularios E-14 de testigos electorales"""
    __tablename__ = 'forms_e14'
    
    # Relaciones
    usuario_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    ubicacion_id = db.Column(db.Integer, db.ForeignKey('locations.id'), nullable=False, index=True)
    
    # Datos electorales básicos
    total_votantes = db.Column(db.Integer, nullable=False)
    votos_nulos = db.Column(db.Integer, nullable=False, default=0)
    votos_no_marcados = db.Column(db.Integer, nullable=False, default=0)
    total_votos = db.Column(db.Integer, nullable=False)
    
    # Datos JSON para flexibilidad
    votos_partidos = db.Column(db.JSON, nullable=False)  # {"partido_1": 100, "partido_2": 150}
    votos_candidatos = db.Column(db.JSON, nullable=False)  # {"candidato_1": 80, "candidato_2": 120}
    
    # Metadatos del formulario
    imagen_url = db.Column(db.String(255), nullable=False)
    estado = db.Column(db.Enum(FormStatus), default=FormStatus.DRAFT, nullable=False, index=True)
    fecha_reporte = db.Column(db.DateTime, default=db.func.current_timestamp(), nullable=False)
    
    # Campos de revisión
    revisado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    fecha_revision = db.Column(db.DateTime, nullable=True)
    comentarios_revision = db.Column(db.Text, nullable=True)
    
    # Relaciones
    testigo = db.relationship('User', foreign_keys=[usuario_id], backref='formularios_e14')
    revisor = db.relationship('User', foreign_keys=[revisado_por_id])
    ubicacion = db.relationship('Location', backref='formularios_e14')
    
    # Índices para consultas eficientes
    __table_args__ = (
        db.Index('idx_e14_estado_fecha', 'estado', 'fecha_reporte'),
        db.Index('idx_e14_ubicacion_estado', 'ubicacion_id', 'estado'),
    )
    
    @hybrid_property
    def suma_votos_partidos(self):
        """Calcular suma total de votos por partidos"""
        if self.votos_partidos:
            return sum(self.votos_partidos.values())
        return 0
    
    @hybrid_property
    def suma_votos_candidatos(self):
        """Calcular suma total de votos por candidatos"""
        if self.votos_candidatos:
            return sum(self.votos_candidatos.values())
        return 0
    
    @hybrid_property
    def suma_total_calculada(self):
        """Calcular suma total de todos los votos"""
        return self.suma_votos_partidos + self.votos_nulos + self.votos_no_marcados
    
    def validate_vote_totals(self):
        """Validar consistencia de totales de votos"""
        errors = []
        
        # Validar que total votos no exceda total votantes
        if self.total_votos > self.total_votantes:
            errors.append("El total de votos no puede exceder el total de votantes")
        
        # Validar que la suma coincida con el total declarado
        suma_calculada = self.suma_total_calculada
        if suma_calculada != self.total_votos:
            errors.append(f"La suma de votos ({suma_calculada}) no coincide con el total declarado ({self.total_votos})")
        
        # Validar que no haya votos negativos
        if any(v < 0 for v in self.votos_partidos.values()):
            errors.append("Los votos por partidos no pueden ser negativos")
        
        if any(v < 0 for v in self.votos_candidatos.values()):
            errors.append("Los votos por candidatos no pueden ser negativos")
        
        if self.votos_nulos < 0 or self.votos_no_marcados < 0:
            errors.append("Los votos nulos y no marcados no pueden ser negativos")
        
        return errors
    
    def can_be_submitted(self):
        """Verificar si el formulario puede ser enviado"""
        if self.estado != FormStatus.DRAFT:
            return False, "El formulario ya fue enviado"
        
        validation_errors = self.validate_vote_totals()
        if validation_errors:
            return False, "; ".join(validation_errors)
        
        if not self.imagen_url:
            return False, "Se requiere la imagen del formulario E-14"
        
        return True, "Formulario válido para envío"
    
    def submit_for_review(self):
        """Enviar formulario para revisión"""
        can_submit, message = self.can_be_submitted()
        if not can_submit:
            raise ValueError(message)
        
        self.estado = FormStatus.SUBMITTED
        self.save()
        return True
    
    def approve(self, revisor_id, comentarios=None):
        """Aprobar formulario"""
        if self.estado not in [FormStatus.SUBMITTED, FormStatus.UNDER_REVIEW]:
            raise ValueError("Solo se pueden aprobar formularios enviados o en revisión")
        
        self.estado = FormStatus.APPROVED
        self.revisado_por_id = revisor_id
        self.fecha_revision = db.func.current_timestamp()
        self.comentarios_revision = comentarios
        self.save()
        return True
    
    def reject(self, revisor_id, comentarios):
        """Rechazar formulario"""
        if self.estado not in [FormStatus.SUBMITTED, FormStatus.UNDER_REVIEW]:
            raise ValueError("Solo se pueden rechazar formularios enviados o en revisión")
        
        if not comentarios:
            raise ValueError("Se requieren comentarios para rechazar un formulario")
        
        self.estado = FormStatus.REJECTED
        self.revisado_por_id = revisor_id
        self.fecha_revision = db.func.current_timestamp()
        self.comentarios_revision = comentarios
        self.save()
        return True
    
    def modify_data(self, new_data, revisor_id, justificacion):
        """Modificar datos del formulario con justificación"""
        if not justificacion:
            raise ValueError("Se requiere justificación para modificar datos")
        
        # Crear registro de auditoría antes de modificar
        from app.models.audit import AuditLog
        from app.models.enums import ModificationType
        
        old_data = {
            'total_votantes': self.total_votantes,
            'votos_nulos': self.votos_nulos,
            'votos_no_marcados': self.votos_no_marcados,
            'total_votos': self.total_votos,
            'votos_partidos': self.votos_partidos.copy(),
            'votos_candidatos': self.votos_candidatos.copy()
        }
        
        # Actualizar datos
        for field, value in new_data.items():
            if hasattr(self, field):
                setattr(self, field, value)
        
        # Crear log de auditoría
        audit_log = AuditLog(
            formulario_id=self.id,
            formulario_tipo='E14',
            usuario_id=revisor_id,
            tipo_modificacion=ModificationType.UPDATE,
            valor_anterior=json.dumps(old_data),
            valor_nuevo=json.dumps(new_data),
            justificacion=justificacion
        )
        audit_log.save()
        
        self.estado = FormStatus.MODIFIED
        self.revisado_por_id = revisor_id
        self.fecha_revision = db.func.current_timestamp()
        self.save()
        return True
    
    @classmethod
    def get_by_location(cls, location_id, estado=None):
        """Obtener formularios por ubicación"""
        query = cls.query.filter_by(ubicacion_id=location_id)
        if estado:
            query = query.filter_by(estado=estado)
        return query.all()
    
    @classmethod
    def get_by_testigo(cls, usuario_id, estado=None):
        """Obtener formularios por testigo"""
        query = cls.query.filter_by(usuario_id=usuario_id)
        if estado:
            query = query.filter_by(estado=estado)
        return query.all()
    
    @classmethod
    def get_pending_review(cls, location_ids=None):
        """Obtener formularios pendientes de revisión"""
        query = cls.query.filter(cls.estado.in_([FormStatus.SUBMITTED, FormStatus.UNDER_REVIEW]))
        if location_ids:
            query = query.filter(cls.ubicacion_id.in_(location_ids))
        return query.all()
    
    @classmethod
    def get_approved_by_location_hierarchy(cls, departamento=None, municipio=None, puesto=None):
        """Obtener formularios aprobados por jerarquía geográfica"""
        from app.models.location import Location
        
        query = cls.query.join(Location).filter(cls.estado == FormStatus.APPROVED)
        
        if departamento:
            query = query.filter(Location.departamento_codigo == departamento)
        if municipio:
            query = query.filter(Location.municipio_codigo == municipio)
        if puesto:
            query = query.filter(Location.puesto_codigo == puesto)
        
        return query.all()
    
    def to_dict(self, include_relations=False):
        """Convertir a diccionario"""
        data = super().to_dict()
        
        # Agregar propiedades calculadas
        data['suma_votos_partidos'] = self.suma_votos_partidos
        data['suma_votos_candidatos'] = self.suma_votos_candidatos
        data['suma_total_calculada'] = self.suma_total_calculada
        
        if include_relations:
            if self.testigo:
                data['testigo_nombre'] = self.testigo.nombre
            if self.revisor:
                data['revisor_nombre'] = self.revisor.nombre
            if self.ubicacion:
                data['ubicacion_nombre'] = self.ubicacion.nombre_completo
                data['ubicacion_codigo'] = self.ubicacion.get_full_hierarchy_name()
        
        return data
    
    def __repr__(self):
        return f'<FormE14 {self.id} - {self.ubicacion.get_full_hierarchy_name() if self.ubicacion else "Sin ubicación"} ({self.estado.value})>'