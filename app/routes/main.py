"""
Rutas principales para vistas web
"""
from flask import Blueprint, render_template, redirect, url_for, request, session, flash
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from app.models.user import User
from app.models.enums import UserRole
import jwt as pyjwt

# Crear blueprint
main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """Página principal - redirige al login o dashboard según autenticación"""
    try:
        # Verificar si hay token en cookies o headers
        verify_jwt_in_request(optional=True)
        user_id = get_jwt_identity()
        
        if user_id:
            user = User.get_by_id(user_id)
            if user and user.activo:
                return redirect(url_for('main.dashboard'))
    except:
        pass
    
    return redirect(url_for('main.login'))

@main_bp.route('/login')
def login():
    """Página de login"""
    return render_template('auth/login.html')

@main_bp.route('/dashboard')
def dashboard():
    """Dashboard principal según rol del usuario"""
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user or not user.activo:
            flash('Usuario no válido', 'error')
            return redirect(url_for('main.login'))
        
        # Redirigir según el rol del usuario
        if user.rol == UserRole.TESTIGO_ELECTORAL:
            return redirect(url_for('main.testigo_dashboard'))
        elif user.rol == UserRole.COORDINADOR_PUESTO:
            return redirect(url_for('main.coordinador_puesto_dashboard'))
        elif user.rol == UserRole.COORDINADOR_MUNICIPAL:
            return redirect(url_for('main.coordinador_municipal_dashboard'))
        elif user.rol == UserRole.COORDINADOR_DEPARTAMENTAL:
            return redirect(url_for('main.coordinador_departamental_dashboard'))
        elif user.rol == UserRole.AUDITOR:
            return redirect(url_for('main.auditor_dashboard'))
        elif user.rol == UserRole.SISTEMAS:
            return redirect(url_for('main.admin_dashboard'))
        else:
            flash('Rol de usuario no reconocido', 'error')
            return redirect(url_for('main.login'))
            
    except Exception as e:
        flash('Sesión expirada o inválida', 'error')
        return redirect(url_for('main.login'))

@main_bp.route('/logout')
def logout():
    """Cerrar sesión"""
    # Limpiar cualquier dato de sesión
    session.clear()
    flash('Sesión cerrada exitosamente', 'success')
    return redirect(url_for('main.login'))

@main_bp.route('/testigo')
@main_bp.route('/testigo/dashboard')
def testigo_dashboard():
    """Dashboard específico para testigos electorales"""
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user or user.rol != UserRole.TESTIGO_ELECTORAL:
            flash('Acceso no autorizado', 'error')
            return redirect(url_for('main.login'))
        
        return render_template('testigo/dashboard.html', user=user)
        
    except Exception as e:
        flash('Sesión expirada o inválida', 'error')
        return redirect(url_for('main.login'))

@main_bp.route('/coordinador/puesto')
def coordinador_puesto_dashboard():
    """Dashboard para coordinadores de puesto"""
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user or user.rol != UserRole.COORDINADOR_PUESTO:
            flash('Acceso no autorizado', 'error')
            return redirect(url_for('main.login'))
        
        return render_template('coordinador/puesto_dashboard.html', user=user)
        
    except Exception as e:
        flash('Sesión expirada o inválida', 'error')
        return redirect(url_for('main.login'))

@main_bp.route('/coordinador/municipal')
def coordinador_municipal_dashboard():
    """Dashboard para coordinadores municipales"""
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user or user.rol != UserRole.COORDINADOR_MUNICIPAL:
            flash('Acceso no autorizado', 'error')
            return redirect(url_for('main.login'))
        
        return render_template('coordinador/municipal_dashboard.html', user=user)
        
    except Exception as e:
        flash('Sesión expirada o inválida', 'error')
        return redirect(url_for('main.login'))

@main_bp.route('/coordinador/departamental')
def coordinador_departamental_dashboard():
    """Dashboard para coordinadores departamentales"""
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user or user.rol != UserRole.COORDINADOR_DEPARTAMENTAL:
            flash('Acceso no autorizado', 'error')
            return redirect(url_for('main.login'))
        
        return render_template('coordinador/departamental_dashboard.html', user=user)
        
    except Exception as e:
        flash('Sesión expirada o inválida', 'error')
        return redirect(url_for('main.login'))

@main_bp.route('/auditor')
@main_bp.route('/auditor/dashboard')
def auditor_dashboard():
    """Dashboard para auditores"""
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user or user.rol != UserRole.AUDITOR:
            flash('Acceso no autorizado', 'error')
            return redirect(url_for('main.login'))
        
        return render_template('auditor/dashboard.html', user=user)
        
    except Exception as e:
        flash('Sesión expirada o inválida', 'error')
        return redirect(url_for('main.login'))

@main_bp.route('/admin')
@main_bp.route('/admin/dashboard')
def admin_dashboard():
    """Dashboard para administradores del sistema"""
    # Por ahora, crear un usuario de prueba para demostración
    from app.models.user import User
    from app.models.enums import UserRole
    
    # Buscar el usuario admin
    user = User.query.filter_by(email='admin@sistema-electoral.gov').first()
    
    if not user:
        flash('Usuario administrador no encontrado', 'error')
        return redirect(url_for('main.login'))
    
    return render_template('admin/dashboard.html', user=user)

@main_bp.route('/e14/nuevo')
def nuevo_e14():
    """Página para crear nuevo formulario E-14"""
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user or user.rol != UserRole.TESTIGO_ELECTORAL:
            flash('Acceso no autorizado', 'error')
            return redirect(url_for('main.login'))
        
        return render_template('testigo/nuevo_e14.html', user=user)
        
    except Exception as e:
        flash('Sesión expirada o inválida', 'error')
        return redirect(url_for('main.login'))

@main_bp.route('/e14/<int:form_id>')
def ver_e14(form_id):
    """Ver formulario E-14 específico"""
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user:
            flash('Sesión expirada o inválida', 'error')
            return redirect(url_for('main.login'))
        
        return render_template('forms/ver_e14.html', user=user, form_id=form_id)
        
    except Exception as e:
        flash('Sesión expirada o inválida', 'error')
        return redirect(url_for('main.login'))

@main_bp.route('/help')
def help():
    """Página de ayuda"""
    return render_template('help/index.html')

@main_bp.route('/about')
def about():
    """Página acerca del sistema"""
    return render_template('about.html')

@main_bp.route('/debug/users')
def debug_users():
    """Endpoint de debug para verificar usuarios"""
    from flask import jsonify
    from app import db
    try:
        # Intentar crear las tablas si no existen
        db.create_all()
        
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

@main_bp.route('/debug/init-db')
def debug_init_db():
    """Endpoint para inicializar la base de datos"""
    from flask import jsonify
    from app import db
    from app.models.enums import UserRole, LocationType
    from werkzeug.security import generate_password_hash
    
    try:
        # Crear todas las tablas
        db.create_all()
        
        # Verificar si ya hay usuarios
        if User.query.count() == 0:
            # Crear usuario administrador
            admin = User(
                nombre="Administrador del Sistema",
                email="admin@sistema-electoral.gov",
                password_hash=generate_password_hash("Admin123!"),
                rol=UserRole.SISTEMAS,
                activo=True
            )
            db.session.add(admin)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Base de datos inicializada y usuario admin creado'
            })
        else:
            return jsonify({
                'success': True,
                'message': 'Base de datos ya tiene usuarios'
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })