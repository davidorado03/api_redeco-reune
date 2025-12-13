# Configuración de PostgreSQL para REDECO Frontend

## 1. Instalar PostgreSQL

### Windows
Descarga e instala PostgreSQL desde: https://www.postgresql.org/download/windows/

### macOS
```bash
brew install postgresql@15
brew services start postgresql@15
```

### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
```

## 2. Crear la base de datos

Abre la terminal de PostgreSQL (psql) y ejecuta:

```sql
-- Crear usuario
CREATE USER redeco_user WITH PASSWORD 'tu_password_seguro';

-- Crear base de datos
CREATE DATABASE redeco_db OWNER redeco_user;

-- Otorgar privilegios
GRANT ALL PRIVILEGES ON DATABASE redeco_db TO redeco_user;
```

## 3. Configurar variables de entorno

Copia el archivo `.env.example` a `.env`:

```bash
cp .env.example .env
```

Edita el archivo `.env` y actualiza la línea `DATABASE_URL`:

```
DATABASE_URL=postgresql://redeco_user:tu_password_seguro@localhost:5432/redeco_db
```

## 4. Instalar dependencias de Python

```bash
pip install -r requirements.txt
```

## 5. Ejecutar migraciones

```bash
python manage.py makemigrations
python manage.py migrate
```

## 6. Poblar catálogos iniciales

```bash
python manage.py populate_catalogs
```

## 7. Crear superusuario para el admin

```bash
python manage.py createsuperuser
```

## 8. Ejecutar el servidor

```bash
python manage.py runserver
```

## Notas adicionales

- El admin de Django estará disponible en: http://localhost:8000/admin/
- Para producción, asegúrate de:
  - Usar un password seguro para PostgreSQL
  - Cambiar `DEBUG=False` en el archivo .env
  - Actualizar `DJANGO_SECRET_KEY` con una clave segura
  - Configurar `ALLOWED_HOSTS` con tu dominio

## Comandos útiles de PostgreSQL

```bash
# Conectar a PostgreSQL
psql -U redeco_user -d redeco_db

# Listar todas las tablas
\dt

# Ver estructura de una tabla
\d nombre_tabla

# Salir de psql
\q
```
