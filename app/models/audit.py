"""
Modelos de auditoría y trazabilidad del sistema electoral
"""
from datetime import datetime
from app import db
from app.models.base import BaseModel
from app.models.enums import ModificationType, AlertType, AlertSeverity, AlertStatus

class AuditLog(BaseModel):
    """Modelo para registro de auditoría de todas las modificaciones"""
    __tablename__ = 'audit_logs'
    
    # Identificación del formulario afectado
    formulario_id = db.Column(db.Integer, nullable=False, index=True)
    formulario_tipo = db.Column(db.String(10), nullable=False)  # 'E14' o 'E24'
    
    # Usuario que realizó la modificación
    usuario_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Detalles de la modificación
    campo_modificado = db.Column(db.String(100), nullable=True)
    valor_anterior = db.Column(db.Text, nullable=True)
    valor_nuevo = db.Column(db.Text, nullable=True)
    tipo_modificacion = db.Column(db.Enum(ModificationType), nullable=False, index=True)
    justificacion = db.Column(db.Text, nullable=True)
    
    # Metadatos adicionales
    ip_address = db.Column(db.String(45), nullable=True)  # IPv6 compatible
    user_agent = db.Column(db.String(500), nullable=True)
    
    # Relaciones
    usuario = db.relationship('User', backref='audit_logs')
    
    # Índices para consultas eficientes
    __table_args__ = (
        db.Index('idx_audit_formulario', 'formulario_tipo', 'formulario_id'),
        db.Index('idx_audit_usuario_fecha', 'usuario_id', 'created_at'),
        db.Index('idx_audit_tipo_fecha', 'tipo_modificacion', 'created_at'),
    )
    
    @classmethod
    def log_modification(cls, formulario_id, formulario_tipo, usuario_id, tipo_modificacion, 
                        campo_modificado=None, valor_anterior=None, valor_nuevo=None, 
                        justificacion=None, ip_address=None, user_agent=None):
        """Crear registro de auditoría"""
        audit_log = cls(
            formulario_id=formulario_id,
            formulario_tipo=formulario_tipo,
            usuario_id=usuario_id,
            campo_modificado=campo_modificado,
            valor_anterior=valor_anterior,
            valor_nuevo=valor_nuevo,
            tipo_modificacion=tipo_modificacion,
            justificacion=justificacion,
            ip_address=ip_address,
            user_agent=user_agent
        )
        audit_log.save()
        return audit_log
    
    @classmethod
    def get_by_formulario(cls, formulario_id, formulario_tipo):
        """Obtener logs de auditoría por formulario"""
        return cls.query.filter_by(
            formulario_id=formulario_id,
            formulario_tipo=formulario_tipo
        ).order_by(cls.created_at.desc()).all()
    
    @classmethod
    def get_by_usuario(cls, usuario_id, limit=100):
        """Obtener logs de auditoría por usuario"""
        return cls.query.filter_by(usuario_id=usuario_id)\
                       .order_by(cls.created_at.desc())\
                       .limit(limit).all()
    
    @classmethod
    def get_recent_activity(cls, hours=24, limit=100):
        """Obtener actividad reciente del sistema"""
        from datetime import timedelta
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        return cls.query.filter(cls.created_at >= cutoff_time)\
                       .order_by(cls.created_at.desc())\
                       .limit(limit).all()
    
    @classmethod
    def get_modifications_by_type(cls, tipo_modificacion, limit=100):
        """Obtener modificaciones por tipo"""
        return cls.query.filter_by(tipo_modificacion=tipo_modificacion)\
                       .order_by(cls.created_at.desc())\
                       .limit(limit).all()
    
    def to_dict(self, include_relations=False):
        """Convertir a diccionario"""
        data = super().to_dict()
        
        if include_relations and self.usuario:
            data['usuario_nombre'] = self.usuario.nombre
            data['usuario_email'] = self.usuario.email
            data['usuario_rol'] = self.usuario.rol.value
        
        return data
    
    def __repr__(self):
        return f'<AuditLog {self.formulario_tipo}-{self.formulario_id} {self.tipo_modificacion.value} by {self.usuario_id}>'

