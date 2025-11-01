"""
Funciones auxiliares para el sistema electoral
"""
import os
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional
from werkzeug.utils import secure_filename
from PIL import Image
import json

class FileManager:
    """Gestor de archivos del sistema"""
    
    @staticmethod
    def save_uploaded_file(file, upload_folder: str, subfolder: str = None) -> Dict[str, Any]:
        """Guardar archivo subido"""
        try:
            if not file or not file.filename:
                return {
                    'success': False,
                    'message': 'No se proporcionó archivo',
                    'file_path': None
                }
            
            # Crear directorio si no existe
            full_folder = os.path.join(upload_folder, subfolder) if subfolder else upload_folder
            os.makedirs(full_folder, exist_ok=True)
            
            # Generar nombre único
            filename = secure_filename(file.filename)
            name, ext = os.path.splitext(filename)
            unique_filename = f"{name}_{uuid.uuid4().hex[:8]}{ext}"
            
            # Ruta completa del archivo
            file_path = os.path.join(full_folder, unique_filename)
            
            # Guardar archivo
            file.save(file_path)
            
            # Ruta relativa para almacenar en BD
            relative_path = os.path.join(subfolder, unique_filename) if subfolder else unique_filename
            
            return {
                'success': True,
                'message': 'Archivo guardado exitosamente',
                'file_path': relative_path,
                'full_path': file_path,
                'filename': unique_filename,
                'original_filename': filename
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'Error al guardar archivo: {str(e)}',
                'file_path': None
            }
    
    @staticmethod
    def optimize_image(file_path: str, max_width: int = 1920, max_height: int = 1080, quality: int = 85) -> bool:
        """Optimizar imagen para reducir tamaño"""
        try:
            with Image.open(file_path) as img:
                # Convertir a RGB si es necesario
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                
                # Redimensionar si es necesario
                if img.width > max_width or img.height > max_height:
                    img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
                
                # Guardar con compresión
                img.save(file_path, 'JPEG', quality=quality, optimize=True)
            
            return True
            
        except Exception as e:
            print(f"Error al optimizar imagen: {str(e)}")
            return False
    
    @staticmethod
    def delete_file(file_path: str, upload_folder: str) -> bool:
        """Eliminar archivo"""
        try:
            full_path = os.path.join(upload_folder, file_path)
            if os.path.exists(full_path):
                os.remove(full_path)
                return True
            return False
        except Exception:
            return False

