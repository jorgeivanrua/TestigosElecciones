"""
Servicio de autenticación y gestión de usuarios
"""
from datetime import datetime, timedelta
from flask import current_app, request
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity, get_jwt
from werkzeug.security import generate_password_hash
import secrets
import string
from app import db
from app.models.user import User
from app.models.enums import UserRole

class AuthService:
    """Servicio para autenticación y gestión de sesiones"""
    
    # Lista negra de tokens (en producción usar Redis)
    _blacklisted_tokens = set()
    
    @classmethod
    def authenticate_user(cls, email, password):
        """Autenticar usuario con email y contraseña"""
        try:
            user = User.authenticate(email, password)
            if not user:
                return {
                    'success': False,
                    'message': 'Credenciales inválidas o usuario bloqueado',
                    'user': None,
                    'tokens': None
                }
            
            # Generar tokens
            tokens = cls.generate_tokens(user)
            
            # Registrar último acceso
            user.ultimo_acceso = datetime.utcnow()
            db.session.commit()
            
            return {
                'success': True,
                'message': 'Autenticación exitosa',
                'user': user.to_dict(),
                'tokens': tokens
            }
            
        except Exception as e:
            current_app.logger.error(f"Error en autenticación: {str(e)}")
            return {
                'success': False,
                'message': 'Error interno del servidor',
                'user': None,
                'tokens': None
            }
    
    @classmethod
    def generate_tokens(cls, user):
        """Generar tokens JWT para el usuario"""
        # Datos adicionales para el token
        additional_claims = {
            'rol': user.rol.value,
            'nombre': user.nombre,
            'ubicacion_id': user.ubicacion_id
        }
        
        access_token = create_access_token(
            identity=user.id,
            additional_claims=additional_claims
        )
        
        refresh_token = create_refresh_token(
            identity=user.id,
            additional_claims={'rol': user.rol.value}
        )
        
        return {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'Bearer'
        }
    
    @classmethod
    def refresh_access_token(cls, current_user_id):
        """Refrescar token de acceso"""
        try:
            user = User.get_by_id(current_user_id)
            if not user or not user.activo:
                return {
                    'success': False,
                    'message': 'Usuario no encontrado o inactivo',
                    'tokens': None
                }
            
            # Generar nuevo token de acceso
            additional_claims = {
                'rol': user.rol.value,
                'nombre': user.nombre,
                'ubicacion_id': user.ubicacion_id
            }
            
            new_access_token = create_access_token(
                identity=user.id,
                additional_claims=additional_claims
            )
            
            return {
                'success': True,
                'message': 'Token refrescado exitosamente',
                'tokens': {
                    'access_token': new_access_token,
                    'token_type': 'Bearer'
                }
            }
            
        except Exception as e:
            current_app.logger.error(f"Error al refrescar token: {str(e)}")
            return {
                'success': False,
                'message': 'Error interno del servidor',
                'tokens': None
            }
    
    @classmethod
    def logout_user(cls, jti):
        """Cerrar sesión del usuario (agregar token a lista negra)"""
        cls._blacklisted_tokens.add(jti)
        return {
            'success': True,
            'message': 'Sesión cerrada exitosamente'
        }
    
    @classmethod
    def is_token_blacklisted(cls, jti):
        """Verificar si un token está en la lista negra"""
        return jti in cls._blacklisted_tokens
    
    @classmethod
    def get_current_user(cls, user_id):
        """Obtener usuario actual por ID"""
        return User.get_by_id(user_id)
    
    @classmethod
    def validate_user_permissions(cls, user, resource, action):
        """Validar permisos del usuario"""
        if not user or not user.activo:
            return False
        
        return user.has_permission(resource, action)
    
    @classmethod
    def create_user(cls, user_data, created_by_id):
        """Crear nuevo usuario"""
        try:
            # Validar que el email no exista
            existing_user = User.get_by_email(user_data['email'])
            if existing_user:
                return {
                    'success': False,
                    'message': 'El email ya está registrado',
                    'user': None
                }
            
            # Validar rol
            try:
                rol = UserRole(user_data['rol'])
            except ValueError:
                return {
                    'success': False,
                    'message': 'Rol inválido',
                    'user': None
                }
            
            # Generar contraseña temporal si no se proporciona
            password = user_data.get('password')
            if not password:
                password = cls.generate_temporary_password()
            
            # Crear usuario
            user = User(
                nombre=user_data['nombre'],
                email=user_data['email'],
                rol=rol,
                ubicacion_id=user_data.get('ubicacion_id'),
                activo=user_data.get('activo', True)
            )
            user.set_password(password)
            user.save()
            
            # Log de auditoría
            from app.models.audit import AuditLog
            from app.models.enums import ModificationType
            
            AuditLog.log_modification(
                formulario_id=user.id,
                formulario_tipo='USER',
                usuario_id=created_by_id,
                tipo_modificacion=ModificationType.CREATE,
                justificacion=f"Usuario creado: {user.email}"
            )
            
            return {
                'success': True,
                'message': 'Usuario creado exitosamente',
                'user': user.to_dict(),
                'temporary_password': password if not user_data.get('password') else None
            }
            
        except Exception as e:
            current_app.logger.error(f"Error al crear usuario: {str(e)}")
            db.session.rollback()
            return {
                'success': False,
                'message': 'Error interno del servidor',
                'user': None
            }
    
    @classmethod
    def update_user(cls, user_id, user_data, updated_by_id):
        """Actualizar usuario existente"""
        try:
            user = User.get_by_id(user_id)
            if not user:
                return {
                    'success': False,
                    'message': 'Usuario no encontrado',
                    'user': None
                }
            
            # Guardar datos anteriores para auditoría
            old_data = {
                'nombre': user.nombre,
                'email': user.email,
                'rol': user.rol.value,
                'ubicacion_id': user.ubicacion_id,
                'activo': user.activo
            }
            
            # Actualizar campos permitidos
            if 'nombre' in user_data:
                user.nombre = user_data['nombre']
            
            if 'email' in user_data and user_data['email'] != user.email:
                # Verificar que el nuevo email no exista
                existing_user = User.get_by_email(user_data['email'])
                if existing_user and existing_user.id != user.id:
                    return {
                        'success': False,
                        'message': 'El email ya está registrado',
                        'user': None
                    }
                user.email = user_data['email']
            
            if 'rol' in user_data:
                try:
                    user.rol = UserRole(user_data['rol'])
                except ValueError:
                    return {
                        'success': False,
                        'message': 'Rol inválido',
                        'user': None
                    }
            
            if 'ubicacion_id' in user_data:
                user.ubicacion_id = user_data['ubicacion_id']
            
            if 'activo' in user_data:
                user.activo = user_data['activo']
            
            if 'password' in user_data and user_data['password']:
                user.set_password(user_data['password'])
            
            user.save()
            
            # Log de auditoría
            from app.models.audit import AuditLog
            from app.models.enums import ModificationType
            
            new_data = {
                'nombre': user.nombre,
                'email': user.email,
                'rol': user.rol.value,
                'ubicacion_id': user.ubicacion_id,
                'activo': user.activo
            }
            
            AuditLog.log_modification(
                formulario_id=user.id,
                formulario_tipo='USER',
                usuario_id=updated_by_id,
                tipo_modificacion=ModificationType.UPDATE,
                valor_anterior=str(old_data),
                valor_nuevo=str(new_data),
                justificacion=user_data.get('justificacion', 'Actualización de usuario')
            )
            
            return {
                'success': True,
                'message': 'Usuario actualizado exitosamente',
                'user': user.to_dict()
            }
            
        except Exception as e:
            current_app.logger.error(f"Error al actualizar usuario: {str(e)}")
            db.session.rollback()
            return {
                'success': False,
                'message': 'Error interno del servidor',
                'user': None
            }
    
    @classmethod
    def deactivate_user(cls, user_id, deactivated_by_id, justificacion):
        """Desactivar usuario"""
        try:
            user = User.get_by_id(user_id)
            if not user:
                return {
                    'success': False,
                    'message': 'Usuario no encontrado'
                }
            
            if not user.activo:
                return {
                    'success': False,
                    'message': 'El usuario ya está desactivado'
                }
            
            user.activo = False
            user.save()
            
            # Log de auditoría
            from app.models.audit import AuditLog
            from app.models.enums import ModificationType
            
            AuditLog.log_modification(
                formulario_id=user.id,
                formulario_tipo='USER',
                usuario_id=deactivated_by_id,
                tipo_modificacion=ModificationType.UPDATE,
                campo_modificado='activo',
                valor_anterior='True',
                valor_nuevo='False',
                justificacion=justificacion
            )
            
            return {
                'success': True,
                'message': 'Usuario desactivado exitosamente'
            }
            
        except Exception as e:
            current_app.logger.error(f"Error al desactivar usuario: {str(e)}")
            db.session.rollback()
            return {
                'success': False,
                'message': 'Error interno del servidor'
            }
    
    @classmethod
    def reset_password(cls, email):
        """Resetear contraseña de usuario"""
        try:
            user = User.get_by_email(email)
            if not user:
                # Por seguridad, no revelar si el email existe
                return {
                    'success': True,
                    'message': 'Si el email existe, se enviará un enlace de recuperación'
                }
            
            if not user.activo:
                return {
                    'success': False,
                    'message': 'La cuenta está desactivada'
                }
            
            # Generar nueva contraseña temporal
            new_password = cls.generate_temporary_password()
            user.set_password(new_password)
            
            # Resetear intentos fallidos
            user.intentos_fallidos = 0
            user.bloqueado_hasta = None
            user.save()
            
            # En un sistema real, aquí se enviaría un email
            # Por ahora, devolvemos la contraseña temporal
            
            return {
                'success': True,
                'message': 'Contraseña reseteada exitosamente',
                'temporary_password': new_password  # Solo para desarrollo
            }
            
        except Exception as e:
            current_app.logger.error(f"Error al resetear contraseña: {str(e)}")
            db.session.rollback()
            return {
                'success': False,
                'message': 'Error interno del servidor'
            }
    
    @classmethod
    def generate_temporary_password(cls, length=12):
        """Generar contraseña temporal segura"""
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        password = ''.join(secrets.choice(alphabet) for _ in range(length))
        return password
    
    @classmethod
    def get_user_activity_summary(cls, user_id, days=30):
        """Obtener resumen de actividad del usuario"""
        try:
            user = User.get_by_id(user_id)
            if not user:
                return None
            
            from app.models.audit import AuditLog
            from datetime import timedelta
            
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Obtener logs de actividad
            activity_logs = AuditLog.query.filter(
                AuditLog.usuario_id == user_id,
                AuditLog.created_at >= cutoff_date
            ).order_by(AuditLog.created_at.desc()).limit(100).all()
            
            # Estadísticas
            total_actions = len(activity_logs)
            action_types = {}
            for log in activity_logs:
                action_type = log.tipo_modificacion.value
                action_types[action_type] = action_types.get(action_type, 0) + 1
            
            return {
                'user': user.to_dict(),
                'period_days': days,
                'total_actions': total_actions,
                'action_types': action_types,
                'recent_activity': [log.to_dict() for log in activity_logs[:10]],
                'last_login': user.ultimo_acceso.isoformat() if user.ultimo_acceso else None
            }
            
        except Exception as e:
            current_app.logger.error(f"Error al obtener actividad del usuario: {str(e)}")
            return None