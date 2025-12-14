"""
Vistas para integración con REUNE (Registro de Usuarios de Servicios Financieros).
"""
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from .. import services


@require_http_methods(['GET', 'POST'])
def reune_consultas(request):
    """Submit consultas to REUNE API (POST to /reune/consultas/general)."""
    import json
    from datetime import datetime
    
    token = request.session.get('redeco_token')
    result = None
    error = None
    form = {}
    
    # Load catalogs from database
    from ..models import MedioRecepcion, NivelAtencion, Estado
    
    medios = MedioRecepcion.objects.all()
    niveles = NivelAtencion.objects.all()
    estados = Estado.objects.all()
    
    if request.method == 'POST':
        if not token:
            error = 'Token no disponible. Genera un token desde la página principal.'
        else:
            # Capture form data
            form = {
                'institucion_clave': request.POST.get('institucion_clave', '').strip(),
                'sector': request.POST.get('sector', '').strip(),
                'consultas_trim': request.POST.get('consultas_trim', '').strip(),
                'num_consultas': request.POST.get('num_consultas', '').strip(),
                'consultas_folio': request.POST.get('consultas_folio', '').strip(),
                'consultas_estatus_con': request.POST.get('consultas_estatus_con', '').strip(),
                'consultas_fec_aten': request.POST.get('consultas_fec_aten', '').strip(),
                'consultas_fec_recepcion': request.POST.get('consultas_fec_recepcion', '').strip(),
                'consultas_pori': request.POST.get('consultas_pori', '').strip(),
                'medios_id': request.POST.get('medios_id', '').strip(),
                'consultas_cat_nivel_aten_id': request.POST.get('consultas_cat_nivel_aten_id', '').strip(),
                'producto': request.POST.get('producto', '').strip(),
                'causa_id': request.POST.get('causa_id', '').strip(),
                'estados_id': request.POST.get('estados_id', '').strip(),
                'consultas_cp': request.POST.get('consultas_cp', '').strip(),
                'consultas_mpio_id': request.POST.get('consultas_mpio_id', '').strip(),
                'consultas_loc_id': request.POST.get('consultas_loc_id', '').strip(),
                'consultas_col_id': request.POST.get('consultas_col_id', '').strip(),
            }
            
            # Validate required fields
            estatus = form.get('consultas_estatus_con', '')
            medio_id = form.get('medios_id', '')
            
            required_fields = [
                'institucion_clave', 'sector', 'consultas_trim', 'num_consultas',
                'consultas_folio', 'consultas_estatus_con', 'consultas_fec_recepcion',
                'consultas_pori', 'medios_id', 'producto', 'causa_id',
                'estados_id', 'consultas_mpio_id'
            ]
            
            # Fecha de atención y nivel requeridos solo si estatus = 2 (Concluido)
            if estatus == '2':
                required_fields.extend(['consultas_fec_aten', 'consultas_cat_nivel_aten_id'])
            
            # CP requerido para UNE (1), Sucursal (2), Oficina (4)
            if medio_id in ['1', '2', '4']:
                required_fields.append('consultas_cp')
            
            missing = [f for f in required_fields if not form.get(f)]
            if missing:
                error = f'Faltan campos requeridos: {", ".join(missing)}'
            else:
                try:
                    # Convert dates from YYYY-MM-DD to DD/MM/YYYY
                    fec_recepcion = datetime.strptime(form['consultas_fec_recepcion'], '%Y-%m-%d').strftime('%d/%m/%Y')
                    
                    # Build payload as array with single consulta
                    payload = [{
                        "InstitucionClave": form['institucion_clave'],
                        "Sector": form['sector'],
                        "ConsultasTrim": int(form['consultas_trim']),
                        "NumConsultas": 1,  # Siempre 1 según disposición
                        "ConsultasFolio": form['consultas_folio'],
                        "ConsultasEstatusCon": int(estatus),
                        "EstadosId": int(form['estados_id']),
                        "ConsultasFecRecepcion": fec_recepcion,
                        "MediosId": int(medio_id),
                        "Producto": form['producto'],
                        "CausaId": form['causa_id'],
                        "ConsultasMpioId": int(form['consultas_mpio_id']),
                        "ConsultasPori": form['consultas_pori']
                    }]
                    
                    # Agregar campos opcionales si están presentes
                    if form.get('consultas_fec_aten'):
                        fec_aten = datetime.strptime(form['consultas_fec_aten'], '%Y-%m-%d').strftime('%d/%m/%Y')
                        payload[0]["ConsultasFecAten"] = fec_aten
                    else:
                        payload[0]["ConsultasFecAten"] = None  # null sin comillas
                    
                    if form.get('consultas_cat_nivel_aten_id'):
                        payload[0]["ConsultascatnivelatenId"] = int(form['consultas_cat_nivel_aten_id'])
                    else:
                        payload[0]["ConsultascatnivelatenId"] = None  # null sin comillas
                    
                    if form.get('consultas_cp'):
                        payload[0]["ConsultasCP"] = int(form['consultas_cp'])
                    else:
                        payload[0]["ConsultasCP"] = None  # null sin comillas
                    
                    if form.get('consultas_loc_id'):
                        payload[0]["ConsultasLocId"] = int(form['consultas_loc_id'])
                    else:
                        payload[0]["ConsultasLocId"] = None  # null sin comillas
                    
                    if form.get('consultas_col_id'):
                        payload[0]["ConsultasColId"] = int(form['consultas_col_id'])
                    else:
                        payload[0]["ConsultasColId"] = None  # null sin comillas
                    
                    # Call REUNE API
                    result = services.post_reune_consultas_general(token, payload)
                    
                    # Clear form on success
                    if result and not error:
                        form = {}
                        
                except ValueError as e:
                    error = f'Error en formato de datos: {str(e)}'
                except services.RedeCoAPIError as exc:
                    error = str(exc)
    
    context = {
        'token': token,
        'result': result,
        'error': error,
        'form': form,
        'medios': medios,
        'niveles': niveles,
        'estados': estados,
    }
    return render(request, 'reune_consultas.html', context)


def reune_consultar_folios(request):
    """Consultar folios de consultas enviados a REUNE."""
    token = request.session.get('redeco_token')
    result = None
    error = None
    page = request.GET.get('page', '1')
    
    if not token:
        error = 'Token no disponible. Genera un token desde la página principal.'
    else:
        try:
            # Consultar total o página específica
            if page == 'total':
                result = services.get_reune_consultas_total(token)
            else:
                result = services.get_reune_consultas_page(token, page)
        except services.RedeCoAPIError as exc:
            error = str(exc)
    
    context = {
        'token': token,
        'result': result,
        'error': error,
        'page': page,
    }
    return render(request, 'reune_consultar_folios.html', context)


def reune_eliminar_folio(request):
    """Eliminar un folio de consulta específico de REUNE."""
    token = request.session.get('redeco_token')
    result = None
    error = None
    folio = ''
    
    if request.method == 'POST':
        if not token:
            error = 'Token no disponible. Genera un token desde la página principal.'
        else:
            folio = request.POST.get('folio', '').strip()
            
            if not folio:
                error = 'Debe ingresar un número de folio.'
            else:
                try:
                    result = services.delete_reune_consulta_folio(token, folio)
                    if result and not error:
                        folio = ''  # Clear on success
                except services.RedeCoAPIError as exc:
                    error = str(exc)
    
    context = {
        'token': token,
        'result': result,
        'error': error,
        'folio': folio,
    }
    return render(request, 'reune_eliminar_folio.html', context)