class DataProcessor:
    """Procesador de datos electorales"""
    
    @staticmethod
    def consolidate_e14_data(formularios_e14: List) -> Dict[str, Any]:
        """Consolidar datos de múltiples formularios E-14"""
        if not formularios_e14:
            return {
                'total_votantes': 0,
                'total_votos': 0,
                'votos_nulos': 0,
                'votos_no_marcados': 0,
                'votos_partidos': {},
                'votos_candidatos': {},
                'numero_mesas': 0
            }
        
        consolidated = {
            'total_votantes': sum(f.total_votantes for f in formularios_e14),
            'total_votos': sum(f.total_votos for f in formularios_e14),
            'votos_nulos': sum(f.votos_nulos for f in formularios_e14),
            'votos_no_marcados': sum(f.votos_no_marcados for f in formularios_e14),
            'votos_partidos': {},
            'votos_candidatos': {},
            'numero_mesas': len(formularios_e14)
        }
        
        # Consolidar votos por partidos
        for formulario in formularios_e14:
            for partido, votos in formulario.votos_partidos.items():
                consolidated['votos_partidos'][partido] = consolidated['votos_partidos'].get(partido, 0) + votos
        
        # Consolidar votos por candidatos
        for formulario in formularios_e14:
            for candidato, votos in formulario.votos_candidatos.items():
                consolidated['votos_candidatos'][candidato] = consolidated['votos_candidatos'].get(candidato, 0) + votos
        
        return consolidated
    
    @staticmethod
    def calculate_statistics(data: Dict[str, Any]) -> Dict[str, Any]:
        """Calcular estadísticas de datos electorales"""
        total_votos = data.get('total_votos', 0)
        total_votantes = data.get('total_votantes', 0)
        
        stats = {
            'participacion': (total_votos / total_votantes * 100) if total_votantes > 0 else 0,
            'votos_validos': total_votos - data.get('votos_nulos', 0) - data.get('votos_no_marcados', 0),
            'porcentaje_nulos': (data.get('votos_nulos', 0) / total_votos * 100) if total_votos > 0 else 0,
            'porcentaje_no_marcados': (data.get('votos_no_marcados', 0) / total_votos * 100) if total_votos > 0 else 0
        }
        
        # Estadísticas por partidos
        votos_partidos = data.get('votos_partidos', {})
        if votos_partidos and total_votos > 0:
            stats['partidos'] = {}
            for partido, votos in votos_partidos.items():
                stats['partidos'][partido] = {
                    'votos': votos,
                    'porcentaje': (votos / total_votos * 100)
                }
        
        return stats
    
    @staticmethod
    def detect_anomalies(data: Dict[str, Any], historical_data: List[Dict] = None) -> List[Dict[str, Any]]:
        """Detectar anomalías en datos electorales"""
        anomalies = []
        
        total_votos = data.get('total_votos', 0)
        total_votantes = data.get('total_votantes', 0)
        
        # Anomalía: Participación muy alta (>95%)
        if total_votantes > 0:
            participacion = (total_votos / total_votantes) * 100
            if participacion > 95:
                anomalies.append({
                    'type': 'high_participation',
                    'description': f'Participación muy alta: {participacion:.1f}%',
                    'severity': 'medium',
                    'value': participacion
                })
        
        # Anomalía: Muchos votos nulos (>10%)
        votos_nulos = data.get('votos_nulos', 0)
        if total_votos > 0:
            porcentaje_nulos = (votos_nulos / total_votos) * 100
            if porcentaje_nulos > 10:
                anomalies.append({
                    'type': 'high_null_votes',
                    'description': f'Alto porcentaje de votos nulos: {porcentaje_nulos:.1f}%',
                    'severity': 'medium',
                    'value': porcentaje_nulos
                })
        
        # Anomalía: Un partido con más del 80% de votos
        votos_partidos = data.get('votos_partidos', {})
        if votos_partidos and total_votos > 0:
            for partido, votos in votos_partidos.items():
                porcentaje = (votos / total_votos) * 100
                if porcentaje > 80:
                    anomalies.append({
                        'type': 'dominant_party',
                        'description': f'Partido {partido} con {porcentaje:.1f}% de votos',
                        'severity': 'high',
                        'value': porcentaje,
                        'partido': partido
                    })
        
        return anomalies
    
    @staticmethod
    def compare_with_historical(current_data: Dict[str, Any], historical_data: List[Dict]) -> Dict[str, Any]:
        """Comparar datos actuales con históricos"""
        if not historical_data:
            return {'comparison': 'no_historical_data'}
        
        # Calcular promedios históricos
        avg_participacion = sum(d.get('participacion', 0) for d in historical_data) / len(historical_data)
        avg_nulos = sum(d.get('porcentaje_nulos', 0) for d in historical_data) / len(historical_data)
        
        current_stats = DataProcessor.calculate_statistics(current_data)
        current_participacion = current_stats.get('participacion', 0)
        current_nulos = current_stats.get('porcentaje_nulos', 0)
        
        comparison = {
            'participacion_diff': current_participacion - avg_participacion,
            'nulos_diff': current_nulos - avg_nulos,
            'is_anomalous': False
        }
        
        # Determinar si es anómalo (diferencia > 20% del promedio histórico)
        if abs(comparison['participacion_diff']) > (avg_participacion * 0.2):
            comparison['is_anomalous'] = True
        
        if abs(comparison['nulos_diff']) > (avg_nulos * 0.2):
            comparison['is_anomalous'] = True
        
        return comparison

