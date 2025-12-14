"""
Vistas para gestión de clientes (CRUD completo).
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from ..models import Cliente


def clientes_list(request):
    """Lista de todos los clientes con filtros y ordenamiento."""
    clientes = Cliente.objects.all()
    
    # Capturar mensajes de sesión y limpiarlos
    create_success = request.session.pop('create_success', None)
    update_success = request.session.pop('update_success', None)
    delete_success = request.session.pop('delete_success', None)
    delete_error = request.session.pop('delete_error', None)
    
    # Filtros
    rfc_filter = request.GET.get('rfc', '').strip()
    tipo_filter = request.GET.get('tipo', '').strip()
    estado_filter = request.GET.get('estado', '').strip()
    cp_filter = request.GET.get('cp', '').strip()
    municipio_filter = request.GET.get('municipio', '').strip()
    
    if rfc_filter:
        clientes = clientes.filter(rfc__icontains=rfc_filter)
    if tipo_filter:
        clientes = clientes.filter(tipo_persona=int(tipo_filter))
    if estado_filter:
        clientes = clientes.filter(estado_id=int(estado_filter))
    if cp_filter:
        clientes = clientes.filter(codigo_postal__icontains=cp_filter)
    if municipio_filter:
        clientes = clientes.filter(municipio_id=int(municipio_filter))
    
    # Ordenamiento
    order_by = request.GET.get('order_by', '-id')  # Por defecto descendente por ID
    valid_orders = ['id', '-id', 'nombre', '-nombre', 'rfc', '-rfc']
    if order_by in valid_orders:
        clientes = clientes.order_by(order_by)
    else:
        clientes = clientes.order_by('-id')
    
    # Obtener listas únicas para los filtros
    estados_disponibles = Cliente.objects.exclude(estado_id__isnull=True).values('estado_id', 'estado_nombre').distinct().order_by('estado_nombre')
    municipios_disponibles = Cliente.objects.exclude(municipio_id__isnull=True).values('municipio_id', 'municipio_nombre').distinct().order_by('municipio_nombre')
    
    context = {
        'clientes': clientes,
        'create_success': create_success,
        'update_success': update_success,
        'delete_success': delete_success,
        'delete_error': delete_error,
        'rfc_filter': rfc_filter,
        'tipo_filter': tipo_filter,
        'estado_filter': estado_filter,
        'cp_filter': cp_filter,
        'municipio_filter': municipio_filter,
        'order_by': order_by,
        'estados_disponibles': estados_disponibles,
        'municipios_disponibles': municipios_disponibles,
    }
    return render(request, 'clientes_list.html', context)


@require_http_methods(['GET', 'POST'])
def clientes_create(request):
    """Crear un nuevo cliente."""
    from ..models import Estado
    
    token = request.session.get('redeco_token')
    error = None
    success = None
    form_data = {}
    
    # Cargar catálogos necesarios
    estados = [{'claveEdo': e.clave_edo, 'estado': e.estado} for e in Estado.objects.all()]
    
    if request.method == 'POST':
        # Recoger datos del formulario
        nombre = request.POST.get('nombre', '').strip()
        rfc = request.POST.get('rfc', '').strip().upper()
        tipo_persona = request.POST.get('tipo_persona', '').strip()
        estado_id = request.POST.get('estado_id', '').strip()
        codigo_postal = request.POST.get('codigo_postal', '').strip()
        municipio_id = request.POST.get('municipio_id', '').strip()
        colonia_id = request.POST.get('colonia_id', '').strip()
        localidad = request.POST.get('localidad', '').strip()
        localidad_nombre = request.POST.get('localidad_nombre', '').strip()
        sexo = request.POST.get('sexo', '').strip()
        edad = request.POST.get('edad', '').strip()
        
        # Nombres para mostrar
        estado_nombre = request.POST.get('estado_nombre', '').strip()
        municipio_nombre = request.POST.get('municipio_nombre', '').strip()
        colonia_nombre = request.POST.get('colonia_nombre', '').strip()
        
        # Guardar datos para repoblar formulario en caso de error
        form_data = {
            'nombre': nombre,
            'rfc': rfc,
            'tipo_persona': tipo_persona,
            'estado_id': estado_id,
            'codigo_postal': codigo_postal,
            'municipio_id': municipio_id,
            'colonia_id': colonia_id,
            'localidad': localidad,
            'localidad_nombre': localidad_nombre,
            'sexo': sexo,
            'edad': edad,
            'estado_nombre': estado_nombre,
            'municipio_nombre': municipio_nombre,
            'colonia_nombre': colonia_nombre,
        }
        
        # Validaciones
        if not all([nombre, rfc, tipo_persona, estado_id, codigo_postal]):
            error = 'Los campos marcados con * son obligatorios.'
        elif Cliente.objects.filter(rfc=rfc).exists():
            error = f'Ya existe un cliente con el RFC {rfc}.'
        else:
            # Validar formato de RFC según tipo de persona
            import re
            if int(tipo_persona) == 1:
                # Persona Física: 13 caracteres (4 letras + 6 números + 3 alfanuméricos)
                if len(rfc) != 13:
                    error = 'El RFC de Persona Física debe tener exactamente 13 caracteres.'
                elif not re.match(r'^[A-ZÑ&]{4}[0-9]{6}[A-Z0-9]{3}$', rfc):
                    error = 'Formato de RFC de Persona Física inválido. Debe ser: 4 letras + 6 números + 3 alfanuméricos.'
            elif int(tipo_persona) == 2:
                # Persona Moral: 12 caracteres (3 letras + 6 números + 3 alfanuméricos)
                if len(rfc) != 12:
                    error = 'El RFC de Persona Moral debe tener exactamente 12 caracteres.'
                elif not re.match(r'^[A-ZÑ&]{3}[0-9]{6}[A-Z0-9]{3}$', rfc):
                    error = 'Formato de RFC de Persona Moral inválido. Debe ser: 3 letras + 6 números + 3 alfanuméricos.'
        
        if not error:
            try:
                cliente = Cliente(
                    nombre=nombre,
                    rfc=rfc,
                    tipo_persona=int(tipo_persona),
                    estado_id=int(estado_id),
                    estado_nombre=estado_nombre,
                    codigo_postal=codigo_postal,
                    municipio_id=int(municipio_id) if municipio_id else None,
                    municipio_nombre=municipio_nombre,
                    colonia_id=int(colonia_id) if colonia_id else None,
                    colonia_nombre=colonia_nombre,
                    localidad=localidad,
                    localidad_nombre=localidad_nombre,
                    sexo=sexo if sexo else None,
                    edad=int(edad) if edad else None,
                )
                cliente.full_clean()  # Ejecutar validaciones del modelo
                cliente.save()
                request.session['create_success'] = f'Cliente {nombre} creado exitosamente.'
                return redirect('redeco_frontend:clientes_list')
            except Exception as e:
                error = f'Error al crear cliente: {str(e)}'
    
    context = {
        'error': error,
        'success': success,
        'estados': estados,
        'form': form_data,
    }
    return render(request, 'clientes_form.html', context)


@require_http_methods(['GET', 'POST'])
def clientes_edit(request, cliente_id):
    """Editar un cliente existente."""
    from ..models import Estado
    
    cliente = get_object_or_404(Cliente, id=cliente_id)
    token = request.session.get('redeco_token')
    error = None
    success = None
    
    # Cargar catálogos necesarios
    estados = [{'claveEdo': e.clave_edo, 'estado': e.estado} for e in Estado.objects.all()]
    
    if request.method == 'POST':
        # Recoger datos del formulario
        nombre = request.POST.get('nombre', '').strip()
        rfc = request.POST.get('rfc', '').strip().upper()
        tipo_persona = request.POST.get('tipo_persona', '').strip()
        estado_id = request.POST.get('estado_id', '').strip()
        codigo_postal = request.POST.get('codigo_postal', '').strip()
        municipio_id = request.POST.get('municipio_id', '').strip()
        colonia_id = request.POST.get('colonia_id', '').strip()
        localidad = request.POST.get('localidad', '').strip()
        localidad_nombre = request.POST.get('localidad_nombre', '').strip()
        sexo = request.POST.get('sexo', '').strip()
        edad = request.POST.get('edad', '').strip()
        
        # Nombres para mostrar
        estado_nombre = request.POST.get('estado_nombre', '').strip()
        municipio_nombre = request.POST.get('municipio_nombre', '').strip()
        colonia_nombre = request.POST.get('colonia_nombre', '').strip()
        
        # Validaciones
        if not all([nombre, rfc, tipo_persona, estado_id, codigo_postal]):
            error = 'Los campos marcados con * son obligatorios.'
        elif Cliente.objects.filter(rfc=rfc).exclude(id=cliente_id).exists():
            error = f'Ya existe otro cliente con el RFC {rfc}.'
        else:
            # Validar formato de RFC según tipo de persona
            import re
            if int(tipo_persona) == 1:
                # Persona Física: 13 caracteres (4 letras + 6 números + 3 alfanuméricos)
                if len(rfc) != 13:
                    error = 'El RFC de Persona Física debe tener exactamente 13 caracteres.'
                elif not re.match(r'^[A-ZÑ&]{4}[0-9]{6}[A-Z0-9]{3}$', rfc):
                    error = 'Formato de RFC de Persona Física inválido. Debe ser: 4 letras + 6 números + 3 alfanuméricos.'
            elif int(tipo_persona) == 2:
                # Persona Moral: 12 caracteres (3 letras + 6 números + 3 alfanuméricos)
                if len(rfc) != 12:
                    error = 'El RFC de Persona Moral debe tener exactamente 12 caracteres.'
                elif not re.match(r'^[A-ZÑ&]{3}[0-9]{6}[A-Z0-9]{3}$', rfc):
                    error = 'Formato de RFC de Persona Moral inválido. Debe ser: 3 letras + 6 números + 3 alfanuméricos.'
        
        if not error:
            try:
                cliente.nombre = nombre
                cliente.rfc = rfc
                cliente.tipo_persona = int(tipo_persona)
                cliente.estado_id = int(estado_id)
                cliente.estado_nombre = estado_nombre
                cliente.codigo_postal = codigo_postal
                cliente.municipio_id = int(municipio_id) if municipio_id else None
                cliente.municipio_nombre = municipio_nombre
                cliente.colonia_id = int(colonia_id) if colonia_id else None
                cliente.colonia_nombre = colonia_nombre
                cliente.localidad = localidad
                cliente.localidad_nombre = localidad_nombre
                cliente.sexo = sexo if sexo else None
                cliente.edad = int(edad) if edad else None
                
                cliente.full_clean()  # Ejecutar validaciones del modelo
                cliente.save()
                request.session['update_success'] = f'Cliente {nombre} actualizado exitosamente.'
                return redirect('redeco_frontend:clientes_list')
            except Exception as e:
                error = f'Error al actualizar cliente: {str(e)}'
    
    context = {
        'error': error,
        'success': success,
        'estados': estados,
        'cliente': cliente,
        'edit_mode': True,
    }
    return render(request, 'clientes_form.html', context)


@require_http_methods(['POST'])
def clientes_delete(request, cliente_id):
    """Eliminar un cliente."""
    cliente = get_object_or_404(Cliente, id=cliente_id)
    nombre = cliente.nombre
    try:
        cliente.delete()
        request.session['delete_success'] = f'Cliente {nombre} eliminado exitosamente.'
    except Exception as e:
        request.session['delete_error'] = f'Error al eliminar cliente: {str(e)}'
    
    return redirect('redeco_frontend:clientes_list')
