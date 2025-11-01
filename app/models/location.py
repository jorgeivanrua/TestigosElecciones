"""
Modelo de ubicaciones geográficas
"""
from app import db
from app.models.base import BaseModel
from app.models.enums import LocationType

class Location(BaseModel):
    """Modelo para ubicaciones geográficas jerárquicas"""
    __tablename__ = 'locations'
    
    # Códigos geográficos
    departamento_codigo = db.Column(db.String(10), nullable=False, index=True)
    municipio_codigo = db.Column(db.String(10), nullable=True, index=True)
    puesto_codigo = db.Column(db.String(10), nullable=True, index=True)
    mesa_codigo = db.Column(db.String(10), nullable=True, index=True)
    
    # Información descriptiva
    nombre_completo = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.Enum(LocationType), nullable=False)
    
    # Información adicional
    total_votantes_registrados = db.Column(db.Integer, default=0)
    activo = db.Column(db.Boolean, default=True)
    
    # Coordenadas geográficas (de DIVIPOLA)
    latitud = db.Column(db.Float, nullable=True)
    longitud = db.Column(db.Float, nullable=True)
    
    # Índices compuestos para consultas eficientes
    __table_args__ = (
        db.Index('idx_location_hierarchy', 'departamento_codigo', 'municipio_codigo', 'puesto_codigo', 'mesa_codigo'),
        db.Index('idx_location_type_active', 'tipo', 'activo'),
    )
    
    @classmethod
    def get_departamentos(cls):
        """Obtener todos los departamentos"""
        return cls.query.filter_by(tipo=LocationType.DEPARTAMENTO, activo=True).all()
    
    @classmethod
    def get_municipios_by_departamento(cls, departamento_codigo):
        """Obtener municipios de un departamento"""
        return cls.query.filter_by(
            departamento_codigo=departamento_codigo,
            tipo=LocationType.MUNICIPIO,
            activo=True
        ).all()
    
    @classmethod
    def get_puestos_by_municipio(cls, departamento_codigo, municipio_codigo):
        """Obtener puestos de un municipio"""
        return cls.query.filter_by(
            departamento_codigo=departamento_codigo,
            municipio_codigo=municipio_codigo,
            tipo=LocationType.PUESTO,
            activo=True
        ).all()
    
    @classmethod
    def get_mesas_by_puesto(cls, departamento_codigo, municipio_codigo, puesto_codigo):
        """Obtener mesas de un puesto"""
        return cls.query.filter_by(
            departamento_codigo=departamento_codigo,
            municipio_codigo=municipio_codigo,
            puesto_codigo=puesto_codigo,
            tipo=LocationType.MESA,
            activo=True
        ).all()
    
    def get_parent_location(self):
        """Obtener la ubicación padre en la jerarquía"""
        if self.tipo == LocationType.MESA:
            return Location.query.filter_by(
                departamento_codigo=self.departamento_codigo,
                municipio_codigo=self.municipio_codigo,
                puesto_codigo=self.puesto_codigo,
                tipo=LocationType.PUESTO
            ).first()
        elif self.tipo == LocationType.PUESTO:
            return Location.query.filter_by(
                departamento_codigo=self.departamento_codigo,
                municipio_codigo=self.municipio_codigo,
                tipo=LocationType.MUNICIPIO
            ).first()
        elif self.tipo == LocationType.MUNICIPIO:
            return Location.query.filter_by(
                departamento_codigo=self.departamento_codigo,
                tipo=LocationType.DEPARTAMENTO
            ).first()
        return None
    
    def get_child_locations(self):
        """Obtener ubicaciones hijas en la jerarquía"""
        if self.tipo == LocationType.DEPARTAMENTO:
            return Location.query.filter_by(
                departamento_codigo=self.departamento_codigo,
                tipo=LocationType.MUNICIPIO,
                activo=True
            ).all()
        elif self.tipo == LocationType.MUNICIPIO:
            return Location.query.filter_by(
                departamento_codigo=self.departamento_codigo,
                municipio_codigo=self.municipio_codigo,
                tipo=LocationType.PUESTO,
                activo=True
            ).all()
        elif self.tipo == LocationType.PUESTO:
            return Location.query.filter_by(
                departamento_codigo=self.departamento_codigo,
                municipio_codigo=self.municipio_codigo,
                puesto_codigo=self.puesto_codigo,
                tipo=LocationType.MESA,
                activo=True
            ).all()
        return []
    
    def get_full_hierarchy_name(self):
        """Obtener nombre completo con jerarquía"""
        if self.tipo == LocationType.MESA:
            return f"{self.departamento_codigo}-{self.municipio_codigo}-{self.puesto_codigo}-{self.mesa_codigo}"
        elif self.tipo == LocationType.PUESTO:
            return f"{self.departamento_codigo}-{self.municipio_codigo}-{self.puesto_codigo}"
        elif self.tipo == LocationType.MUNICIPIO:
            return f"{self.departamento_codigo}-{self.municipio_codigo}"
        else:
            return self.departamento_codigo
    
    def __repr__(self):
        return f'<Location {self.get_full_hierarchy_name()}: {self.nombre_completo}>'