class ReportGenerator:
    """Generador de reportes"""
    
    @staticmethod
    def generate_consolidation_report(location_name: str, consolidated_data: Dict[str, Any], 
                                    discrepancies: List[Dict] = None) -> Dict[str, Any]:
        """Generar reporte de consolidación"""
        stats = DataProcessor.calculate_statistics(consolidated_data)
        anomalies = DataProcessor.detect_anomalies(consolidated_data)
        
        report = {
            'location': location_name,
            'timestamp': datetime.utcnow().isoformat(),
            'summary': {
                'total_votantes': consolidated_data.get('total_votantes', 0),
                'total_votos': consolidated_data.get('total_votos', 0),
                'participacion': stats.get('participacion', 0),
                'numero_mesas': consolidated_data.get('numero_mesas', 0)
            },
            'detailed_results': consolidated_data,
            'statistics': stats,
            'anomalies': anomalies,
            'discrepancies': discrepancies or [],
            'quality_indicators': {
                'has_anomalies': len(anomalies) > 0,
                'has_discrepancies': len(discrepancies or []) > 0,
                'data_completeness': 100  # Porcentaje de mesas reportadas
            }
        }
        
        return report
    
    @staticmethod
    def generate_audit_report(user_id: int, period_days: int = 30) -> Dict[str, Any]:
        """Generar reporte de auditoría"""
        from app.models.audit import AuditLog
        from app.models.user import User
        from datetime import timedelta
        
        user = User.get_by_id(user_id)
        if not user:
            return {'error': 'Usuario no encontrado'}
        
        cutoff_date = datetime.utcnow() - timedelta(days=period_days)
        
        # Obtener logs de auditoría
        logs = AuditLog.query.filter(
            AuditLog.usuario_id == user_id,
            AuditLog.created_at >= cutoff_date
        ).order_by(AuditLog.created_at.desc()).all()
        
        # Agrupar por tipo de acción
        actions_by_type = {}
        for log in logs:
            action_type = log.tipo_modificacion.value
            if action_type not in actions_by_type:
                actions_by_type[action_type] = []
            actions_by_type[action_type].append(log.to_dict())
        
        report = {
            'user': user.to_dict(),
            'period': {
                'days': period_days,
                'start_date': cutoff_date.isoformat(),
                'end_date': datetime.utcnow().isoformat()
            },
            'summary': {
                'total_actions': len(logs),
                'actions_by_type': {k: len(v) for k, v in actions_by_type.items()},
                'most_active_day': None  # TODO: Calcular día más activo
            },
            'detailed_actions': actions_by_type,
            'recent_activity': [log.to_dict() for log in logs[:20]]
        }
        
        return report

class CacheManager:
    """Gestor de caché simple (en memoria)"""
    
    _cache = {}
    
    @classmethod
    def get(cls, key: str) -> Any:
        """Obtener valor del caché"""
        item = cls._cache.get(key)
        if item:
            # Verificar expiración
            if datetime.utcnow() < item['expires']:
                return item['value']
            else:
                # Eliminar item expirado
                del cls._cache[key]
        return None
    
    @classmethod
    def set(cls, key: str, value: Any, ttl_seconds: int = 300) -> None:
        """Establecer valor en caché"""
        expires = datetime.utcnow() + timedelta(seconds=ttl_seconds)
        cls._cache[key] = {
            'value': value,
            'expires': expires
        }
    
    @classmethod
    def delete(cls, key: str) -> None:
        """Eliminar valor del caché"""
        cls._cache.pop(key, None)
    
    @classmethod
    def clear(cls) -> None:
        """Limpiar todo el caché"""
        cls._cache.clear()

class ResponseFormatter:
    """Formateador de respuestas API"""
    
    @staticmethod
    def success(data: Any = None, message: str = "Operación exitosa") -> Dict[str, Any]:
        """Formatear respuesta exitosa"""
        response = {
            'success': True,
            'message': message,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if data is not None:
            response['data'] = data
        
        return response
    
    @staticmethod
    def error(message: str, errors: List[str] = None, status_code: int = 400) -> Dict[str, Any]:
        """Formatear respuesta de error"""
        response = {
            'success': False,
            'message': message,
            'timestamp': datetime.utcnow().isoformat(),
            'status_code': status_code
        }
        
        if errors:
            response['errors'] = errors
        
        return response
    
    @staticmethod
    def paginated(data: List[Any], page: int, per_page: int, total: int) -> Dict[str, Any]:
        """Formatear respuesta paginada"""
        total_pages = (total + per_page - 1) // per_page
        
        return {
            'success': True,
            'data': data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'total_pages': total_pages,
                'has_next': page < total_pages,
                'has_prev': page > 1
            },
            'timestamp': datetime.utcnow().isoformat()
        }