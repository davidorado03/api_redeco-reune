"""
Vistas para historial de envíos de quejas.
"""
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_http_methods


@require_http_methods(['GET'])
def envios_list(request):
    """Lista de envíos de quejas realizados."""
    from ..models import EnvioQueja
    
    envios = EnvioQueja.objects.all().order_by('-fecha_envio')
    
    context = {
        'envios': envios,
    }
    return render(request, 'envios_list.html', context)


@require_http_methods(['GET'])
def envio_detail(request, envio_id):
    """Ver detalle de un envío de quejas."""
    from ..models import EnvioQueja
    
    envio = get_object_or_404(EnvioQueja, id=envio_id)
    detalles = envio.detalles.select_related('queja').all()
    
    context = {
        'envio': envio,
        'detalles': detalles,
    }
    return render(request, 'envio_detail.html', context)
