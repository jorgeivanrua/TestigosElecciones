# Sistema Electoral de Recolección y Alertas Tempranas (E-14/E-24)

Sistema integral para la digitalización, validación y consolidación de datos electorales desde mesas de votación hasta consolidación departamental.

## Características Principales

- **Captura de Formularios E-14**: Testigos electorales pueden digitalizar formularios con validación automática
- **Gestión de Formularios E-24**: Coordinadores manejan datos oficiales consolidados
- **Flujo Jerárquico**: Validación por niveles (puesto → municipal → departamental)
- **Detección de Discrepancias**: Comparación automática entre E-14 y E-24
- **Sistema de Alertas**: Notificaciones en tiempo real por inconsistencias
- **Auditoría Completa**: Trazabilidad de todas las modificaciones
- **Control de Acceso**: Roles específicos con permisos granulares

## Roles del Sistema

1. **Testigo Electoral**: Captura inicial de datos E-14
2. **Coordinador de Puesto**: Validación E-14 y gestión E-24
3. **Coordinador Municipal**: Consolidación municipal
4. **Coordinador Departamental**: Validación regional final
5. **Auditor**: Supervisión y trazabilidad completa
6. **Sistemas**: Administración del sistema

## Tecnologías

- **Backend**: Python 3.9+ con Flask 2.x
- **Base de Datos**: SQLite con SQLAlchemy ORM
- **Frontend**: HTML5, CSS3, JavaScript (Bootstrap 5)
- **Autenticación**: JWT (JSON Web Tokens)
- **Validación**: Marshmallow
- **Imágenes**: Pillow para optimización

## Instalación

### Prerrequisitos

- Python 3.9 o superior
- pip (gestor de paquetes de Python)

### Pasos de Instalación

1. **Clonar el repositorio**
   ```bash
   git clone <repository-url>
   cd sistema-electoral
   ```

2. **Crear entorno virtual**
   ```bash
   python -m venv venv
   
   # En Windows
   venv\\Scripts\\activate
   
   # En Linux/Mac
   source venv/bin/activate
   ```

3. **Instalar dependencias**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configurar variables de entorno**
   ```bash
   # Copiar archivo de ejemplo
   cp .env.example .env
   
   # Editar .env con sus configuraciones
   ```

5. **Inicializar base de datos**
   ```bash
   python init_db.py
   ```

6. **Ejecutar la aplicación**
   ```bash
   python run.py
   ```

La aplicación estará disponible en `http://localhost:5000`

## Usuarios de Ejemplo

Después de ejecutar `init_db.py`, se crearán los siguientes usuarios:

| Rol | Email | Contraseña |
|-----|-------|------------|
| Administrador | admin@sistema-electoral.gov | Admin123! |
| Coordinador Departamental | coord.dept@sistema-electoral.gov | Coord123! |
| Coordinador Municipal | coord.municipal@sistema-electoral.gov | Coord123! |
| Coordinador de Puesto | coord.puesto@sistema-electoral.gov | Coord123! |
| Testigo Electoral | testigo.001@sistema-electoral.gov | Testigo123! |
| Auditor | auditor@sistema-electoral.gov | Auditor123! |

## Estructura del Proyecto

```
sistema-electoral/
├── app/
│   ├── models/          # Modelos de base de datos
│   ├── routes/          # Endpoints API
│   ├── services/        # Lógica de negocio
│   ├── templates/       # Vistas HTML
│   ├── static/         # CSS, JS, imágenes
│   └── utils/          # Utilidades y validadores
├── config/             # Configuraciones por entorno
├── tests/              # Tests del sistema
├── init_db.py          # Script de inicialización
├── run.py              # Punto de entrada
└── requirements.txt    # Dependencias
```

## API Endpoints

### Autenticación
- `POST /api/auth/login` - Iniciar sesión
- `POST /api/auth/refresh` - Refrescar token
- `POST /api/auth/logout` - Cerrar sesión
- `GET /api/auth/profile` - Obtener perfil del usuario

### Formularios E-14
- `GET /api/e14/forms` - Listar formularios E-14
- `POST /api/e14/forms` - Crear formulario E-14
- `GET /api/e14/forms/{id}` - Obtener formulario específico
- `PUT /api/e14/forms/{id}` - Actualizar formulario
- `POST /api/e14/forms/{id}/submit` - Enviar para revisión
- `POST /api/e14/forms/{id}/approve` - Aprobar formulario
- `POST /api/e14/forms/{id}/reject` - Rechazar formulario

### Formularios E-24
- `GET /api/e24/forms` - Listar formularios E-24
- `POST /api/e24/forms` - Crear formulario E-24
- `GET /api/e24/forms/{id}/compare` - Comparar con E-14

