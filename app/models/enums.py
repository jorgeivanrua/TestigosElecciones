"""
Enumeraciones del sistema electoral
"""
import enum

class UserRole(enum.Enum):
    """Roles de usuario en el sistema"""
    TESTIGO_ELECTORAL = "testigo_electoral"
    COORDINADOR_PUESTO = "coordinador_puesto"
    COORDINADOR_MUNICIPAL = "coordinador_municipal"
    COORDINADOR_DEPARTAMENTAL = "coordinador_departamental"
    AUDITOR = "auditor"
    SISTEMAS = "sistemas"

class LocationType(enum.Enum):
    """Tipos de ubicación geográfica"""
    DEPARTAMENTO = "departamento"
    MUNICIPIO = "municipio"
    PUESTO = "puesto"
    MESA = "mesa"

class FormStatus(enum.Enum):
    """Estados de los formularios"""
    DRAFT = "borrador"
    SUBMITTED = "enviado"
    UNDER_REVIEW = "en_revision"
    APPROVED = "aprobado"
    REJECTED = "rechazado"
    MODIFIED = "modificado"

class ModificationType(enum.Enum):
    """Tipos de modificación en auditoría"""
    CREATE = "crear"
    UPDATE = "actualizar"
    DELETE = "eliminar"
    APPROVE = "aprobar"
    REJECT = "rechazar"
    SUBMIT = "enviar"

class AlertType(enum.Enum):
    """Tipos de alertas del sistema"""
    DISCREPANCY = "discrepancia"
    TIMEOUT = "timeout"
    ANOMALY = "anomalia"
    SYSTEM_ERROR = "error_sistema"

class AlertSeverity(enum.Enum):
    """Severidad de las alertas"""
    LOW = "baja"
    MEDIUM = "media"
    HIGH = "alta"
    CRITICAL = "critica"

class AlertStatus(enum.Enum):
    """Estado de las alertas"""
    ACTIVE = "activa"
    ACKNOWLEDGED = "reconocida"
    RESOLVED = "resuelta"
    ESCALATED = "escalada"