class Alert(BaseModel):
    """Modelo para alertas del sistema"""
    __tablename__ = 'alerts'
    
    # Tipo y severidad de la alerta
    tipo = db.Column(db.Enum(AlertType), nullable=False, index=True)
    severidad = db.Column(db.Enum(AlertSeverity), nullable=False, index=True)
    estado = db.Column(db.Enum(AlertStatus), default=AlertStatus.ACTIVE, nullable=False, index=True)
    
    # Contenido de la alerta
    titulo = db.Column(db.String(200), nullable=False)
    mensaje = db.Column(db.Text, nullable=False)
    
    # Contexto de la alerta
    formulario_id = db.Column(db.Integer, nullable=True, index=True)
    formulario_tipo = db.Column(db.String(10), nullable=True)
    ubicacion_id = db.Column(db.Integer, db.ForeignKey('locations.id'), nullable=True)
    
    # Usuarios involucrados
    creado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    asignado_a_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    resuelto_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    # Fechas importantes
    fecha_resolucion = db.Column(db.DateTime, nullable=True)
    fecha_escalamiento = db.Column(db.DateTime, nullable=True)
    
    # Datos adicionales (JSON para flexibilidad)
    datos_adicionales = db.Column(db.JSON, nullable=True)
    
    # Relaciones
    ubicacion = db.relationship('Location', backref='alertas')
    creado_por = db.relationship('User', foreign_keys=[creado_por_id])
    asignado_a = db.relationship('User', foreign_keys=[asignado_a_id])
    resuelto_por = db.relationship('User', foreign_keys=[resuelto_por_id])
    
    # Índices para consultas eficientes
    __table_args__ = (
        db.Index('idx_alert_estado_severidad', 'estado', 'severidad'),
        db.Index('idx_alert_tipo_fecha', 'tipo', 'created_at'),
        db.Index('idx_alert_asignado', 'asignado_a_id', 'estado'),
    )
    
    @classmethod
    def create_discrepancy_alert(cls, formulario_id, formulario_tipo, discrepancies, ubicacion_id=None):
        """Crear alerta por discrepancia"""
        # Determinar severidad basada en el porcentaje de discrepancia
        max_percentage = max(d.get('percentage', 0) for d in discrepancies) if discrepancies else 0
        
        if max_percentage > 10:
            severidad = AlertSeverity.CRITICAL
        elif max_percentage > 5:
            severidad = AlertSeverity.HIGH
        elif max_percentage > 2:
            severidad = AlertSeverity.MEDIUM
        else:
            severidad = AlertSeverity.LOW
        
        alert = cls(
            tipo=AlertType.DISCREPANCY,
            severidad=severidad,
            titulo=f"Discrepancia detectada en {formulario_tipo}-{formulario_id}",
            mensaje=f"Se detectaron {len(discrepancies)} discrepancias con un máximo de {max_percentage:.2f}%",
            formulario_id=formulario_id,
            formulario_tipo=formulario_tipo,
            ubicacion_id=ubicacion_id,
            datos_adicionales={'discrepancies': discrepancies}
        )
        alert.save()
        return alert
    
    @classmethod
    def create_timeout_alert(cls, formulario_id, formulario_tipo, hours_elapsed, ubicacion_id=None):
        """Crear alerta por timeout"""
        severidad = AlertSeverity.HIGH if hours_elapsed > 48 else AlertSeverity.MEDIUM
        
        alert = cls(
            tipo=AlertType.TIMEOUT,
            severidad=severidad,
            titulo=f"Timeout en procesamiento de {formulario_tipo}-{formulario_id}",
            mensaje=f"El formulario lleva {hours_elapsed} horas sin procesar",
            formulario_id=formulario_id,
            formulario_tipo=formulario_tipo,
            ubicacion_id=ubicacion_id,
            datos_adicionales={'hours_elapsed': hours_elapsed}
        )
        alert.save()
        return alert
    
    @classmethod
    def create_anomaly_alert(cls, descripcion, datos_anomalia, ubicacion_id=None, severidad=AlertSeverity.MEDIUM):
        """Crear alerta por anomalía"""
        alert = cls(
            tipo=AlertType.ANOMALY,
            severidad=severidad,
            titulo="Anomalía detectada en datos electorales",
            mensaje=descripcion,
            ubicacion_id=ubicacion_id,
            datos_adicionales=datos_anomalia
        )
        alert.save()
        return alert
    
    @classmethod
    def create_system_error_alert(cls, error_message, error_context=None):
        """Crear alerta por error del sistema"""
        alert = cls(
            tipo=AlertType.SYSTEM_ERROR,
            severidad=AlertSeverity.HIGH,
            titulo="Error del sistema",
            mensaje=error_message,
            datos_adicionales=error_context or {}
        )
        alert.save()
        return alert
    
    def acknowledge(self, usuario_id):
        """Marcar alerta como reconocida"""
        if self.estado == AlertStatus.ACTIVE:
            self.estado = AlertStatus.ACKNOWLEDGED
            self.asignado_a_id = usuario_id
            self.save()
        return self
    
    def resolve(self, usuario_id, comentarios=None):
        """Resolver alerta"""
        if self.estado in [AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED]:
            self.estado = AlertStatus.RESOLVED
            self.resuelto_por_id = usuario_id
            self.fecha_resolucion = datetime.utcnow()
            
            if comentarios:
                if not self.datos_adicionales:
                    self.datos_adicionales = {}
                self.datos_adicionales['comentarios_resolucion'] = comentarios
            
            self.save()
        return self
    
    def escalate(self):
        """Escalar alerta"""
        if self.estado in [AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED]:
            self.estado = AlertStatus.ESCALATED
            self.fecha_escalamiento = datetime.utcnow()
            
            # Aumentar severidad si no es crítica
            if self.severidad != AlertSeverity.CRITICAL:
                severities = [AlertSeverity.LOW, AlertSeverity.MEDIUM, AlertSeverity.HIGH, AlertSeverity.CRITICAL]
                current_index = severities.index(self.severidad)
                if current_index < len(severities) - 1:
                    self.severidad = severities[current_index + 1]
            
            self.save()
        return self
    
    @classmethod
    def get_active_alerts(cls, usuario_id=None, severidad_minima=None):
        """Obtener alertas activas"""
        query = cls.query.filter(cls.estado.in_([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED]))
        
        if usuario_id:
            query = query.filter_by(asignado_a_id=usuario_id)
        
        if severidad_minima:
            severities = [AlertSeverity.LOW, AlertSeverity.MEDIUM, AlertSeverity.HIGH, AlertSeverity.CRITICAL]
            min_index = severities.index(severidad_minima)
            allowed_severities = severities[min_index:]
            query = query.filter(cls.severidad.in_(allowed_severities))
        
        return query.order_by(cls.severidad.desc(), cls.created_at.desc()).all()
    
    @classmethod
    def get_alerts_by_location(cls, ubicacion_id, estado=None):
        """Obtener alertas por ubicación"""
        query = cls.query.filter_by(ubicacion_id=ubicacion_id)
        if estado:
            query = query.filter_by(estado=estado)
        return query.order_by(cls.created_at.desc()).all()
    
    @classmethod
    def get_alerts_requiring_escalation(cls, hours_threshold=24):
        """Obtener alertas que requieren escalamiento"""
        from datetime import timedelta
        cutoff_time = datetime.utcnow() - timedelta(hours=hours_threshold)
        
        return cls.query.filter(
            cls.estado.in_([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED]),
            cls.created_at <= cutoff_time,
            cls.severidad.in_([AlertSeverity.MEDIUM, AlertSeverity.HIGH])
        ).all()
    
    def to_dict(self, include_relations=False):
        """Convertir a diccionario"""
        data = super().to_dict()
        
        if include_relations:
            if self.ubicacion:
                data['ubicacion_nombre'] = self.ubicacion.nombre_completo
            if self.creado_por:
                data['creado_por_nombre'] = self.creado_por.nombre
            if self.asignado_a:
                data['asignado_a_nombre'] = self.asignado_a.nombre
            if self.resuelto_por:
                data['resuelto_por_nombre'] = self.resuelto_por.nombre
        
        return data
    
    def __repr__(self):
        return f'<Alert {self.tipo.value} {self.severidad.value} - {self.titulo[:50]}>'

class DiscrepancyReport(BaseModel):
    """Modelo para reportes de discrepancias entre E-14 y E-24"""
    __tablename__ = 'discrepancy_reports'
    
    # Formularios comparados
    formulario_e14_id = db.Column(db.Integer, db.ForeignKey('forms_e14.id'), nullable=True)
    formulario_e24_id = db.Column(db.Integer, db.ForeignKey('forms_e24.id'), nullable=False)
    
    # Ubicación del reporte
    ubicacion_id = db.Column(db.Integer, db.ForeignKey('locations.id'), nullable=False)
    
    # Datos de la comparación (JSON)
    datos_comparacion = db.Column(db.JSON, nullable=False)
    # Estructura:
    # {
    #   "e14_totals": {...},
    #   "e24_totals": {...},
    #   "discrepancies": [...],
    #   "summary": {...}
    # }
    
    # Análisis del reporte
    tiene_discrepancias_criticas = db.Column(db.Boolean, default=False, index=True)
    porcentaje_discrepancia_maxima = db.Column(db.Float, default=0.0)
    numero_discrepancias = db.Column(db.Integer, default=0)
    
    # Usuario que generó el reporte
    generado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Estado del reporte
    revisado = db.Column(db.Boolean, default=False, index=True)
    revisado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    fecha_revision = db.Column(db.DateTime, nullable=True)
    comentarios_revision = db.Column(db.Text, nullable=True)
    
    # Relaciones
    formulario_e14 = db.relationship('FormE14', backref='discrepancy_reports')
    formulario_e24 = db.relationship('FormE24', backref='discrepancy_reports')
    ubicacion = db.relationship('Location', backref='discrepancy_reports')
    generado_por = db.relationship('User', foreign_keys=[generado_por_id])
    revisado_por = db.relationship('User', foreign_keys=[revisado_por_id])
    
    # Índices
    __table_args__ = (
        db.Index('idx_discrepancy_criticas', 'tiene_discrepancias_criticas', 'created_at'),
        db.Index('idx_discrepancy_ubicacion', 'ubicacion_id', 'revisado'),
    )
    
    @classmethod
    def create_from_comparison(cls, formulario_e24, comparison_data, generado_por_id):
        """Crear reporte desde datos de comparación"""
        discrepancies = comparison_data.get('discrepancies', [])
        
        report = cls(
            formulario_e24_id=formulario_e24.id,
            ubicacion_id=formulario_e24.coordinador.ubicacion_id if formulario_e24.coordinador.ubicacion else None,
            datos_comparacion=comparison_data,
            tiene_discrepancias_criticas=comparison_data.get('has_critical_discrepancies', False),
            porcentaje_discrepancia_maxima=max((d.get('percentage', 0) for d in discrepancies), default=0),
            numero_discrepancias=len(discrepancies),
            generado_por_id=generado_por_id
        )
        report.save()
        
        # Crear alerta si hay discrepancias críticas
        if report.tiene_discrepancias_criticas:
            Alert.create_discrepancy_alert(
                formulario_e24.id,
                'E24',
                discrepancies,
                report.ubicacion_id
            )
        
        return report
    
    @classmethod
    def get_critical_reports(cls, limit=50):
        """Obtener reportes con discrepancias críticas"""
        return cls.query.filter_by(tiene_discrepancias_criticas=True)\
                       .order_by(cls.created_at.desc())\
                       .limit(limit).all()
    
    @classmethod
    def get_unreviewed_reports(cls, limit=50):
        """Obtener reportes no revisados"""
        return cls.query.filter_by(revisado=False)\
                       .order_by(cls.porcentaje_discrepancia_maxima.desc())\
                       .limit(limit).all()
    
    def mark_as_reviewed(self, revisor_id, comentarios=None):
        """Marcar reporte como revisado"""
        self.revisado = True
        self.revisado_por_id = revisor_id
        self.fecha_revision = datetime.utcnow()
        self.comentarios_revision = comentarios
        self.save()
        return self
    
    def __repr__(self):
        return f'<DiscrepancyReport E24-{self.formulario_e24_id} ({self.numero_discrepancias} discrepancias)>'