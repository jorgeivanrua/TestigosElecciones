"""
Validadores para el sistema electoral
"""
import re
from typing import Dict, List, Any, Tuple

class ValidationResult:
    """Resultado de validación"""
    def __init__(self, is_valid: bool = True, errors: List[str] = None):
        self.is_valid = is_valid
        self.errors = errors or []
    
    def add_error(self, error: str):
        """Agregar error de validación"""
        self.errors.append(error)
        self.is_valid = False
    
    def to_dict(self):
        """Convertir a diccionario"""
        return {
            'is_valid': self.is_valid,
            'errors': self.errors
        }

class ElectoralValidators:
    """Validadores específicos para datos electorales"""
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validar formato de email"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def validate_password_strength(password: str) -> ValidationResult:
        """Validar fortaleza de contraseña"""
        result = ValidationResult()
        
        if len(password) < 8:
            result.add_error("La contraseña debe tener al menos 8 caracteres")
        
        if not re.search(r'[A-Z]', password):
            result.add_error("La contraseña debe contener al menos una letra mayúscula")
        
        if not re.search(r'[a-z]', password):
            result.add_error("La contraseña debe contener al menos una letra minúscula")
        
        if not re.search(r'\d', password):
            result.add_error("La contraseña debe contener al menos un número")
        
        return result
    
    @staticmethod
    def validate_vote_data(vote_data: Dict[str, Any]) -> ValidationResult:
        """Validar datos de votación"""
        result = ValidationResult()
        
        # Campos requeridos
        required_fields = ['total_votantes', 'total_votos', 'votos_nulos', 'votos_no_marcados']
        for field in required_fields:
            if field not in vote_data:
                result.add_error(f"Campo requerido: {field}")
                continue
            
            # Validar que sean números enteros no negativos
            try:
                value = int(vote_data[field])
                if value < 0:
                    result.add_error(f"{field} no puede ser negativo")
            except (ValueError, TypeError):
                result.add_error(f"{field} debe ser un número entero")
        
        if not result.is_valid:
            return result
        
        # Validaciones de consistencia
        total_votantes = int(vote_data['total_votantes'])
        total_votos = int(vote_data['total_votos'])
        votos_nulos = int(vote_data['votos_nulos'])
        votos_no_marcados = int(vote_data['votos_no_marcados'])
        
        # Total votos no puede exceder total votantes
        if total_votos > total_votantes:
            result.add_error("El total de votos no puede exceder el total de votantes")
        
        # Validar votos por partidos
        votos_partidos = vote_data.get('votos_partidos', {})
        if not isinstance(votos_partidos, dict):
            result.add_error("votos_partidos debe ser un diccionario")
        else:
            suma_partidos = 0
            for partido, votos in votos_partidos.items():
                try:
                    votos_int = int(votos)
                    if votos_int < 0:
                        result.add_error(f"Votos para {partido} no pueden ser negativos")
                    suma_partidos += votos_int
                except (ValueError, TypeError):
                    result.add_error(f"Votos para {partido} debe ser un número entero")
            
            # Verificar que la suma coincida
            suma_total = suma_partidos + votos_nulos + votos_no_marcados
            if suma_total != total_votos:
                result.add_error(f"La suma de votos ({suma_total}) no coincide con el total declarado ({total_votos})")
        
        return result
    
    @staticmethod
    def validate_location_codes(departamento: str, municipio: str = None, 
                              puesto: str = None, mesa: str = None) -> ValidationResult:
        """Validar códigos de ubicación"""
        result = ValidationResult()
        
        # Validar formato de códigos
        if not re.match(r'^\d{2}$', departamento):
            result.add_error("Código de departamento debe ser de 2 dígitos")
        
        if municipio and not re.match(r'^\d{3}$', municipio):
            result.add_error("Código de municipio debe ser de 3 dígitos")
        
        if puesto and not re.match(r'^\d{4}$', puesto):
            result.add_error("Código de puesto debe ser de 4 dígitos")
        
        if mesa and not re.match(r'^\d{3}$', mesa):
            result.add_error("Código de mesa debe ser de 3 dígitos")
        
        return result
    
    @staticmethod
    def validate_image_file(file_data: Any) -> ValidationResult:
        """Validar archivo de imagen"""
        result = ValidationResult()
        
        if not file_data:
            result.add_error("Archivo de imagen requerido")
            return result
        
        # Validar extensión
        allowed_extensions = {'.jpg', '.jpeg', '.png', '.pdf'}
        filename = getattr(file_data, 'filename', '')
        if filename:
            extension = filename.lower().split('.')[-1] if '.' in filename else ''
            if f'.{extension}' not in allowed_extensions:
                result.add_error(f"Tipo de archivo no permitido. Permitidos: {', '.join(allowed_extensions)}")
        
        # Validar tamaño (máximo 16MB)
        if hasattr(file_data, 'content_length') and file_data.content_length:
            max_size = 16 * 1024 * 1024  # 16MB
            if file_data.content_length > max_size:
                result.add_error(f"Archivo demasiado grande. Máximo: {max_size // (1024*1024)}MB")
        
        return result
    
    @staticmethod
    def validate_user_data(user_data: Dict[str, Any], is_update: bool = False) -> ValidationResult:
        """Validar datos de usuario"""
        result = ValidationResult()
        
        # Campos requeridos para creación
        if not is_update:
            required_fields = ['nombre', 'email', 'rol']
            for field in required_fields:
                if field not in user_data or not user_data[field]:
                    result.add_error(f"Campo requerido: {field}")
        
        # Validar email si está presente
        if 'email' in user_data:
            if not ElectoralValidators.validate_email(user_data['email']):
                result.add_error("Formato de email inválido")
        
        # Validar nombre
        if 'nombre' in user_data:
            nombre = user_data['nombre'].strip()
            if len(nombre) < 2:
                result.add_error("El nombre debe tener al menos 2 caracteres")
            if len(nombre) > 100:
                result.add_error("El nombre no puede exceder 100 caracteres")
        
        # Validar rol
        if 'rol' in user_data:
            from app.models.enums import UserRole
            try:
                UserRole(user_data['rol'])
            except ValueError:
                valid_roles = [role.value for role in UserRole]
                result.add_error(f"Rol inválido. Roles válidos: {', '.join(valid_roles)}")
        
        # Validar contraseña si está presente
        if 'password' in user_data and user_data['password']:
            password_result = ElectoralValidators.validate_password_strength(user_data['password'])
            if not password_result.is_valid:
                result.errors.extend(password_result.errors)
                result.is_valid = False
        
        return result
    
    @staticmethod
    def validate_discrepancy_threshold(e14_value: int, e24_value: int, threshold: float = 0.05) -> Tuple[bool, float]:
        """Validar si una discrepancia excede el umbral"""
        if e14_value == 0 and e24_value == 0:
            return False, 0.0
        
        max_value = max(e14_value, e24_value, 1)  # Evitar división por cero
        difference = abs(e14_value - e24_value)
        percentage = difference / max_value
        
        return percentage > threshold, percentage
    
    @staticmethod
    def validate_form_status_transition(current_status: str, new_status: str) -> ValidationResult:
        """Validar transición de estado de formulario"""
        from app.models.enums import FormStatus
        
        result = ValidationResult()
        
        try:
            current = FormStatus(current_status)
            new = FormStatus(new_status)
        except ValueError:
            result.add_error("Estado de formulario inválido")
            return result
        
        # Definir transiciones válidas
        valid_transitions = {
            FormStatus.DRAFT: [FormStatus.SUBMITTED],
            FormStatus.SUBMITTED: [FormStatus.UNDER_REVIEW, FormStatus.APPROVED, FormStatus.REJECTED],
            FormStatus.UNDER_REVIEW: [FormStatus.APPROVED, FormStatus.REJECTED, FormStatus.MODIFIED],
            FormStatus.REJECTED: [FormStatus.DRAFT, FormStatus.SUBMITTED],
            FormStatus.MODIFIED: [FormStatus.SUBMITTED, FormStatus.APPROVED],
            FormStatus.APPROVED: []  # Estado final, no se puede cambiar
        }
        
        if new not in valid_transitions.get(current, []):
            result.add_error(f"Transición inválida de {current.value} a {new.value}")
        
        return result

