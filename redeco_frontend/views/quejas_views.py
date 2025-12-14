"""
Vistas para gestión de quejas (CRUD y envío a API REDECO).
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from .. import services


@require_http_methods(['GET'])
def quejas_list(request):
    """Lista de todas las quejas con filtros."""
    from ..models import Queja
    
    quejas = Queja.objects.select_related('cliente').all()
    
    # Mensajes de sesión
    send_success = request.session.pop('send_success', None)
    send_error = request.session.pop('send_error', None)
    delete_success = request.session.pop('delete_success', None)
    delete_error = request.session.pop('delete_error', None)
    payloads_enviados = request.session.pop('payloads_enviados', None)
    
    # Filtros
    folio_filter = request.GET.get('folio', '').strip()
    mes_filter = request.GET.get('mes', '').strip()
    enviado_filter = request.GET.get('enviado', '').strip()
    
    if folio_filter:
        quejas = quejas.filter(folio__icontains=folio_filter)
    if mes_filter:
        quejas = quejas.filter(num_mes=int(mes_filter))
    if enviado_filter:
        quejas = quejas.filter(sent_to_api=(enviado_filter == '1'))
    
    # Ordenamiento
    order_by = request.GET.get('order_by', '-created_at')
    valid_orders = ['folio', '-folio', 'created_at', '-created_at', 'num_mes', '-num_mes']
    if order_by in valid_orders:
        quejas = quejas.order_by(order_by)
    
    # Estadísticas
    total_quejas = quejas.count()
    quejas_enviadas = quejas.filter(sent_to_api=True).count()
    quejas_pendientes = quejas.filter(sent_to_api=False).count()
    
    context = {
        'quejas': quejas,
        'send_success': send_success,
        'send_error': send_error,
        'delete_success': delete_success,
        'delete_error': delete_error,
        'payloads_enviados': payloads_enviados,
        'folio_filter': folio_filter,
        'mes_filter': mes_filter,
        'enviado_filter': enviado_filter,
        'order_by': order_by,
        'total_quejas': total_quejas,
        'quejas_enviadas': quejas_enviadas,
        'quejas_pendientes': quejas_pendientes,
    }
    return render(request, 'quejas_list.html', context)


@require_http_methods(['GET'])
def queja_detail(request, folio):
    """Ver detalle de una queja específica."""
    from ..models import Queja, MedioRecepcion, NivelAtencion, Producto, Causa, Estado
    import json
    
    queja = get_object_or_404(Queja, folio=folio)
    
    # Mensajes de sesión
    send_success = request.session.pop('send_success', None)
    send_error = request.session.pop('send_error', None)
    
    # Obtener descripciones de catálogos
    medio = MedioRecepcion.objects.filter(medio_id=queja.medio_id).first()
    nivel = NivelAtencion.objects.filter(nivel_id=queja.nivel_id).first()
    producto = Producto.objects.filter(producto_id=queja.producto_id).first()
    causa = Causa.objects.filter(causa_id=queja.causa_id).first()
    estado = Estado.objects.filter(clave_edo=queja.estados_id).first()
    
    # Parsear respuesta de la API si existe
    api_response_data = None
    if queja.api_response:
        try:
            api_response_data = json.loads(queja.api_response)
        except:
            api_response_data = queja.api_response
    
    context = {
        'queja': queja,
        'medio': medio,
        'nivel': nivel,
        'producto': producto,
        'causa': causa,
        'estado': estado,
        'api_response_data': api_response_data,
        'send_success': send_success,
        'send_error': send_error,
    }
    return render(request, 'queja_detail.html', context)


@require_http_methods(['POST'])
def quejas_delete(request, folio):
    """Eliminar una queja."""
    from ..models import Queja
    
    queja = get_object_or_404(Queja, folio=folio)
    
    # No permitir eliminar si ya fue enviada
    if queja.sent_to_api:
        request.session['delete_error'] = f'No se puede eliminar la queja {folio} porque ya fue enviada a REDECO.'
    else:
        try:
            queja.delete()
            request.session['delete_success'] = f'Queja {folio} eliminada exitosamente.'
        except Exception as e:
            request.session['delete_error'] = f'Error al eliminar queja: {str(e)}'
    
    return redirect('redeco_frontend:quejas_list')


@require_http_methods(['POST'])
def quejas_batch_send(request):
    """Enviar quejas pendientes en lote a la API."""
    from ..models import Queja, EnvioQueja, DetalleEnvioQueja
    from django.utils import timezone
    import json
    
    token = request.session.get('redeco_token')
    if not token:
        request.session['send_error'] = 'Token no disponible.'
        return redirect('redeco_frontend:quejas_list')
    
    # Obtener quejas seleccionadas
    quejas_ids = request.POST.getlist('quejas_ids')
    if not quejas_ids:
        request.session['send_error'] = 'No se seleccionaron quejas para enviar.'
        return redirect('redeco_frontend:quejas_list')
    
    quejas = Queja.objects.filter(folio__in=quejas_ids, sent_to_api=False).select_related('cliente')
    
    if not quejas.exists():
        request.session['send_error'] = 'Las quejas seleccionadas ya fueron enviadas o no existen.'
        return redirect('redeco_frontend:quejas_list')
    
    # Crear registro de envío
    envio = EnvioQueja.objects.create(
        nombre_envio=EnvioQueja.generate_nombre_envio(),
        descripcion=f'Envío de {quejas.count()} queja(s)',
        total_quejas=quejas.count(),
        estado='EN_PROGRESO'
    )
    
    exitosas = 0
    fallidas = 0
    payloads_enviados = []  # Lista para almacenar todos los payloads
    
    # Obtener configuración de institución
    from ..models import ConfiguracionInstitucion
    config = ConfiguracionInstitucion.get_active()
    
    if not config:
        request.session['send_error'] = 'No hay configuración de institución. Configure primero desde el dashboard.'
        return redirect('redeco_frontend:quejas_list')
    
    # Enviar cada queja individualmente
    for queja in quejas:
        try:
            # Construir payload en formato REUNE (consultas)
            from datetime import datetime
            
            def _fmt_date(d):
                if not d:
                    return None
                if isinstance(d, str):
                    return d
                return d.strftime('%d/%m/%Y')
            
            payload = {
                'InstitucionClave': config.institucion_clave,
                'Sector': config.sector,
                'ConsultasTrim': queja.num_trimestre,
                'NumConsultas': queja.quejas_num,
                'ConsultasFolio': queja.folio,
                'ConsultasEstatusCon': 2,  # 2 = Concluido
                'ConsultasFecAten': _fmt_date(queja.created_at),
                'EstadosId': queja.estados_id,
                'ConsultasFecRecepcion': _fmt_date(queja.created_at),
                'MediosId': queja.medio_id,
                'Producto': queja.producto_id,
                'CausaId': queja.causa_id,
                'ConsultasCP': int(queja.cliente.codigo_postal) if queja.cliente and queja.cliente.codigo_postal.isdigit() else 0,
                'ConsultasMpioId': queja.cliente.municipio_id if queja.cliente and queja.cliente.municipio_id else 0,
                'ConsultasLocId': queja.localidad_id if queja.localidad_id else 0,
                'ConsultasColId': queja.cliente.colonia_id if queja.cliente and queja.cliente.colonia_id else 0,
                'ConsultascatnivelatenId': queja.nivel_id,
                'ConsultasPori': queja.pori,
            }
            
            # Agregar a la lista de payloads
            payloads_enviados.append(payload)
            
            # Enviar a API REUNE
            result = services.send_reune_consulta(token, payload)
            
            # Verificar errores
            errores = result.get('errores') or result.get('errors') or []
            
            if errores:
                # Falló
                error_msgs = []
                for err in errores:
                    if isinstance(err, dict):
                        error_msgs.append(err.get('mensaje') or err.get('message') or str(err))
                    else:
                        error_msgs.append(str(err))
                
                DetalleEnvioQueja.objects.create(
                    envio=envio,
                    queja=queja,
                    exitoso=False,
                    mensaje_error='; '.join(error_msgs)
                )
                fallidas += 1
            else:
                # Exitoso
                queja.sent_to_api = True
                queja.api_response = json.dumps(result, ensure_ascii=False)
                queja.save()
                
                DetalleEnvioQueja.objects.create(
                    envio=envio,
                    queja=queja,
                    exitoso=True
                )
                exitosas += 1
                
        except Exception as e:
            # Error inesperado
            DetalleEnvioQueja.objects.create(
                envio=envio,
                queja=queja,
                exitoso=False,
                mensaje_error=str(e)
            )
            fallidas += 1
    
    # Actualizar estadísticas del envío
    envio.quejas_exitosas = exitosas
    envio.quejas_fallidas = fallidas
    envio.estado = 'COMPLETADO' if fallidas == 0 else ('FALLIDO' if exitosas == 0 else 'COMPLETADO')
    envio.save()
    
    # Guardar los payloads en la sesión para mostrarlos
    request.session['payloads_enviados'] = json.dumps(payloads_enviados, ensure_ascii=False, indent=2)
    
    if exitosas > 0:
        request.session['send_success'] = f'Envío completado: {exitosas} queja(s) enviada(s) correctamente.'
    if fallidas > 0:
        request.session['send_error'] = f'{fallidas} queja(s) fallaron. Ver detalles en historial de envíos.'
    
    return redirect('redeco_frontend:quejas_list')


@require_http_methods(['POST'])
def queja_send_individual(request, folio):
    """Enviar una queja individual a la API de REDECO."""
    import json
    from datetime import datetime
    from ..models import Queja
    
    queja = get_object_or_404(Queja, folio=folio)
    token = request.session.get('redeco_token')
    
    if queja.sent_to_api:
        request.session['send_error'] = f'La queja {folio} ya fue enviada anteriormente.'
        return redirect('redeco_frontend:queja_detail', folio=folio)
    
    # Build payload for API
    def _fmt_date_from_datetime(dt):
        """Convert datetime to dd/mm/yyyy format."""
        if not dt:
            return None
        return dt.strftime('%d/%m/%Y')
    
    # Get cliente data
    cliente = queja.cliente
    if not cliente:
        request.session['send_error'] = 'La queja no tiene un cliente asociado.'
        return redirect('redeco_frontend:queja_detail', folio=folio)
    
    payload = {
        'QuejasNoTrim': queja.num_trimestre,
        'QuejasNum': queja.quejas_num,
        'QuejasFolio': queja.folio,
        'QuejasFecRecepcion': _fmt_date_from_datetime(queja.created_at),
        'MedioId': queja.medio_id,
        'NivelATId': queja.nivel_id,
        'product': queja.producto_id,
        'CausasId': queja.causa_id,
        'QuejasPORI': queja.pori,
        'QuejasEstatus': 2,  # Concluido por defecto para envíos
        'EstadosId': queja.estados_id,
        'QuejasCP': int(queja.codigo_postal) if queja.codigo_postal else 0,
        'QuejasTipoPersona': cliente.tipo_persona,
    }
    
    # Add optional fields
    if queja.municipio_id:
        payload['QuejasMunId'] = queja.municipio_id
    if queja.colonia_id:
        payload['QuejasColId'] = queja.colonia_id
    if queja.localidad_id:
        payload['QuejasLocId'] = queja.localidad_id
    if cliente.sexo:
        payload['QuejasSexo'] = cliente.sexo
    if cliente.edad:
        payload['QuejasEdad'] = cliente.edad
    
    try:
        result = services.create_queja(token, payload)
        
        # Update queja
        queja.sent_to_api = True
        queja.api_response = json.dumps(result, ensure_ascii=False)
        queja.save()
        
        # Check for errors in response
        errores = result.get('errores') or result.get('errors') or []
        if errores:
            error_msgs = []
            for err in errores:
                if isinstance(err, dict):
                    error_msgs.append(err.get('mensaje') or err.get('message') or str(err))
                else:
                    error_msgs.append(str(err))
            request.session['send_error'] = 'Errores al enviar: ' + '; '.join(error_msgs)
        else:
            request.session['send_success'] = f'Queja {folio} enviada exitosamente a REDECO.'
    except services.RedeCoAPIError as exc:
        request.session['send_error'] = f'Error al enviar queja: {str(exc)}'
    
    return redirect('redeco_frontend:queja_detail', folio=folio)
