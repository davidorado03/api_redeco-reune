"""
Vistas de autenticación y dashboard principal.
"""
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from functools import wraps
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


def require_token(view_func):
    """Decorator to require a saved redeco_token in session.

    If token not present, redirect to index with a message.
    """
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        token = request.session.get('redeco_token')
        if not token:
            request.session['login_required_message'] = (
                'Debes generar un token antes de acceder a esta página.'
            )
            return redirect('redeco_frontend:index')
        return view_func(request, *args, **kwargs)

    return _wrapped


@require_http_methods(['GET', 'POST'])
def index(request):
    """Dashboard page with token generation and institution configuration."""
    from ..models import ConfiguracionInstitucion
    
    example = {
        'username': 'UCISA',
        'password': 'Ucisa.condusef.api_24',
    }
    
    # Handle token generation on POST
    if request.method == 'POST':
        # Check if it's a token generation or config update
        action = request.POST.get('action', 'token')
        
        if action == 'config':
            # Update institution configuration
            institucion_clave = request.POST.get('institucion_clave', '').strip()
            sector = request.POST.get('sector', '').strip()
            
            if not institucion_clave or not sector:
                request.session['error'] = 'Institución Clave y Sector son obligatorios.'
            else:
                try:
                    # Deactivate all previous configs
                    ConfiguracionInstitucion.objects.all().update(activo=False)
                    # Create or update active config
                    config, created = ConfiguracionInstitucion.objects.update_or_create(
                        institucion_clave=institucion_clave,
                        sector=sector,
                        defaults={'activo': True}
                    )
                    action_msg = 'creada' if created else 'actualizada'
                    request.session['success'] = f'Configuración {action_msg} exitosamente.'
                except Exception as e:
                    request.session['error'] = f'Error al guardar configuración: {str(e)}'
        else:
            # Token generation
            username = (request.POST.get('username') or '').strip()
            password = (request.POST.get('password') or '').strip()

            if not username or not password:
                request.session['error'] = 'Usuario y contraseña son obligatorios.'
            else:
                try:
                    token = services.get_token(username, password)
                    request.session['redeco_token'] = token
                    request.session['success'] = 'Token generado exitosamente.'
                except services.RedeCoAPIError as exc:
                    request.session['error'] = str(exc)
        
        # Redirect to GET to avoid form resubmission and properly display token
        return redirect('redeco_frontend:index')
    
    # GET request - display page with current state
    token = request.session.get('redeco_token')
    error = request.session.pop('error', None)
    success = request.session.pop('success', None)
    login_msg = request.session.pop('login_required_message', None)
    
    # Get active configuration
    config = ConfiguracionInstitucion.get_active()
    
    context = {
        'token': token,
        'error': error,
        'success': success,
        'login_msg': login_msg,
        'example': example,
        'config': config,
    }
    return render(request, 'index.html', context)


@require_http_methods(['GET', 'POST'])
def login_view(request):
    """Dedicated login page to obtain and store REDECO token in session."""
    example = {
        'username': 'UCISA',
        'password': 'Ucisa.condusef.api_24',
    }

    error = None
    login_msg = request.session.pop('login_required_message', None)

    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        password = (request.POST.get('password') or '').strip()

        if not username or not password:
            error = 'Usuario y contraseña son obligatorios.'
        else:
            try:
                token = services.get_token(username, password)
                # Save token in session
                request.session['redeco_token'] = token
                
                # Redirect to the page user was trying to access, or index
                next_url = request.session.pop('next', None)
                if next_url:
                    return redirect(next_url)
                return redirect('redeco_frontend:index')
            except services.RedeCoAPIError as exc:
                error = str(exc)

    return render(request, 'login.html', {'example': example, 'error': error, 'login_msg': login_msg})


@require_http_methods(['POST'])
def logout_view(request):
    """Logout: remove token from session and redirect to login."""
    request.session.pop('redeco_token', None)
    return redirect('redeco_frontend:login')
