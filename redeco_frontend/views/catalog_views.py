"""
Vistas para catálogos de REDECO.
"""
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from .. import services


def get_auto_token():
    """Get token automatically from session, database, or generate new one."""
    from ..models import APIToken
    
    # Try to get existing token from database
    try:
        api_token = APIToken.objects.filter(username='UCISA').first()
        if api_token:
            return api_token.token
    except Exception:
        pass
    
    # If no token in DB, try to generate one with default credentials
    try:
        token = services.get_token('UCISA', 'Ucisa.condusef.api_24')
        # Save to database for future use
        try:
            APIToken.objects.update_or_create(
                username='UCISA',
                defaults={'token': token}
            )
        except Exception:
            pass
        return token
    except Exception:
        return None


def catalogs_medios(request):
    """Display medios de recepción catalog from database."""
    from ..models import MedioRecepcion
    
    data = None
    error = None

    try:
        # Get from database instead of API
        medios_list = [
            {
                'medioId': medio.medio_id,
                'medioDsc': medio.medio_dsc
            }
            for medio in MedioRecepcion.objects.all()
        ]
        data = {'medio': medios_list}
    except Exception as exc:
        error = f"Error al cargar catálogo desde la base de datos: {str(exc)}"

    context = {
        'data': data,
        'error': error,
        'catalog_name': 'Medios de Recepción',
    }
    return render(request, 'catalogs_medios.html', context)


@require_http_methods(['GET'])
def catalogs_niveles_atencion(request):
    """Display niveles de atención catalog from database."""
    from ..models import NivelAtencion
    
    data = None
    error = None

    try:
        # Get from database instead of API
        niveles_list = [
            {
                'nivelDeAtencionId': nivel.nivel_id,
                'nivelDeAtencionDsc': nivel.nivel_dsc
            }
            for nivel in NivelAtencion.objects.all()
        ]
        data = {'nivelesDeAtencion': niveles_list}
    except Exception as exc:
        error = f"Error al cargar catálogo desde la base de datos: {str(exc)}"

    context = {
        'data': data,
        'error': error,
        'catalog_name': 'Niveles de Atención',
    }
    return render(request, 'catalogs_niveles_atencion.html', context)


@require_http_methods(['GET'])
def catalogs_estados(request):
    """Display estados catalog from database."""
    from ..models import Estado
    
    data = None
    error = None

    try:
        # Get from database instead of API
        estados_list = [
            {
                'claveEdo': estado.clave_edo,
                'estado': estado.estado
            }
            for estado in Estado.objects.all()
        ]
        data = {'estados': estados_list}
    except Exception as exc:
        error = f"Error al cargar catálogo desde la base de datos: {str(exc)}"

    context = {
        'data': data,
        'error': error,
        'catalog_name': 'Estados',
    }
    return render(request, 'catalogs_estados.html', context)


@require_http_methods(['GET'])
def catalogs_codigos_postales(request):
    """Fetch and display códigos postales catalog (public endpoint, requires estado_id parameter)."""
    from ..models import Estado
    
    data = None
    error = None
    selected_estado_id = request.GET.get('estado_id')

    # Load estados from database
    estados = [{'claveEdo': e.clave_edo, 'estado': e.estado} for e in Estado.objects.all()]

    # If an estado_id is selected, fetch the postal codes for that state
    if selected_estado_id:
        try:
            response = services.call_public_endpoint(
                'sepomex/codigos-postales/',
                params={'estado_id': selected_estado_id}
            )
            data = response
        except services.RedeCoAPIError as exc:
            error = str(exc)

    context = {
        'data': data,
        'error': error,
        'estados': estados,
        'selected_estado_id': selected_estado_id,
        'catalog_name': 'Códigos Postales',
    }
    return render(request, 'catalogs_codigos_postales.html', context)


@require_http_methods(['GET'])
def catalogs_municipios(request):
    """Fetch and display municipios catalog (public endpoint, requires estado_id and cp parameters)."""
    from ..models import Estado, Municipio
    
    data = None
    error = None
    using_local = False
    selected_estado_id = request.GET.get('estado_id')
    codigo_postal = request.GET.get('cp')

    # Load estados from database
    estados = [{'claveEdo': e.clave_edo, 'estado': e.estado} for e in Estado.objects.all()]

    # If both estado_id and cp are provided, fetch the municipios
    if selected_estado_id and codigo_postal:
        try:
            response = services.call_public_endpoint(
                'sepomex/municipios/',
                params={'estado_id': selected_estado_id, 'cp': codigo_postal}
            )
            data = response
        except services.RedeCoAPIError as exc:
            error = str(exc)
            # Fallback to local database
            try:
                estado = Estado.objects.get(clave_edo=selected_estado_id)
                municipios_local = Municipio.objects.filter(estado=estado, cp=codigo_postal)
                if municipios_local.exists():
                    data = {
                        'municipios': [
                            {
                                'municipioId': m.municipio_id,
                                'municipio': m.municipio_nombre,
                                'estado': m.estado.estado,
                                'cp': m.cp
                            } for m in municipios_local
                        ]
                    }
                    using_local = True
                    error = f"{error} - Usando datos locales como respaldo"
            except Estado.DoesNotExist:
                pass

    context = {
        'data': data,
        'error': error,
        'using_local': using_local,
        'estados': estados,
        'selected_estado_id': selected_estado_id,
        'codigo_postal': codigo_postal,
        'catalog_name': 'Municipios',
    }
    return render(request, 'catalogs_municipios.html', context)


