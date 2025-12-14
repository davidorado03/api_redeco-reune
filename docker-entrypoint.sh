#!/bin/bash

# Exit on error
set -e

echo "Waiting for PostgreSQL to be ready..."
while ! pg_isready -h db -p 5432 -U redeco_user > /dev/null 2>&1; do
    echo "PostgreSQL is unavailable - sleeping"
    sleep 1
done

echo "PostgreSQL is ready!"

# Run migrations
echo "Running database migrations..."
python manage.py migrate --noinput

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput

# Create superuser if it doesn't exist (optional, for admin access)
echo "Creating superuser if needed..."
python manage.py shell -c "
from django.contrib.auth import get_user_model;
User = get_user_model();
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123');
    print('Superuser created: admin/admin123');
else:
    print('Superuser already exists');
" || true

# Populate catalogs if needed
# Restaurar backup de base de datos si existe y la BD está vacía
if [ -f /app/database_backup.sql ]; then
    echo "Verificando si necesitamos restaurar el backup..."
    python manage.py shell -c "
from redeco_frontend.models import Estado;
if Estado.objects.count() == 0:
    print('Base de datos vacía. Restaurando backup...');
    import os;
    os.system('psql -U redeco_user -d redeco_db -h db < /app/database_backup.sql > /dev/null 2>&1');
    print('✅ Backup restaurado exitosamente!');
else:
    print('Base de datos ya contiene datos.');
" || true
fi

echo "Checking if catalogs need to be populated..."
python manage.py shell -c "
from redeco_frontend.models import Estado, MedioRecepcion, NivelAtencion, Producto, Causa;
if Estado.objects.count() == 0:
    print('Estados empty, will populate...');
    import sys;
    sys.exit(1);
" && echo "Catalogs already populated" || {
    echo "Populating base catalogs...";
    python manage.py populate_catalogs || true;
    python manage.py fetch_catalogs --medios --niveles --estados || true;
}

# Populate productos if needed
echo "Checking if productos need to be populated..."
python manage.py shell -c "
from redeco_frontend.models import Producto;
if Producto.objects.count() == 0:
    print('Productos empty, will populate...');
    import sys;
    sys.exit(1);
" && echo "Productos already populated" || {
    echo "Populating productos...";
    python manage.py populate_productos || true;
}

# Populate causas if needed (requires productos)
echo "Checking if causas need to be populated..."
python manage.py shell -c "
from redeco_frontend.models import Causa;
if Causa.objects.count() == 0:
    print('Causas empty, will populate...');
    import sys;
    sys.exit(1);
" && echo "Causas already populated" || {
    echo "Populating causas...";
    python manage.py populate_causas || true;
}

echo "Starting application..."
exec "$@"
