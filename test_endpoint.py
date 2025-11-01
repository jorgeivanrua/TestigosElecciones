"""
Script para agregar un endpoint de prueba
"""
from app import create_app
from app.models.user import User
from flask import jsonify

def add_test_endpoint():
    """Agregar endpoint de prueba"""
    app = create_app('development')
    
    @app.route('/test/users')
    def test_users():
        try:
            users = User.query.all()
            return jsonify({
                'success': True,
                'count': len(users),
                'users': [{'email': u.email, 'nombre': u.nombre, 'activo': u.activo} for u in users]
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            })
    
    return app

if __name__ == '__main__':
    app = add_test_endpoint()
    app.run(debug=True, host='0.0.0.0', port=5001)