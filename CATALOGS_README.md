# Gestión de Catálogos REDECO

## Comando fetch_catalogs

Este comando permite poblar la base de datos con los catálogos oficiales desde las APIs de REDECO, REUNE y SEPOMEX.

### Uso Básico

```bash
# Poblar todos los catálogos públicos
python manage.py fetch_catalogs --medios --niveles --estados

# Poblar un catálogo específico
python manage.py fetch_catalogs --medios
python manage.py fetch_catalogs --niveles
python manage.py fetch_catalogs --estados
```

### Catálogos Disponibles

#### Catálogos Públicos (no requieren autenticación)

1. **Medios de Recepción** (`--medios`)
   - Endpoint: `catalogos/medio-recepcion`
   - 10 medios disponibles (Correo, Internet, Sucursales, Teléfono, UNE, etc.)

2. **Niveles de Atención** (`--niveles`)
   - Endpoint: `catalogos/niveles-atencion`
   - 4 niveles disponibles (UNE, Sucursal, Centro Telefónico, Vía Electrónica)

3. **Estados** (`--estados`)
   - Endpoint: `sepomex/estados/`
   - 32 estados de la república mexicana

#### Catálogos Protegidos (requieren autenticación)

4. **Productos** (`--productos`)
   - Endpoint: `catalogos/products-list`
   - Requiere token de autenticación

5. **Causas** (`--causas`)
   - Endpoint: `catalogos/causas-list?product={id}`
   - Requiere token de autenticación
   - Obtiene causas asociadas a cada producto

### Uso con Autenticación

Para poblar productos y causas:

```bash
# Opción 1: Pasar credenciales como argumentos
python manage.py fetch_catalogs --productos --causas \
  --username "TU_USUARIO" \
  --password "TU_PASSWORD"

# Opción 2: Usar variables de entorno
export REDECO_USERNAME="TU_USUARIO"
export REDECO_PASSWORD="TU_PASSWORD"
python manage.py fetch_catalogs --productos --causas

# Poblar todo (públicos + protegidos)
python manage.py fetch_catalogs --all \
  --username "TU_USUARIO" \
  --password "TU_PASSWORD"
```

### Ventajas de usar la Base de Datos

1. **Rendimiento**: Los catálogos se cargan desde la BD local en lugar de hacer llamadas a la API cada vez
2. **Disponibilidad**: Funciona aunque la API esté temporalmente no disponible
3. **Consistencia**: Datos uniformes en toda la aplicación
4. **Búsquedas**: Puedes hacer búsquedas y filtros SQL eficientes
5. **Relaciones**: Los catálogos pueden relacionarse con otros modelos (ej: Cliente → Estado)

### Actualización de Catálogos

Los catálogos rara vez cambian, pero puedes actualizarlos ejecutando el comando nuevamente:

```bash
# Actualizar todos los catálogos públicos
python manage.py fetch_catalogs --medios --niveles --estados

# El comando usa update_or_create, así que:
# - Crea nuevos registros si no existen
# - Actualiza registros existentes con nuevos datos
```

### Verificación

Puedes verificar los datos en el admin de Django:

```bash
# Crear un superusuario si no tienes uno
python manage.py createsuperuser

# Ejecutar servidor
python manage.py runserver

# Ir a http://localhost:8000/admin/
# Navegar a: redeco_frontend → Estados/Medios/Niveles/Productos/Causas
```

### Estructura de Datos

#### Estado
- `clave_edo` (PK): ID del estado (1-32)
- `estado`: Nombre del estado

#### MedioRecepcion
- `medio_id` (PK): ID del medio
- `medio_dsc`: Descripción del medio

#### NivelAtencion
- `nivel_id` (PK): ID del nivel
- `nivel_dsc`: Descripción del nivel

#### Producto
- `producto_id` (PK): Código del producto (max 12 caracteres)
- `producto_dsc`: Descripción del producto (max 500 caracteres)

#### Causa
- `causa_id` (PK): Código de la causa (max 4 caracteres)
- `causa_dsc`: Descripción de la causa (max 500 caracteres)

### Troubleshooting

**Error: "Authentication failed"**
- Verifica tus credenciales
- Asegúrate de que la API esté disponible
- Revisa que el endpoint de autenticación funcione

**Error: "No {catalog} found in response"**
- La estructura de la respuesta de la API puede haber cambiado
- Revisa el código del comando en `redeco_frontend/management/commands/fetch_catalogs.py`
- Ajusta las claves de búsqueda si es necesario

**Catálogos vacíos después de ejecutar**
- Verifica la conexión a internet
- Revisa que las URLs de las APIs sean correctas en `settings.py`
- Ejecuta con `--verbosity 2` para más detalles:
  ```bash
  python manage.py fetch_catalogs --medios --verbosity 2
  ```

### Próximos Pasos

- Los catálogos de **CodigoPostal**, **Municipio** y **Colonia** aún se consultan directamente de SEPOMEX
- Estos catálogos son muy grandes y dinámicos, por lo que se recomienda mantener la consulta directa
- Si necesitas poblarlos, se puede agregar lógica incremental por estado o CP
