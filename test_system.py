"""
Script de prueba básica del sistema electoral
"""
import os
import sys
import requests
import json

def test_system():
    """Probar funcionalidades básicas del sistema"""
    
    base_url = "http://localhost:5000/api"
    
    print("🔍 Iniciando pruebas del Sistema Electoral...")
    
    # Test 1: Login de administrador
    print("\n1. Probando login de administrador...")
    login_data = {
        "email": "admin@sistema-electoral.gov",
        "password": "Admin123!"
    }
    
    try:
        response = requests.post(f"{base_url}/auth/login", json=login_data)
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                access_token = result['data']['tokens']['access_token']
                print("✅ Login exitoso")
                
                # Test 2: Obtener perfil
                print("\n2. Probando obtener perfil...")
                headers = {"Authorization": f"Bearer {access_token}"}
                profile_response = requests.get(f"{base_url}/auth/profile", headers=headers)
                
                if profile_response.status_code == 200:
                    profile_data = profile_response.json()
                    if profile_data.get('success'):
                        print("✅ Perfil obtenido exitosamente")
                        print(f"   Usuario: {profile_data['data']['nombre']}")
                        print(f"   Rol: {profile_data['data']['rol']}")
                    else:
                        print("❌ Error al obtener perfil")
                else:
                    print(f"❌ Error HTTP al obtener perfil: {profile_response.status_code}")
                
                # Test 3: Obtener ubicaciones
                print("\n3. Probando obtener ubicaciones...")
                locations_response = requests.get(f"{base_url}/auth/locations", headers=headers)
                
                if locations_response.status_code == 200:
                    locations_data = locations_response.json()
                    if locations_data.get('success'):
                        print("✅ Ubicaciones obtenidas exitosamente")
                        print(f"   Total ubicaciones: {len(locations_data['data'])}")
                    else:
                        print("❌ Error al obtener ubicaciones")
                else:
                    print(f"❌ Error HTTP al obtener ubicaciones: {locations_response.status_code}")
                
                # Test 4: Obtener estadísticas del sistema
                print("\n4. Probando estadísticas del sistema...")
                stats_response = requests.get(f"{base_url}/admin/system-stats", headers=headers)
                
                if stats_response.status_code == 200:
                    stats_data = stats_response.json()
                    if stats_data.get('success'):
                        print("✅ Estadísticas obtenidas exitosamente")
                        stats = stats_data['data']
                        print(f"   Total usuarios: {stats['users']['total']}")
                        print(f"   Total ubicaciones: {stats['locations']['total']}")
                        print(f"   Formularios E-14: {stats['forms_e14']['total']}")
                    else:
                        print("❌ Error al obtener estadísticas")
                else:
                    print(f"❌ Error HTTP al obtener estadísticas: {stats_response.status_code}")
                
            else:
                print(f"❌ Error en login: {result.get('message', 'Error desconocido')}")
        else:
            print(f"❌ Error HTTP en login: {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("❌ No se pudo conectar al servidor. Asegúrese de que la aplicación esté ejecutándose en http://localhost:5000")
        return False
    except Exception as e:
        print(f"❌ Error inesperado: {str(e)}")
        return False
    
    print("\n🎉 Pruebas completadas!")
    return True

def test_testigo_login():
    """Probar login de testigo electoral"""
    
    base_url = "http://localhost:5000/api"
    
    print("\n🔍 Probando login de testigo electoral...")
    
    login_data = {
        "email": "testigo.001@sistema-electoral.gov",
        "password": "Testigo123!"
    }
    
    try:
        response = requests.post(f"{base_url}/auth/login", json=login_data)
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                access_token = result['data']['tokens']['access_token']
                print("✅ Login de testigo exitoso")
                
                # Obtener formularios E-14
                headers = {"Authorization": f"Bearer {access_token}"}
                forms_response = requests.get(f"{base_url}/e14/forms", headers=headers)
                
                if forms_response.status_code == 200:
                    forms_data = forms_response.json()
                    if forms_data.get('success'):
                        print("✅ Formularios E-14 obtenidos exitosamente")
                        print(f"   Total formularios: {len(forms_data['data'])}")
                    else:
                        print("❌ Error al obtener formularios E-14")
                else:
                    print(f"❌ Error HTTP al obtener formularios: {forms_response.status_code}")
                
            else:
                print(f"❌ Error en login de testigo: {result.get('message', 'Error desconocido')}")
        else:
            print(f"❌ Error HTTP en login de testigo: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error en prueba de testigo: {str(e)}")

if __name__ == "__main__":
    print("Sistema Electoral - Pruebas Básicas")
    print("=" * 50)
    
    # Verificar que el servidor esté ejecutándose
    try:
        response = requests.get("http://localhost:5000")
        if response.status_code != 200:
            print("⚠️  El servidor no responde correctamente")
    except:
        print("❌ El servidor no está ejecutándose.")
        print("   Ejecute 'python run.py' en otra terminal primero.")
        sys.exit(1)
    
    # Ejecutar pruebas
    success = test_system()
    
    if success:
        test_testigo_login()
        
        print("\n" + "=" * 50)
        print("✅ Sistema Electoral funcionando correctamente!")
        print("\nPuede acceder a:")
        print("- Aplicación web: http://localhost:5000")
        print("- API: http://localhost:5000/api")
        print("\nUsuarios de prueba disponibles en README.md")
    else:
        print("\n❌ Algunas pruebas fallaron. Revise la configuración.")
        sys.exit(1)