class DataSanitizer:
    """Sanitizador de datos de entrada"""
    
    @staticmethod
    def sanitize_string(value: str, max_length: int = None) -> str:
        """Sanitizar string de entrada"""
        if not isinstance(value, str):
            return str(value)
        
        # Remover caracteres de control y espacios extra
        sanitized = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', value)
        sanitized = ' '.join(sanitized.split())
        
        if max_length and len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized
    
    @staticmethod
    def sanitize_vote_data(vote_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitizar datos de votación"""
        sanitized = {}
        
        # Campos numéricos
        numeric_fields = ['total_votantes', 'total_votos', 'votos_nulos', 'votos_no_marcados']
        for field in numeric_fields:
            if field in vote_data:
                try:
                    sanitized[field] = max(0, int(vote_data[field]))
                except (ValueError, TypeError):
                    sanitized[field] = 0
        
        # Votos por partidos
        if 'votos_partidos' in vote_data and isinstance(vote_data['votos_partidos'], dict):
            sanitized['votos_partidos'] = {}
            for partido, votos in vote_data['votos_partidos'].items():
                partido_clean = DataSanitizer.sanitize_string(str(partido), 50)
                try:
                    votos_clean = max(0, int(votos))
                    sanitized['votos_partidos'][partido_clean] = votos_clean
                except (ValueError, TypeError):
                    pass
        
        # Votos por candidatos
        if 'votos_candidatos' in vote_data and isinstance(vote_data['votos_candidatos'], dict):
            sanitized['votos_candidatos'] = {}
            for candidato, votos in vote_data['votos_candidatos'].items():
                candidato_clean = DataSanitizer.sanitize_string(str(candidato), 100)
                try:
                    votos_clean = max(0, int(votos))
                    sanitized['votos_candidatos'][candidato_clean] = votos_clean
                except (ValueError, TypeError):
                    pass
        
        return sanitized
    
    @staticmethod
    def sanitize_user_data(user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitizar datos de usuario"""
        sanitized = {}
        
        if 'nombre' in user_data:
            sanitized['nombre'] = DataSanitizer.sanitize_string(user_data['nombre'], 100)
        
        if 'email' in user_data:
            sanitized['email'] = user_data['email'].lower().strip()
        
        if 'rol' in user_data:
            sanitized['rol'] = DataSanitizer.sanitize_string(user_data['rol'], 50)
        
        if 'ubicacion_id' in user_data:
            try:
                sanitized['ubicacion_id'] = int(user_data['ubicacion_id']) if user_data['ubicacion_id'] else None
            except (ValueError, TypeError):
                sanitized['ubicacion_id'] = None
        
        if 'activo' in user_data:
            sanitized['activo'] = bool(user_data['activo'])
        
        if 'password' in user_data:
            sanitized['password'] = user_data['password']  # No sanitizar contraseñas
        
        return sanitized