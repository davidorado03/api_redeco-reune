# Sistema de Gestión REDECO/REUNE

Sistema web para gestionar quejas de clientes de instituciones financieras y reportarlas a CONDUSEF a través de los sistemas REDECO (Registro de Prestadores de Servicios Financieros) y REUNE (Registro de Usuarios de Servicios Financieros).

## 📋 Características Principales

- 🗂️ **Gestión de Clientes**: CRUD completo con validación de RFC y datos geográficos
- 📝 **Gestión de Quejas**: Registro, edición y envío de quejas a CONDUSEF
- 📤 **Envío Batch**: Envío masivo de múltiples quejas al sistema REUNE
- 📊 **Catálogos Actualizados**: Sincronización con APIs de CONDUSEF (medios, niveles, productos, causas)
- 🌍 **Datos Geográficos**: Integración con SEPOMEX con fallback local para Zacatecas
- 🔐 **Autenticación**: Login con credenciales CONDUSEF y tokens JWT
- 📈 **Historial de Envíos**: Seguimiento de todas las quejas enviadas

## 🚀 Inicio Rápido con Docker (Recomendado)

### Requisitos Previos

- [Docker Desktop](https://www.docker.com/products/docker-desktop) instalado
- Docker Compose (incluido con Docker Desktop)

### 1. Clonar y levantar el proyecto

```bash
# Navegar al directorio del proyecto
cd frontend_REDECO

# Construir y levantar los contenedores
docker-compose up --build
```

La aplicación estará disponible en: **http://localhost:8000**

### 2. Acceder al sistema

**Usuario administrador por defecto:**
- Usuario: `admin`
- Contraseña: `admin123`

Accede al admin de Django en: **http://localhost:8000/admin/**

### 3. Detener la aplicación

```bash
# Detener contenedores
docker-compose down

# Detener y eliminar volúmenes (limpieza completa)
docker-compose down -v
```

## 🏗️ Arquitectura Docker

La aplicación se compone de dos servicios:

### **web** - Aplicación Django
- Puerto: `8000`
- Framework: Django 4.2.11
- WSGI Server: Gunicorn con 3 workers
- Auto-reload habilitado en desarrollo

### **db** - Base de Datos PostgreSQL
- Puerto: `5432`
- Versión: PostgreSQL 16 Alpine
- Base de datos: `redeco_db`
- Usuario: `redeco_user`
- Password: `redeco_password`

### Volúmenes Persistentes
- **postgres_data**: Datos de PostgreSQL
- **static_volume**: Archivos estáticos de Django
- **Bind mount (.:/app)**: Código fuente (hot reload)

## 🔧 Configuración Inicial

### Poblar Catálogos de CONDUSEF

Los catálogos se pueblan automáticamente al iniciar. Para actualizar manualmente:

```bash
# Catálogos públicos (medios, niveles, estados)
docker-compose exec web python manage.py fetch_catalogs --medios --niveles --estados

# Catálogos protegidos (productos y causas - requieren credenciales)
docker-compose exec web python manage.py fetch_catalogs --productos --causas --username "UCISA" --password "tu_password"

# Todos los catálogos a la vez
docker-compose exec web python manage.py fetch_catalogs --all --username "UCISA" --password "tu_password"
```

### Cargar Datos Geográficos Locales (Zacatecas)

Para tener datos del municipio de Zacatecas disponibles cuando la API de SEPOMEX falle:

```bash
docker-compose exec web python manage.py load_zacatecas_municipio
```

**¿Qué hace?**
- Descarga CPs, municipios y colonias del rango 98000-98999 (Zacatecas y Guadalupe)
- Guarda ~103 códigos postales, 5 municipios y ~618 colonias
- Tiempo estimado: 1-2 minutos
- **Beneficio**: El sistema funcionará offline si la API de SEPOMEX falla

**Uso automático**: Los datos locales se usan automáticamente como respaldo cuando la API externa no responde.

### Limpiar Datos de Prueba

Si realizaste pruebas y quieres limpiar la base de datos:

```bash
docker-compose exec web python manage.py reset_test_data --confirm
```

Esto elimina:
- Todos los clientes
- Todas las quejas
- Todos los envíos
- Reinicia los IDs a 1

## 🗄️ Gestión de Base de Datos

### Migraciones

```bash
# Crear migraciones (después de cambiar modelos)
docker-compose exec web python manage.py makemigrations

# Aplicar migraciones
docker-compose exec web python manage.py migrate
```

### Acceder al Shell de Django

```bash
docker-compose exec web python manage.py shell
```

### Acceder a PostgreSQL directamente

```bash
docker-compose exec db psql -U redeco_user -d redeco_db
```

### Crear Superusuario Adicional

```bash
docker-compose exec web python manage.py createsuperuser
```

## 🔄 Desarrollo

### Ver Logs en Tiempo Real

```bash
# Todos los servicios
docker-compose logs -f

# Solo la aplicación web
docker-compose logs -f web

# Solo la base de datos
docker-compose logs -f db
```

### Reiniciar Servicios

```bash
# Reiniciar la aplicación web
docker-compose restart web

# Reiniciar todos los servicios
docker-compose restart
```

### Reconstruir Después de Cambios

```bash
# Después de cambiar requirements.txt o Dockerfile
docker-compose up --build

# Forzar reconstrucción completa
docker-compose build --no-cache
docker-compose up
```

### Ejecutar Comandos Django

```bash
# Patrón general
docker-compose exec web python manage.py <comando>

# Ejemplos
docker-compose exec web python manage.py shell
docker-compose exec web python manage.py dbshell
docker-compose exec web python manage.py collectstatic
```

### Ejecutar Comandos en el Contenedor

```bash
# Acceder a bash dentro del contenedor
docker-compose exec web bash

# Ver variables de entorno
docker-compose exec web env
```

## 📦 Instalación Local (Alternativa sin Docker)

Si prefieres ejecutar sin Docker:

### Requisitos
- Python 3.12+
- PostgreSQL 16
- virtualenv

### Instalación

```powershell
# Crear entorno virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
# Crea un archivo .env con:
# DEBUG=True
# DJANGO_SECRET_KEY=tu-clave-secura
# DATABASE_URL=postgresql://usuario:password@localhost:5432/redeco_db

# Aplicar migraciones
python manage.py migrate

# Crear superusuario
python manage.py createsuperuser

# Ejecutar servidor
python manage.py runserver
```

La aplicación estará en: **http://127.0.0.1:8000**

## 🌐 Variables de Entorno

Configuradas en `docker-compose.yml`:

```yaml
DEBUG=True                          # False en producción
DJANGO_SECRET_KEY=secret-key        # Cambiar en producción
ALLOWED_HOSTS=localhost,127.0.0.1   # Agregar dominio en producción
DATABASE_URL=postgresql://...       # URL de conexión a PostgreSQL
REDECO_API_BASE=https://api.condusef.gob.mx
REUNE_API_BASE=https://api-reune.condusef.gob.mx
```

## 📚 Documentación

- **[SRS.md](SRS.md)**: Especificación completa de requisitos del software
- **[CATALOGS_README.md](CATALOGS_README.md)**: Documentación de catálogos y sincronización

## 🐛 Troubleshooting

### Puerto 8000 ya en uso

```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# O cambiar el puerto en docker-compose.yml:
ports:
  - "8080:8000"  # Usa puerto 8080
```

### PostgreSQL no está listo

```bash
# Limpiar y reconstruir
docker-compose down -v
docker-compose up --build
```

### Ver estado de contenedores

```bash
docker-compose ps
```

### Problemas con migraciones

```bash
# Reiniciar base de datos
docker-compose down -v
docker-compose up --build
```

### Contenedores no se detienen

```bash
# Forzar detención
docker-compose down --remove-orphans

# Si persiste
docker stop $(docker ps -aq)
docker rm $(docker ps -aq)
```

## 🧹 Limpieza

```bash
# Limpiar contenedores detenidos e imágenes sin usar
docker system prune -a

# Eliminar volúmenes huérfanos
docker volume prune

# Limpieza completa (¡cuidado, elimina TODO!)
docker system prune -a --volumes
```

## 🚀 Despliegue en Producción

Para producción, considera:

1. ✅ **Cambiar DEBUG a False**
2. ✅ **Usar DJANGO_SECRET_KEY seguro** (generar con `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`)
3. ✅ **Configurar ALLOWED_HOSTS** con tu dominio
4. ✅ **Usar variables de entorno** para secretos sensibles
5. ✅ **Configurar HTTPS** con proxy reverso (Nginx/Traefik)
6. ✅ **Usar PostgreSQL gestionado** (no en contenedor)
7. ✅ **Configurar backups automáticos** de la base de datos
8. ✅ **Ajustar workers de Gunicorn** según CPU disponible

### Ejemplo docker-compose.prod.yml

```yaml
version: '3.8'

services:
  web:
    build: .
    command: gunicorn frontend_redeco.wsgi:application --bind 0.0.0.0:8000 --workers 4
    volumes:
      - static_volume:/app/staticfiles
    environment:
      - DEBUG=False
      - DJANGO_SECRET_KEY=${DJANGO_SECRET_KEY}
      - ALLOWED_HOSTS=${ALLOWED_HOSTS}
      - DATABASE_URL=${DATABASE_URL}
    restart: always
    depends_on:
      - db

  db:
    image: postgres:16-alpine
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      - POSTGRES_DB=redeco_db
      - POSTGRES_USER=redeco_user
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    restart: always

volumes:
  postgres_data:
  static_volume:
```

Levantar en producción:

```bash
docker-compose -f docker-compose.prod.yml up -d
```

## 📁 Estructura del Proyecto

```
frontend_REDECO/
├── docker-compose.yml          # Orquestación de contenedores
├── Dockerfile                  # Imagen de aplicación
├── docker-entrypoint.sh        # Script de inicio
├── requirements.txt            # Dependencias Python
├── manage.py                   # CLI de Django
├── README.md                   # Esta documentación
├── SRS.md                      # Especificación de requisitos
│
├── frontend_redeco/            # Configuración Django
│   ├── settings.py             # Configuración principal
│   ├── urls.py                 # URLs raíz
│   └── wsgi.py                 # WSGI application
│
├── redeco_frontend/            # Aplicación principal
│   ├── models.py               # 14 modelos
│   ├── admin.py                # Django Admin
│   ├── services.py             # Integración APIs
│   │
│   ├── views/                  # Vistas organizadas
│   │   ├── auth_views.py       # Login, logout
│   │   ├── catalog_views.py    # Catálogos
│   │   ├── clientes_views.py   # CRUD clientes
│   │   ├── quejas_views.py     # Gestión quejas
│   │   ├── create_queja_view.py# Crear queja
│   │   ├── envios_views.py     # Historial envíos
│   │   └── reune_views.py      # Integración REUNE
│   │
│   └── management/             # Comandos personalizados
│       └── commands/
│           ├── fetch_catalogs.py
│           ├── load_zacatecas_municipio.py
│           └── reset_test_data.py
│
├── templates/                  # Templates Django
│   ├── base.html
│   ├── index.html
│   ├── quejas_list.html
│   └── ...
│
└── static/                     # Archivos estáticos
    ├── css/
    └── js/
```

## 🛠️ Stack Tecnológico

- **Backend**: Python 3.12, Django 4.2.11
- **Base de Datos**: PostgreSQL 16
- **WSGI Server**: Gunicorn 20.1.0
- **Frontend**: Bootstrap 5.3, JavaScript ES6+
- **Contenedores**: Docker & Docker Compose
- **APIs Externas**: CONDUSEF (REDECO/REUNE), SEPOMEX

## 📞 Soporte y Recursos

- [Documentación Django](https://docs.djangoproject.com/)
- [Docker Documentation](https://docs.docker.com/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Bootstrap Documentation](https://getbootstrap.com/docs/)

## 📄 Licencia

Este proyecto es de uso interno para Unión de Crédito Integral, S.A. de C.V. (UCISA).
