"""
Rutas para gestión de ubicaciones geográficas
"""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.user import User
from app.models.location import Location
from app.models.enums import LocationType, UserRole

# Crear blueprint
location_bp = Blueprint('location', __name__, url_prefix='/api/location')

@location_bp.route('/user-location', methods=['GET'])
@jwt_required()
def get_user_location():
    """Obtener información de ubicación del usuario actual"""
    try:
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user or not user.activo:
            return jsonify({'success': False, 'message': 'Usuario no válido'}), 401
        
        location_data = None
        if user.ubicacion:
            location_data = {
                'id': user.ubicacion.id,
                'nombre_completo': user.ubicacion.nombre_completo,
                'tipo': user.ubicacion.tipo.value,
                'departamento_codigo': user.ubicacion.departamento_codigo,
                'municipio_codigo': user.ubicacion.municipio_codigo,
                'puesto_codigo': user.ubicacion.puesto_codigo,
                'mesa_codigo': user.ubicacion.mesa_codigo,
                'latitud': user.ubicacion.latitud,
                'longitud': user.ubicacion.longitud,
                'total_votantes_registrados': user.ubicacion.total_votantes_registrados,
                'jerarquia': user.ubicacion.get_full_hierarchy_name()
            }
            
            # Obtener ubicación padre si existe
            parent = user.ubicacion.get_parent_location()
            if parent:
                location_data['parent'] = {
                    'id': parent.id,
                    'nombre_completo': parent.nombre_completo,
                    'tipo': parent.tipo.value,
                    'latitud': parent.latitud,
                    'longitud': parent.longitud
                }
        
        return jsonify({
            'success': True,
            'data': {
                'user': {
                    'id': user.id,
                    'nombre': user.nombre,
                    'rol': user.rol.value
                },
                'location': location_data
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@location_bp.route('/hierarchy/<int:location_id>', methods=['GET'])
@jwt_required()
def get_location_hierarchy(location_id):
    """Obtener jerarquía completa de una ubicación"""
    try:
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user or not user.activo:
            return jsonify({'success': False, 'message': 'Usuario no válido'}), 401
        
        location = Location.query.get(location_id)
        if not location:
            return jsonify({'success': False, 'message': 'Ubicación no encontrada'}), 404
        
        # Construir jerarquía
        hierarchy = []
        current = location
        
        while current:
            hierarchy.insert(0, {
                'id': current.id,
                'nombre_completo': current.nombre_completo,
                'tipo': current.tipo.value,
                'departamento_codigo': current.departamento_codigo,
                'municipio_codigo': current.municipio_codigo,
                'puesto_codigo': current.puesto_codigo,
                'mesa_codigo': current.mesa_codigo,
                'latitud': current.latitud,
                'longitud': current.longitud,
                'jerarquia': current.get_full_hierarchy_name()
            })
            current = current.get_parent_location()
        
        return jsonify({
            'success': True,
            'data': hierarchy
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@location_bp.route('/departamentos', methods=['GET'])
@jwt_required()
def get_departamentos():
    """Obtener lista de departamentos"""
    try:
        departamentos = Location.query.filter_by(
            tipo=LocationType.DEPARTAMENTO,
            activo=True
        ).order_by(Location.nombre_completo).all()
        
        data = []
        for dept in departamentos:
            municipios_count = Location.query.filter_by(
                departamento_codigo=dept.departamento_codigo,
                tipo=LocationType.MUNICIPIO,
                activo=True
            ).count()
            
            data.append({
                'id': dept.id,
                'codigo': dept.departamento_codigo,
                'nombre': dept.nombre_completo,
                'municipios_count': municipios_count,
                'latitud': dept.latitud,
                'longitud': dept.longitud
            })
        
        return jsonify({
            'success': True,
            'data': data
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@location_bp.route('/municipios/<departamento_codigo>', methods=['GET'])
@jwt_required()
def get_municipios_by_departamento(departamento_codigo):
    """Obtener municipios de un departamento"""
    try:
        municipios = Location.query.filter_by(
            departamento_codigo=departamento_codigo,
            tipo=LocationType.MUNICIPIO,
            activo=True
        ).order_by(Location.nombre_completo).all()
        
        data = []
        for muni in municipios:
            data.append({
                'id': muni.id,
                'codigo': muni.municipio_codigo,
                'nombre': muni.nombre_completo,
                'latitud': muni.latitud,
                'longitud': muni.longitud,
                'total_votantes_registrados': muni.total_votantes_registrados
            })
        
        return jsonify({
            'success': True,
            'data': data
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@location_bp.route('/search', methods=['GET'])
@jwt_required()
def search_locations():
    """Buscar ubicaciones por nombre"""
    try:
        query = request.args.get('q', '').strip()
        tipo = request.args.get('tipo', '')
        limit = min(int(request.args.get('limit', 20)), 100)
        
        if len(query) < 2:
            return jsonify({'success': False, 'message': 'Query muy corto'}), 400
        
        # Construir query base
        base_query = Location.query.filter(
            Location.nombre_completo.ilike(f'%{query}%'),
            Location.activo == True
        )
        
        # Filtrar por tipo si se especifica
        if tipo and tipo in ['departamento', 'municipio', 'puesto', 'mesa']:
            base_query = base_query.filter(Location.tipo == LocationType(tipo))
        
        locations = base_query.limit(limit).all()
        
        data = []
        for loc in locations:
            data.append({
                'id': loc.id,
                'nombre_completo': loc.nombre_completo,
                'tipo': loc.tipo.value,
                'jerarquia': loc.get_full_hierarchy_name(),
                'latitud': loc.latitud,
                'longitud': loc.longitud,
                'departamento_codigo': loc.departamento_codigo,
                'municipio_codigo': loc.municipio_codigo
            })
        
        return jsonify({
            'success': True,
            'data': data
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@location_bp.route('/map-data', methods=['GET'])
@jwt_required()
def get_map_data():
    """Obtener datos para visualización en mapa"""
    try:
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
        
        if not user or not user.activo:
            return jsonify({'success': False, 'message': 'Usuario no válido'}), 401
        
        # Determinar qué datos mostrar según el rol del usuario
        if user.rol == UserRole.COORDINADOR_DEPARTAMENTAL:
            # Mostrar municipios del departamento
            if user.ubicacion and user.ubicacion.tipo == LocationType.DEPARTAMENTO:
                locations = Location.query.filter_by(
                    departamento_codigo=user.ubicacion.departamento_codigo,
                    tipo=LocationType.MUNICIPIO,
                    activo=True
                ).all()
            else:
                locations = []
        elif user.rol == UserRole.COORDINADOR_MUNICIPAL:
            # Mostrar puestos del municipio
            if user.ubicacion and user.ubicacion.tipo == LocationType.MUNICIPIO:
                locations = Location.query.filter_by(
                    departamento_codigo=user.ubicacion.departamento_codigo,
                    municipio_codigo=user.ubicacion.municipio_codigo,
                    tipo=LocationType.PUESTO,
                    activo=True
                ).all()
            else:
                locations = [user.ubicacion] if user.ubicacion else []
        elif user.rol == UserRole.COORDINADOR_PUESTO:
            # Mostrar mesas del puesto
            if user.ubicacion and user.ubicacion.tipo == LocationType.PUESTO:
                locations = Location.query.filter_by(
                    departamento_codigo=user.ubicacion.departamento_codigo,
                    municipio_codigo=user.ubicacion.municipio_codigo,
                    puesto_codigo=user.ubicacion.puesto_codigo,
                    tipo=LocationType.MESA,
                    activo=True
                ).all()
            else:
                locations = [user.ubicacion] if user.ubicacion else []
        elif user.rol == UserRole.TESTIGO_ELECTORAL:
            # Mostrar solo su mesa
            locations = [user.ubicacion] if user.ubicacion else []
        elif user.rol in [UserRole.AUDITOR, UserRole.SISTEMAS]:
            # Mostrar todos los departamentos
            locations = Location.query.filter_by(
                tipo=LocationType.DEPARTAMENTO,
                activo=True
            ).all()
        else:
            locations = []
        
        # Preparar datos para el mapa
        map_data = []
        for loc in locations:
            if loc and loc.latitud and loc.longitud:
                map_data.append({
                    'id': loc.id,
                    'nombre': loc.nombre_completo,
                    'tipo': loc.tipo.value,
                    'lat': loc.latitud,
                    'lng': loc.longitud,
                    'jerarquia': loc.get_full_hierarchy_name(),
                    'total_votantes': loc.total_votantes_registrados or 0
                })
        
        return jsonify({
            'success': True,
            'data': {
                'locations': map_data,
                'center': {
                    'lat': 4.5709,  # Centro de Colombia
                    'lng': -74.2973
                },
                'zoom': 6 if user.rol in [UserRole.AUDITOR, UserRole.SISTEMAS] else 10
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500