### Coordinación
- `GET /api/coordination/dashboard` - Dashboard de coordinación
- `GET /api/coordination/pending-forms` - Formularios pendientes
- `GET /api/coordination/alerts` - Alertas del sistema

### Auditoría
- `GET /api/audit/logs` - Logs de auditoría
- `GET /api/audit/discrepancy-reports` - Reportes de discrepancias

### Administración
- `GET /api/admin/system-stats` - Estadísticas del sistema
- `POST /api/admin/locations` - Crear ubicaciones

## Flujo de Trabajo

### 1. Captura E-14 (Testigo Electoral)
1. Iniciar sesión en el sistema
2. Tomar foto del formulario E-14 físico
3. Digitalizar todos los datos del formulario
4. Sistema valida automáticamente los totales
5. Enviar formulario para revisión

### 2. Validación E-14 (Coordinador de Puesto)
1. Revisar formularios E-14 enviados
2. Comparar imagen vs datos digitados
3. Aprobar, rechazar o corregir con justificación
4. Formularios aprobados pasan al siguiente nivel

### 3. Gestión E-24 (Coordinador de Puesto)
1. Subir imagen del formulario E-24 oficial
2. Digitalizar datos oficiales consolidados
3. Sistema compara automáticamente con E-14 aprobados
4. Generar alertas por discrepancias significativas

### 4. Consolidación Municipal/Departamental
1. Revisar consolidados de nivel inferior
2. Validar correspondencia entre E-14 y E-24
3. Generar reportes por nivel
4. Autorizar publicación de resultados

## Validaciones del Sistema

### Validaciones de Datos
- Total de votos ≤ Total de votantes registrados
- Suma de votos por partidos + nulos + no marcados = Total de votos
- Unicidad por mesa (un E-14 por mesa por testigo)
- Rangos numéricos válidos (no negativos)

### Reglas de Flujo
- Solo avanza al siguiente nivel si fue aprobado
- Toda modificación requiere justificación obligatoria
- Alertas automáticas por tiempos de respuesta prolongados
- Notificaciones por discrepancias críticas (>5% por defecto)

## Seguridad

### Autenticación y Autorización
- Tokens JWT con expiración configurable
- Control de acceso basado en roles (RBAC)
- Gestión de sesiones con invalidación automática
- Políticas de contraseñas seguras

### Protección de Datos
- Trazabilidad completa de modificaciones
- Validación y sanitización de entradas
- Validación de tipos y tamaños de archivos
- Logging de todos los accesos y actividades

### Monitoreo de Seguridad
- Bloqueo temporal por intentos fallidos de login
- Detección de patrones anómalos en datos
- Verificación periódica de consistencia
- Registro completo de accesos al sistema

## Configuración

### Variables de Entorno Principales

```bash
# Seguridad
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-here

# Base de datos
DATABASE_URL=sqlite:///sistema_electoral.db

# Archivos
UPLOAD_FOLDER=app/static/uploads

# Sistema electoral
DISCREPANCY_THRESHOLD=0.05  # 5% umbral de discrepancia
TIMEOUT_HOURS=24           # Horas para escalamiento de alertas
```

### Configuración por Entornos

- **Desarrollo**: `config/development.py`
- **Producción**: `config/production.py`
- **Testing**: `config/testing.py`

## Testing

```bash
# Ejecutar todos los tests
python -m pytest

# Ejecutar con cobertura
python -m pytest --cov=app

# Ejecutar tests específicos
python -m pytest tests/test_auth.py
```

## Despliegue en Producción

### Consideraciones de Seguridad
1. Cambiar todas las claves secretas por defecto
2. Configurar HTTPS obligatorio
3. Implementar backup automático de base de datos
4. Configurar logging en archivos rotativos
5. Establecer límites de tamaño de archivos
6. Configurar firewall y acceso restringido

### Ejemplo con Gunicorn
```bash
# Instalar Gunicorn
pip install gunicorn

# Ejecutar en producción
gunicorn -w 4 -b 0.0.0.0:8000 run:app
```

## Contribución

1. Fork el repositorio
2. Crear rama para nueva funcionalidad (`git checkout -b feature/nueva-funcionalidad`)
3. Commit los cambios (`git commit -am 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Crear Pull Request

## Licencia

Este proyecto está bajo la Licencia MIT. Ver archivo `LICENSE` para más detalles.

## Soporte

Para soporte técnico o reportar problemas:
- Crear issue en el repositorio
- Contactar al equipo de desarrollo
- Revisar la documentación técnica en `/docs`

## Changelog

### v1.0.0 (2024-01-XX)
- Implementación inicial del sistema
- Módulos de autenticación y gestión de usuarios
- Captura y validación de formularios E-14
- Gestión básica de formularios E-24
- Sistema de alertas y auditoría
- Dashboard por roles
- API REST completa