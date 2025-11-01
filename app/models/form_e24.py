"""
Modelo de formularios E-24 (Datos Oficiales)
"""
import json
from sqlalchemy.ext.hybrid import hybrid_property
from app import db
from app.models.base import BaseModel
from app.models.enums import FormStatus

class FormE24(BaseModel):
    """Modelo para formularios E-24 con datos oficiales consolidados"""
    __tablename__ = 'forms_e24'
    
    # Identificación geográfica
    departamento_codigo = db.Column(db.String(10), nullable=False, index=True)
    municipio_codigo = db.Column(db.String(10), nullable=False, index=True)
    puesto_codigo = db.Column(db.String(10), nullable=False, index=True)
    
    # Usuario responsable
    coordinador_puesto_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Imagen del formulario oficial
    imagen_url = db.Column(db.String(255), nullable=False)
    
    # Datos oficiales digitados (JSON para flexibilidad)
    datos_digitados = db.Column(db.JSON, nullable=False)
    # Estructura esperada:
    # {
    #   "total_votantes": 1000,
    #   "total_votos": 950,
    #   "votos_nulos": 10,
    #   "votos_no_marcados": 5,
    #   "votos_partidos": {"partido_1": 400, "partido_2": 535},
    #   "votos_candidatos": {"candidato_1": 380, "candidato_2": 555}
    # }
    
    # Estado y metadatos
    estado = db.Column(db.Enum(FormStatus), default=FormStatus.DRAFT, nullable=False, index=True)
    fecha_carga = db.Column(db.DateTime, default=db.func.current_timestamp(), nullable=False)
    
    # Campos de validación
    validado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    fecha_validacion = db.Column(db.DateTime, nullable=True)
    comentarios_validacion = db.Column(db.Text, nullable=True)
    
    # Relaciones
    coordinador = db.relationship('User', foreign_keys=[coordinador_puesto_id], backref='formularios_e24')
    validador = db.relationship('User', foreign_keys=[validado_por_id])
    
    # Índices para consultas eficientes
    __table_args__ = (
        db.Index('idx_e24_location', 'departamento_codigo', 'municipio_codigo', 'puesto_codigo'),
        db.Index('idx_e24_estado_fecha', 'estado', 'fecha_carga'),
    )
    
    @hybrid_property
    def total_votantes(self):
        """Obtener total de votantes de los datos digitados"""
        return self.datos_digitados.get('total_votantes', 0) if self.datos_digitados else 0
    
    @hybrid_property
    def total_votos(self):
        """Obtener total de votos de los datos digitados"""
        return self.datos_digitados.get('total_votos', 0) if self.datos_digitados else 0
    
    @hybrid_property
    def votos_nulos(self):
        """Obtener votos nulos de los datos digitados"""
        return self.datos_digitados.get('votos_nulos', 0) if self.datos_digitados else 0
    
    @hybrid_property
    def votos_no_marcados(self):
        """Obtener votos no marcados de los datos digitados"""
        return self.datos_digitados.get('votos_no_marcados', 0) if self.datos_digitados else 0
    
    @hybrid_property
    def votos_partidos(self):
        """Obtener votos por partidos de los datos digitados"""
        return self.datos_digitados.get('votos_partidos', {}) if self.datos_digitados else {}
    
    @hybrid_property
    def votos_candidatos(self):
        """Obtener votos por candidatos de los datos digitados"""
        return self.datos_digitados.get('votos_candidatos', {}) if self.datos_digitados else {}
    
    @hybrid_property
    def suma_votos_partidos(self):
        """Calcular suma total de votos por partidos"""
        return sum(self.votos_partidos.values()) if self.votos_partidos else 0
    
    @hybrid_property
    def suma_total_calculada(self):
        """Calcular suma total de todos los votos"""
        return self.suma_votos_partidos + self.votos_nulos + self.votos_no_marcados
    
    def validate_data(self):
        """Validar consistencia de los datos E-24"""
        errors = []
        
        if not self.datos_digitados:
            errors.append("No hay datos digitados")
            return errors
        
        # Validar campos requeridos
        required_fields = ['total_votantes', 'total_votos', 'votos_nulos', 'votos_no_marcados', 'votos_partidos']
        for field in required_fields:
            if field not in self.datos_digitados:
                errors.append(f"Campo requerido faltante: {field}")
        
        if errors:
            return errors
        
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
        
        if self.votos_nulos < 0 or self.votos_no_marcados < 0:
            errors.append("Los votos nulos y no marcados no pueden ser negativos")
        
        return errors
    
    def compare_with_e14_totals(self):
        """Comparar datos E-24 con totales consolidados E-14"""
        from app.models.form_e14 import FormE14
        from app.models.location import Location
        
        # Obtener todas las mesas del puesto
        mesas = Location.query.filter_by(
            departamento_codigo=self.departamento_codigo,
            municipio_codigo=self.municipio_codigo,
            puesto_codigo=self.puesto_codigo,
            tipo='mesa',
            activo=True
        ).all()
        
        if not mesas:
            return {"error": "No se encontraron mesas para este puesto"}
        
        # Obtener formularios E-14 aprobados de todas las mesas
        mesa_ids = [mesa.id for mesa in mesas]
        formularios_e14 = FormE14.query.filter(
            FormE14.ubicacion_id.in_(mesa_ids),
            FormE14.estado == FormStatus.APPROVED
        ).all()
        
        if not formularios_e14:
            return {"error": "No hay formularios E-14 aprobados para comparar"}
        
        # Consolidar totales E-14
        e14_totals = {
            'total_votantes': sum(f.total_votantes for f in formularios_e14),
            'total_votos': sum(f.total_votos for f in formularios_e14),
            'votos_nulos': sum(f.votos_nulos for f in formularios_e14),
            'votos_no_marcados': sum(f.votos_no_marcados for f in formularios_e14),
            'votos_partidos': {},
            'votos_candidatos': {}
        }
        
        # Consolidar votos por partidos
        for formulario in formularios_e14:
            for partido, votos in formulario.votos_partidos.items():
                e14_totals['votos_partidos'][partido] = e14_totals['votos_partidos'].get(partido, 0) + votos
        
        # Consolidar votos por candidatos
        for formulario in formularios_e14:
            for candidato, votos in formulario.votos_candidatos.items():
                e14_totals['votos_candidatos'][candidato] = e14_totals['votos_candidatos'].get(candidato, 0) + votos
        
        # Comparar con datos E-24
        discrepancies = []
        
        # Comparar totales básicos
        basic_fields = ['total_votantes', 'total_votos', 'votos_nulos', 'votos_no_marcados']
        for field in basic_fields:
            e14_value = e14_totals[field]
            e24_value = getattr(self, field)
            if e14_value != e24_value:
                difference = abs(e14_value - e24_value)
                percentage = (difference / max(e14_value, 1)) * 100
                discrepancies.append({
                    'field': field,
                    'e14_value': e14_value,
                    'e24_value': e24_value,
                    'difference': difference,
                    'percentage': round(percentage, 2)
                })
        
        # Comparar votos por partidos
        all_partidos = set(e14_totals['votos_partidos'].keys()) | set(self.votos_partidos.keys())
        for partido in all_partidos:
            e14_value = e14_totals['votos_partidos'].get(partido, 0)
            e24_value = self.votos_partidos.get(partido, 0)
            if e14_value != e24_value:
                difference = abs(e14_value - e24_value)
                percentage = (difference / max(e14_value, 1)) * 100
                discrepancies.append({
                    'field': f'partido_{partido}',
                    'e14_value': e14_value,
                    'e24_value': e24_value,
                    'difference': difference,
                    'percentage': round(percentage, 2)
                })
        
        return {
            'e14_totals': e14_totals,
            'e24_totals': {
                'total_votantes': self.total_votantes,
                'total_votos': self.total_votos,
                'votos_nulos': self.votos_nulos,
                'votos_no_marcados': self.votos_no_marcados,
                'votos_partidos': self.votos_partidos,
                'votos_candidatos': self.votos_candidatos
            },
            'discrepancies': discrepancies,
            'has_critical_discrepancies': any(d['percentage'] > 5 for d in discrepancies)
        }
    
    def submit_for_validation(self):
        """Enviar formulario para validación"""
        validation_errors = self.validate_data()
        if validation_errors:
            raise ValueError("; ".join(validation_errors))
        
        if not self.imagen_url:
            raise ValueError("Se requiere la imagen del formulario E-24")
        
        self.estado = FormStatus.SUBMITTED
        self.save()
        return True
    
    def approve(self, validador_id, comentarios=None):
        """Aprobar formulario E-24"""
        if self.estado not in [FormStatus.SUBMITTED, FormStatus.UNDER_REVIEW]:
            raise ValueError("Solo se pueden aprobar formularios enviados o en revisión")
        
        self.estado = FormStatus.APPROVED
        self.validado_por_id = validador_id
        self.fecha_validacion = db.func.current_timestamp()
        self.comentarios_validacion = comentarios
        self.save()
        return True
    
    @classmethod
    def get_by_puesto(cls, departamento_codigo, municipio_codigo, puesto_codigo):
        """Obtener formulario E-24 por puesto"""
        return cls.query.filter_by(
            departamento_codigo=departamento_codigo,
            municipio_codigo=municipio_codigo,
            puesto_codigo=puesto_codigo
        ).first()
    
    @classmethod
    def get_by_municipio(cls, departamento_codigo, municipio_codigo):
        """Obtener todos los formularios E-24 de un municipio"""
        return cls.query.filter_by(
            departamento_codigo=departamento_codigo,
            municipio_codigo=municipio_codigo
        ).all()
    
    @classmethod
    def get_by_departamento(cls, departamento_codigo):
        """Obtener todos los formularios E-24 de un departamento"""
        return cls.query.filter_by(departamento_codigo=departamento_codigo).all()
    
    def to_dict(self, include_relations=False):
        """Convertir a diccionario"""
        data = super().to_dict()
        
        # Agregar datos calculados
        data['total_votantes'] = self.total_votantes
        data['total_votos'] = self.total_votos
        data['votos_nulos'] = self.votos_nulos
        data['votos_no_marcados'] = self.votos_no_marcados
        data['votos_partidos'] = self.votos_partidos
        data['votos_candidatos'] = self.votos_candidatos
        data['suma_votos_partidos'] = self.suma_votos_partidos
        data['suma_total_calculada'] = self.suma_total_calculada
        
        if include_relations:
            if self.coordinador:
                data['coordinador_nombre'] = self.coordinador.nombre
            if self.validador:
                data['validador_nombre'] = self.validador.nombre
        
        return data
    
    def __repr__(self):
        return f'<FormE24 {self.departamento_codigo}-{self.municipio_codigo}-{self.puesto_codigo} ({self.estado.value})>'