@require_http_methods(['GET'])
def catalogs_colonias(request):
    """Fetch and display colonias catalog (public endpoint, requires cp parameter)."""
    from ..models import Colonia
    
    data = None
    error = None
    using_local = False
    codigo_postal = request.GET.get('cp')

    # If cp is provided, fetch the colonias
    if codigo_postal:
        try:
            response = services.call_public_endpoint(
                'sepomex/colonias/',
                params={'cp': codigo_postal}
            )
            data = response
        except services.RedeCoAPIError as exc:
            error = str(exc)
            # Fallback to local database
            colonias_local = Colonia.objects.filter(cp=codigo_postal).select_related('municipio', 'municipio__estado')
            if colonias_local.exists():
                data = {
                    'colonias': [
                        {
                            'coloniaId': c.colonia_id,
                            'colonia': c.colonia_nombre,
                            'cp': c.cp,
                            'municipioId': c.municipio.municipio_id if c.municipio else None,
                            'municipio': c.municipio.municipio_nombre if c.municipio else '',
                            'tipoLocalidadId': c.tipo_localidad_id,
                            'tipoLocalidad': c.tipo_localidad
                        } for c in colonias_local
                    ]
                }
                using_local = True
                error = f"{error} - Usando datos locales como respaldo"

    context = {
        'data': data,
        'error': error,
        'using_local': using_local,
        'codigo_postal': codigo_postal,
        'catalog_name': 'Colonias',
    }
    return render(request, 'catalogs_colonias.html', context)


@require_http_methods(['GET'])
def catalogs_productos(request):
    """Fetch and display productos catalog (uses auto token or database)."""
    from ..models import Producto
    
    data = None
    error = None
    raw_response = None
    
    # Try to load from database first
    productos_db = Producto.objects.all()
    if productos_db.exists():
        productos = [
            {
                'productoId': p.producto_id,
                'productoDsc': p.producto_dsc
            }
            for p in productos_db
        ]
        data = {'products': productos}
    else:
        # If not in database, try to fetch from API with auto token
        token = request.session.get('redeco_token') or get_auto_token()
        
        if token:
            try:
                response = services.call_protected_endpoint(
                    'catalogos/products-list',
                    token
                )
                # Normalizar respuesta de productos
                productos = []
                if isinstance(response, dict):
                    for key in ('products', 'productos', 'productsList', 'listaProductos'):
                        val = response.get(key)
                        if isinstance(val, list) and val:
                            productos = val
                            break
                    if not productos and isinstance(response.get('data'), dict):
                        nested = response.get('data')
                        for key in ('products', 'productos', 'productsList', 'listaProductos'):
                            val = nested.get(key)
                            if isinstance(val, list) and val:
                                productos = val
                                break
                    if not productos and isinstance(response.get('data'), list):
                        productos = response.get('data')
                elif isinstance(response, list):
                    productos = response
                productos = productos or []
                data = {'products': productos} if productos else response
                import json
                raw_response = json.dumps(response, indent=2, ensure_ascii=False)
            except services.RedeCoAPIError as exc:
                error = str(exc)
        else:
            error = 'No se pudo obtener token automáticamente. El catálogo está vacío en la base de datos.'

    context = {
        'data': data,
        'error': error,
        'raw_response': raw_response,
        'catalog_name': 'Productos',
    }
    return render(request, 'catalogs_productos.html', context)


@require_http_methods(['GET'])
def catalogs_causas(request):
    """Fetch and display causas catalog (uses auto token or database)."""
    from ..models import Causa, Producto
    
    token = request.session.get('redeco_token') or get_auto_token()
    product = request.GET.get('product', '')  # Get from query param, no default
    data = None
    error = None
    productos = []

    if not token:
        error = 'Token no disponible. Genera un token desde la página principal.'
    else:
        # Load productos list for the dropdown
        try:
            response = services.call_protected_endpoint(
                'catalogos/products-list',
                token
            )
            if isinstance(response, dict):
                for key in ('products', 'productos', 'productsList', 'listaProductos'):
                    val = response.get(key)
                    if isinstance(val, list) and val:
                        productos = val
                        break
                if not productos and isinstance(response.get('data'), dict):
                    nested = response.get('data')
                    for key in ('products', 'productos', 'productsList', 'listaProductos'):
                        val = nested.get(key)
                        if isinstance(val, list) and val:
                            productos = val
                            break
                if not productos and isinstance(response.get('data'), list):
                    productos = response.get('data')
            elif isinstance(response, list):
                productos = response
            productos = productos or []
        except services.RedeCoAPIError:
            pass  # productos remains empty list
        
    if product:  # Only call API if product is provided
        try:
            response = services.call_protected_endpoint(
                'catalogos/causas-list/',
                token,
                params={'product': product}
            )
            causas = []
            if isinstance(response, dict):
                for key in ('causas', 'causasList', 'listaCausas'):
                    val = response.get(key)
                    if isinstance(val, list) and val:
                        causas = val
                        break
                if not causas and isinstance(response.get('data'), dict):
                    nested = response.get('data')
                    for key in ('causas', 'causasList', 'listaCausas'):
                        val = nested.get(key)
                        if isinstance(val, list) and val:
                            causas = val
                            break
                if not causas and isinstance(response.get('data'), list):
                    causas = response.get('data')
            elif isinstance(response, list):
                causas = response
            causas = causas or []
            data = {'causas': causas} if causas else response
        except services.RedeCoAPIError as exc:
            error = str(exc)

    # If AJAX request, return JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        if error:
            return JsonResponse({'error': error}, status=400)
        return JsonResponse(data if data else {'causas': []})

    # Otherwise render HTML template
    context = {
        'token': token,
        'productos': productos,
        'product': product,
        'data': data,
        'error': error,
    }
    return render(request, 'catalogs_causas.html', context)
