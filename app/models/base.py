"""
Modelo base para el sistema electoral
"""
from datetime import datetime
from app import db

class BaseModel(db.Model):
    """Modelo base con campos comunes"""
    __abstract__ = True
    
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def save(self):
        """Guardar el modelo en la base de datos"""
        db.session.add(self)
        db.session.commit()
        return self
    
    def delete(self):
        """Eliminar el modelo de la base de datos"""
        db.session.delete(self)
        db.session.commit()
    
    def to_dict(self):
        """Convertir el modelo a diccionario"""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                value = value.isoformat()
            elif hasattr(value, 'value'):  # Para enums
                value = value.value
            result[column.name] = value
        return result
    
    @classmethod
    def get_by_id(cls, id):
        """Obtener modelo por ID"""
        return cls.query.get(id)
    
    @classmethod
    def get_all(cls):
        """Obtener todos los registros"""
        return cls.query.all()
    
    def __repr__(self):
        return f'<{self.__class__.__name__} {self.id}>'