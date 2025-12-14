"""
Vista de creación de quejas con formulario completo.
"""
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from .auth_views import require_token
from .. import services
from ..models import Cliente


@require_http_methods(['GET', 'POST'])
@require_token
def create_queja(request):
    """Create a queja using a friendly form.

    GET: fetch small public catalogs (medios, niveles, estados) to populate selects.
    POST: validate form fields, build the payload expected by the REDECO API and
    call services.create_queja(token, payload).
    """
    import json
    from datetime import datetime

    error = None
    success = None
    payload_sent = None
    form = {}
    
    # Calculate current month and trimester automatically
    current_month = datetime.now().month
    current_trimester = (current_month - 1) // 3 + 1  # 1-4

    # Load catalogs from database
    from ..models import MedioRecepcion, NivelAtencion, Estado, Producto
    
    # Format data for template compatibility
    medios = [{'medioId': m.medio_id, 'medioDsc': m.medio_dsc} for m in MedioRecepcion.objects.all()]
    niveles = [{'nivelDeAtencionId': n.nivel_id, 'nivelDeAtencionDsc': n.nivel_dsc} for n in NivelAtencion.objects.all()]
    estados = Estado.objects.all()
    clientes = Cliente.objects.all().order_by('nombre')
    
    token = request.session.get('redeco_token')

    # Productos catalog from database
    productos_db = Producto.objects.all()
    
    # Normalize productos structure for template
    if productos_db.exists():
        # Convert DB objects to dict with consistent keys
        productos = [
            {
                'productId': p.producto_id,
                'product': p.producto_dsc,
            }
            for p in productos_db
        ]
    elif token:
        # If productos is empty in DB and we have a token, try to fetch from API
        try:
            prod_resp = services.call_protected_endpoint('catalogos/products-list', token)
            productos_list = []
            if isinstance(prod_resp, dict):
                for key in ('products', 'productos', 'productsList', 'listaProductos'):
                    val = prod_resp.get(key)
                    if isinstance(val, list) and val:
                        productos_list = val
                        break
                if not productos_list and isinstance(prod_resp.get('data'), dict):
                    nested = prod_resp.get('data')
                    for key in ('products', 'productos', 'productsList', 'listaProductos'):
                        val = nested.get(key)
                        if isinstance(val, list) and val:
                            productos_list = val
                            break
                if not productos_list and isinstance(prod_resp.get('data'), list):
                    productos_list = prod_resp.get('data')
            elif isinstance(prod_resp, list):
                productos_list = prod_resp
            
            # Normalize API response structure
            if isinstance(productos_list, list):
                productos = []
                for p in productos_list:
                    if isinstance(p, dict):
                        # Normalize keys
                        productos.append({
                            'productId': p.get('productId') or p.get('producto_id') or p.get('id'),
                            'product': p.get('product') or p.get('producto_dsc') or p.get('descripcion') or p.get('nombre'),
                        })
                    else:
                        # Skip malformed items
                        continue
            else:
                productos = []
        except services.RedeCoAPIError:
            productos = []
        except Exception as e:
            print(f"Error fetching products from API: {e}")
            productos = []
    else:
        productos = []

    if request.method == 'POST':
        # Collect all form fields per REDECO spec
        no_trim = (request.POST.get('no_trim') or '').strip()
        quejas_num = (request.POST.get('quejas_num') or '1').strip()
        
        # Generate folio automatically based on current year/month
        from ..models import Queja
        now = datetime.now()
        folio = Queja.generate_folio(now.year, now.month)
        
        fecha_recepcion = (request.POST.get('fecha_recepcion') or '').strip()
        medio_id = (request.POST.get('medio_id') or '').strip()
        nivel_id = (request.POST.get('nivel_id') or '').strip()
        producto = (request.POST.get('producto') or '').strip()
        causas_id = (request.POST.get('causas_id') or '').strip()
        pori = (request.POST.get('pori') or '').strip().upper()
        estatus = (request.POST.get('estatus') or '').strip()
        
        # Datos del cliente - DEBE venir del catálogo obligatoriamente
        cliente_id = (request.POST.get('cliente_id') or '').strip()
        if not cliente_id:
            error = 'Debe seleccionar un cliente del catálogo. Si el cliente no existe, créelo primero.'
        else:
            try:
                cliente = Cliente.objects.get(id=cliente_id)
                estado_id = str(cliente.estado_id)
                municipio = str(cliente.municipio_id) if cliente.municipio_id else ''
                colonia = str(cliente.colonia_id) if cliente.colonia_id else ''
                cp = cliente.codigo_postal
                localidad = cliente.localidad or ''
                tipo_persona = str(cliente.tipo_persona)
                sexo = cliente.sexo or ''
                edad = str(cliente.edad) if cliente.edad else ''
            except Cliente.DoesNotExist:
                error = 'El cliente seleccionado no existe. Por favor, seleccione un cliente válido.'
                estado_id = ''
                municipio = ''
                colonia = ''
                cp = ''
                localidad = ''
                tipo_persona = ''
                sexo = ''
                edad = ''
        
        fecha_resolucion = (request.POST.get('fecha_resolucion') or '').strip()
        fecha_notificacion = (request.POST.get('fecha_notificacion') or '').strip()
        respuesta = (request.POST.get('respuesta') or '').strip()
        num_penal = (request.POST.get('num_penal') or '').strip()
        penalizacion_id = (request.POST.get('penalizacion_id') or '').strip()

        # Preserve submitted values to re-render the form after errors
        form = {
            'no_trim': no_trim,
            'quejas_num': quejas_num,
            'folio': folio,
            'fecha_recepcion': fecha_recepcion,
            'medio_id': medio_id,
            'nivel_id': nivel_id,
            'producto': producto,
            'causas_id': causas_id,
            'pori': pori,
            'estatus': estatus,
            'cliente_id': cliente_id,
            'estado_id': estado_id,
            'municipio': municipio,
            'localidad': localidad,
            'colonia': colonia,
            'cp': cp,
            'tipo_persona': tipo_persona,
            'sexo': sexo,
            'edad': edad,
            'fecha_resolucion': fecha_resolucion,
            'fecha_notificacion': fecha_notificacion,
            'respuesta': respuesta,
            'num_penal': num_penal,
            'penalizacion_id': penalizacion_id,
        }

        # Enhanced validation per REDECO requirements
        if error:
            # Ya hay un error (cliente no seleccionado o no válido)
            pass
        elif not all([no_trim, folio, fecha_recepcion, medio_id, nivel_id, producto, causas_id, pori, estatus, estado_id, municipio, colonia, cp, tipo_persona]):
            error = 'Todos los campos marcados como requeridos deben ser completados.'
        elif pori not in ['SI', 'NO']:
            error = 'PORI debe ser "SI" o "NO" (mayúsculas).'
        elif estatus not in ['1', '2']:
            error = 'Estado debe ser 1 (Pendiente) o 2 (Concluido).'
        elif not token:
            error = 'Token no disponible. Genera un token desde la página principal.'
        else:
            # helper to convert html date (YYYY-MM-DD) to dd/mm/yyyy as used in API
            def _fmt_date(d):
                if not d:
                    return None
                try:
                    # Accept YYYY-MM-DD or already dd/mm/yyyy
                    if '-' in d:
                        dt = datetime.strptime(d, '%Y-%m-%d')
                        return dt.strftime('%d/%m/%Y')
                    # try parsing dd/mm/yyyy
                    dt = datetime.strptime(d, '%d/%m/%Y')
                    return dt.strftime('%d/%m/%Y')
                except Exception:
                    return d

            payload = {
                'QuejasNoTrim': int(no_trim),
                'QuejasNum': int(quejas_num) if quejas_num.isdigit() else 1,
                'QuejasFolio': folio,
                'QuejasFecRecepcion': _fmt_date(fecha_recepcion),
                'MedioId': int(medio_id) if medio_id.isdigit() else medio_id,
                'NivelATId': int(nivel_id) if nivel_id.isdigit() else nivel_id,
                'product': producto,
                'CausasId': str(causas_id),  # Mantener como string
                'QuejasPORI': pori,
                'QuejasEstatus': int(estatus) if estatus.isdigit() else estatus,
                'EstadosId': int(estado_id) if estado_id.isdigit() else estado_id,
                'QuejasMunId': int(municipio) if municipio.isdigit() else municipio,  # Debe ser numérico
                'QuejasColId': int(colonia) if colonia.isdigit() else colonia,  # Debe ser numérico
                'QuejasCP': int(cp) if cp.isdigit() else cp,  # Debe ser numérico
                'QuejasTipoPersona': int(tipo_persona) if tipo_persona.isdigit() else tipo_persona,
            }
            
            # Campos opcionales - solo agregar si tienen valor
            if localidad and localidad.isdigit():
                payload['QuejasLocId'] = int(localidad)
            if sexo:
                payload['QuejasSexo'] = sexo
            if edad and edad.isdigit():
                payload['QuejasEdad'] = int(edad)
            if fecha_resolucion:
                payload['QuejasFecResolucion'] = _fmt_date(fecha_resolucion)
            if fecha_notificacion:
                payload['QuejasFecNotificacion'] = _fmt_date(fecha_notificacion)
            if respuesta and respuesta.isdigit():
                payload['QuejasRespuesta'] = int(respuesta)
            if num_penal and num_penal.isdigit() and int(num_penal) > 0:
                payload['QuejasNumPenal'] = int(num_penal)
            if penalizacion_id and penalizacion_id.isdigit():
                payload['PenalizacionId'] = int(penalizacion_id)

            try:
                # Determine action from submit button
                action = request.POST.get('action', 'save')  # 'save' or 'save_and_send'
                
                # Save queja to database before sending to API (if needed)
                from ..models import Queja
                queja_obj = Queja.objects.create(
                    folio=folio,
                    quejas_denominacion=cliente.nombre,
                    quejas_sector='',  # Auto-populated from ConfiguracionInstitucion via save()
                    quejas_num=int(quejas_num) if quejas_num.isdigit() else 1,
                    quejas_folio_atencion='',
                    medio_id=int(medio_id) if medio_id.isdigit() else 0,
                    nivel_id=int(nivel_id) if nivel_id.isdigit() else 0,
                    producto_id=producto,
                    causa_id=causas_id,
                    cliente=cliente,
                    num_trimestre=int(no_trim),
                    num_mes=current_month,
                    pori=pori,
                    estados_id=int(estado_id) if estado_id.isdigit() else 0,
                    codigo_postal=cp,
                    municipio_id=int(municipio) if municipio and municipio.isdigit() else None,
                    colonia_id=int(colonia) if colonia and colonia.isdigit() else None,
                    localidad_id=int(localidad) if localidad and localidad.isdigit() else None,
                )
                
                # Only send to API if action is 'save_and_send'
                if action == 'save_and_send':
                    result = services.create_queja(token, payload)
                    
                    # Update queja with API response
                    queja_obj.sent_to_api = True
                    queja_obj.api_response = json.dumps(result, ensure_ascii=False)
                    queja_obj.save()
                    
                    # La API devuelve dos arreglos: uno de éxitos y otro de errores
                    # Verificar si hay errores en la respuesta
                    errores = result.get('errores') or result.get('errors') or []
                    exitos = result.get('agregados') or result.get('success') or result.get('data') or []
                    
                    if errores:
                        # Si hay errores, mostrarlos
                        error_msgs = []
                        for err in errores:
                            if isinstance(err, dict):
                                error_msgs.append(err.get('mensaje') or err.get('message') or str(err))
                            else:
                                error_msgs.append(str(err))
                        error = 'Errores al enviar queja: ' + '; '.join(error_msgs)
                    else:
                        # Guardado y enviado exitosamente, redirigir a lista de quejas
                        request.session['send_success'] = f'Queja {folio} creada y enviada correctamente a REDECO.'
                        return redirect('redeco_frontend:quejas_list')
                    
                    payload_sent = json.dumps({
                        'FOLIO_GENERADO': folio,
                        'PAYLOAD_ENVIADO': payload,
                        'RESPUESTA_API': result
                    }, ensure_ascii=False, indent=2)
                else:
                    # Just saved, not sent - redirigir a lista de quejas
                    request.session['send_success'] = f'Queja {folio} guardada exitosamente. Puede enviarla más tarde desde el catálogo de quejas.'
                    return redirect('redeco_frontend:quejas_list')
                    
            except services.RedeCoAPIError as exc:
                error = str(exc)
                payload_sent = json.dumps(payload, ensure_ascii=False, indent=2)

    context = {
        'error': error,
        'success': success,
        'medios': medios,
        'niveles': niveles,
        'estados': estados,
        'productos': productos,
        'clientes': clientes,
        'payload_text': payload_sent,
        'current_month': current_month,
        'current_trimester': current_trimester,
        'form': form,
    }

    return render(request, 'create_queja.html', context)
