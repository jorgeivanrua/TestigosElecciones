"""
Script para probar autenticación directamente
"""
from app import create_app, db
from app.models.user import User
from app.services.auth_service import AuthService

def test_authentication():
    """Probar autenticación"""
    app = create_app('development')
    
    with app.app_context():
        print("Probando autenticación...")
        
        # Verificar que el usuario existe
        user = User.query.filter_by(email='admin@sistema-electoral.gov').first()
        if user:
            print(f"✓ Usuario encontrado: {user.nombre}")
            print(f"  - Email: {user.email}")
            print(f"  - Rol: {user.rol}")
            print(f"  - Activo: {user.activo}")
            
            # Probar contraseña
            if user.check_password('Admin123!'):
                print("✓ Contraseña correcta")
            else:
                print("✗ Contraseña incorrecta")
                
            # Probar método authenticate
            auth_user = User.authenticate('admin@sistema-electoral.gov', 'Admin123!')
            if auth_user:
                print("✓ Método authenticate funciona")
            else:
                print("✗ Método authenticate falla")
                
            # Probar servicio completo
            result = AuthService.authenticate_user('admin@sistema-electoral.gov', 'Admin123!')
            print(f"Resultado del servicio: {result}")
            
        else:
            print("✗ Usuario no encontrado")
            
            # Listar todos los usuarios
            users = User.query.all()
            print(f"Usuarios en la base de datos: {len(users)}")
            for u in users:
                print(f"  - {u.email} ({u.rol})")

if __name__ == "__main__":
    test_authentication()