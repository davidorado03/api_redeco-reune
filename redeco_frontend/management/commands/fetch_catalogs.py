"""
Django management command to fetch and populate catalog tables from REDECO/REUNE/SEPOMEX APIs.
Usage: python manage.py fetch_catalogs [--all] [--medios] [--niveles] [--estados] [--productos] [--causas]
Note: --productos and --causas require authentication credentials
"""
from django.core.management.base import BaseCommand
from redeco_frontend.models import Estado, MedioRecepcion, NivelAtencion, Producto, Causa
from redeco_frontend import services
import os


class Command(BaseCommand):
    help = 'Fetch and populate catalog tables from APIs'

    def add_arguments(self, parser):
        parser.add_argument(
            '--all',
            action='store_true',
            help='Fetch all catalogs (requires credentials for productos/causas)',
        )
        parser.add_argument(
            '--medios',
            action='store_true',
            help='Fetch medios de recepción',
        )
        parser.add_argument(
            '--niveles',
            action='store_true',
            help='Fetch niveles de atención',
        )
        parser.add_argument(
            '--estados',
            action='store_true',
            help='Fetch estados (SEPOMEX)',
        )
        parser.add_argument(
            '--productos',
            action='store_true',
            help='Fetch productos (requires authentication)',
        )
        parser.add_argument(
            '--causas',
            action='store_true',
            help='Fetch causas (requires authentication)',
        )
        parser.add_argument(
            '--username',
            type=str,
            help='Username for API authentication',
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Password for API authentication',
        )

    def handle(self, *args, **options):
        fetch_all = options['all']
        token = None
        
        # Check if authentication is needed
        needs_auth = fetch_all or options['productos'] or options['causas']
        
        if needs_auth:
            username = options.get('username') or os.environ.get('REDECO_USERNAME')
            password = options.get('password') or os.environ.get('REDECO_PASSWORD')
            
            if not username or not password:
                self.stdout.write(self.style.ERROR(
                    'Productos and causas require authentication. '
                    'Provide --username and --password or set REDECO_USERNAME and REDECO_PASSWORD env vars.'
                ))
                return
            
            try:
                self.stdout.write('Authenticating...')
                token = services.get_token(username, password)
                self.stdout.write(self.style.SUCCESS('✓ Authentication successful'))
            except services.RedeCoAPIError as exc:
                self.stdout.write(self.style.ERROR(f'Authentication failed: {exc}'))
                return
        
        if fetch_all or options['medios']:
            self.fetch_medios()
        
        if fetch_all or options['niveles']:
            self.fetch_niveles()
        
        if fetch_all or options['estados']:
            self.fetch_estados()
        
        if fetch_all or options['productos']:
            if token:
                self.fetch_productos(token)
        
        if fetch_all or options['causas']:
            if token:
                self.fetch_causas(token)
        
        if not any([fetch_all, options['medios'], options['niveles'], options['estados'], 
                    options['productos'], options['causas']]):
            self.stdout.write(self.style.WARNING(
                'No catalog specified. Use --all or specify individual catalogs.'
            ))
            self.stdout.write('Available options: --medios, --niveles, --estados, --productos, --causas')

    def fetch_medios(self):
        """Fetch medios de recepción catalog."""
        self.stdout.write('Fetching Medios de Recepción...')
        
        try:
            response = services.call_public_endpoint('catalogos/medio-recepcion')
            
            # Normalizar estructura de respuesta
            medios_list = []
            if isinstance(response, dict):
                for key in ('medio', 'medios', 'mediosRecepcion', 'mediosDeRecepcion'):
                    val = response.get(key)
                    if isinstance(val, list) and val:
                        medios_list = val
                        break
                
                if not medios_list and isinstance(response.get('data'), dict):
                    nested = response.get('data')
                    for key in ('medio', 'medios', 'mediosRecepcion', 'mediosDeRecepcion'):
                        val = nested.get(key)
                        if isinstance(val, list) and val:
                            medios_list = val
                            break
                
                if not medios_list and isinstance(response.get('data'), list):
                    medios_list = response.get('data')
            elif isinstance(response, list):
                medios_list = response
            
            if not medios_list:
                self.stdout.write(self.style.WARNING(f'  No medios found in response: {response}'))
                return
            
            created_count = 0
            updated_count = 0
            
            for medio in medios_list:
                if not isinstance(medio, dict):
                    continue
                
                # Buscar los campos ID y descripción con diferentes nombres posibles
                medio_id = medio.get('medioId') or medio.get('medio_id') or medio.get('id')
                medio_dsc = medio.get('medioDsc') or medio.get('medio_dsc') or medio.get('descripcion') or medio.get('nombre')
                
                if not medio_id or not medio_dsc:
                    self.stdout.write(self.style.WARNING(f'  Skipping invalid medio: {medio}'))
                    continue
                
                obj, created = MedioRecepcion.objects.update_or_create(
                    medio_id=int(medio_id),
                    defaults={'medio_dsc': medio_dsc}
                )
                
                if created:
                    created_count += 1
                    self.stdout.write(f'  Created: {medio_dsc}')
                else:
                    updated_count += 1
                    self.stdout.write(f'  Updated: {medio_dsc}')
            
            self.stdout.write(self.style.SUCCESS(
                f'Successfully processed {created_count} new, {updated_count} updated medios'
            ))
        
        except services.RedeCoAPIError as exc:
            self.stdout.write(self.style.ERROR(f'Error fetching medios: {exc}'))

    def fetch_niveles(self):
        """Fetch niveles de atención catalog."""
        self.stdout.write('Fetching Niveles de Atención...')
        
        try:
            response = services.call_public_endpoint('catalogos/niveles-atencion')
            
            # Normalizar estructura de respuesta
            niveles_list = []
            if isinstance(response, dict):
                for key in ('nivel', 'niveles', 'nivelesAtencion', 'nivelesDeAtencion'):
                    val = response.get(key)
                    if isinstance(val, list) and val:
                        niveles_list = val
                        break
                
                if not niveles_list and isinstance(response.get('data'), dict):
                    nested = response.get('data')
                    for key in ('nivel', 'niveles', 'nivelesAtencion', 'nivelesDeAtencion'):
                        val = nested.get(key)
                        if isinstance(val, list) and val:
                            niveles_list = val
                            break
                
                if not niveles_list and isinstance(response.get('data'), list):
                    niveles_list = response.get('data')
            elif isinstance(response, list):
                niveles_list = response
            
            if not niveles_list:
                self.stdout.write(self.style.WARNING(f'  No niveles found in response: {response}'))
                return
            
            created_count = 0
            updated_count = 0
            
            for nivel in niveles_list:
                if not isinstance(nivel, dict):
                    continue
                
                # Buscar los campos ID y descripción con diferentes nombres posibles
                nivel_id = nivel.get('nivelDeAtencionId') or nivel.get('nivel_id') or nivel.get('id')
                nivel_dsc = nivel.get('nivelDeAtencionDsc') or nivel.get('nivel_dsc') or nivel.get('descripcion') or nivel.get('nombre')
                
                if not nivel_id or not nivel_dsc:
                    self.stdout.write(self.style.WARNING(f'  Skipping invalid nivel: {nivel}'))
                    continue
                
                obj, created = NivelAtencion.objects.update_or_create(
                    nivel_id=int(nivel_id),
                    defaults={'nivel_dsc': nivel_dsc}
                )
                
                if created:
                    created_count += 1
                    self.stdout.write(f'  Created: {nivel_dsc}')
                else:
                    updated_count += 1
                    self.stdout.write(f'  Updated: {nivel_dsc}')
            
            self.stdout.write(self.style.SUCCESS(
                f'Successfully processed {created_count} new, {updated_count} updated niveles'
            ))
        
        except services.RedeCoAPIError as exc:
            self.stdout.write(self.style.ERROR(f'Error fetching niveles: {exc}'))

    def fetch_estados(self):
        """Fetch estados catalog from SEPOMEX."""
        self.stdout.write('Fetching Estados (SEPOMEX)...')
        
        try:
            response = services.call_public_endpoint('sepomex/estados/')
            
            # Normalizar estructura de respuesta
            estados_list = []
            if isinstance(response, dict):
                for key in ('estado', 'estados', 'data'):
                    val = response.get(key)
                    if isinstance(val, list) and val:
                        estados_list = val
                        break
                
                if not estados_list and isinstance(response.get('data'), list):
                    estados_list = response.get('data')
            elif isinstance(response, list):
                estados_list = response
            
            if not estados_list:
                self.stdout.write(self.style.WARNING(f'  No estados found in response: {response}'))
                return
            
            created_count = 0
            updated_count = 0
            
            for estado in estados_list:
                if not isinstance(estado, dict):
                    continue
                
                # Buscar los campos clave y nombre con diferentes nombres posibles
                clave_edo = estado.get('claveEdo') or estado.get('clave_edo') or estado.get('clave') or estado.get('id')
                estado_nombre = estado.get('estado') or estado.get('nombre') or estado.get('name')
                
                if not clave_edo or not estado_nombre:
                    self.stdout.write(self.style.WARNING(f'  Skipping invalid estado: {estado}'))
                    continue
                
                obj, created = Estado.objects.update_or_create(
                    clave_edo=int(clave_edo),
                    defaults={'estado': estado_nombre}
                )
                
                if created:
                    created_count += 1
                    self.stdout.write(f'  Created: {estado_nombre}')
                else:
                    updated_count += 1
                    self.stdout.write(f'  Updated: {estado_nombre}')
            
            self.stdout.write(self.style.SUCCESS(
                f'Successfully processed {created_count} new, {updated_count} updated estados'
            ))
        
        except services.RedeCoAPIError as exc:
            self.stdout.write(self.style.ERROR(f'Error fetching estados: {exc}'))

    def fetch_productos(self, token):
        """Fetch productos catalog (requires authentication)."""
        self.stdout.write('Fetching Productos...')
        
        try:
            response = services.call_protected_endpoint('catalogos/products-list', token)
            
            # Normalizar estructura de respuesta
            productos_list = []
            if isinstance(response, dict):
                for key in ('products', 'productos', 'productsList', 'listaProductos'):
                    val = response.get(key)
                    if isinstance(val, list) and val:
                        productos_list = val
                        break
                
                if not productos_list and isinstance(response.get('data'), dict):
                    nested = response.get('data')
                    for key in ('products', 'productos', 'productsList', 'listaProductos'):
                        val = nested.get(key)
                        if isinstance(val, list) and val:
                            productos_list = val
                            break
                
                if not productos_list and isinstance(response.get('data'), list):
                    productos_list = response.get('data')
            elif isinstance(response, list):
                productos_list = response
            
            if not productos_list:
                self.stdout.write(self.style.WARNING(f'  No productos found in response: {response}'))
                return
            
            created_count = 0
            updated_count = 0
            
            for producto in productos_list:
                if not isinstance(producto, dict):
                    continue
                
                # Buscar los campos con diferentes nombres posibles
                producto_id = producto.get('productId') or producto.get('productoId') or producto.get('producto_id') or producto.get('codigo')
                producto_dsc = producto.get('product') or producto.get('producto') or producto.get('description') or producto.get('descripcion') or producto.get('productoDsc') or producto.get('nombre')
                
                if not producto_id or not producto_dsc:
                    self.stdout.write(self.style.WARNING(f'  Skipping invalid producto: {producto}'))
                    continue
                
                # Limitar producto_id a 50 caracteres
                producto_id_str = str(producto_id)[:50]
                
                obj, created = Producto.objects.update_or_create(
                    producto_id=producto_id_str,
                    defaults={'producto_dsc': producto_dsc[:500]}  # Limitar a 500 caracteres
                )
                
                if created:
                    created_count += 1
                    self.stdout.write(f'  Created: {producto_id_str} - {producto_dsc[:50]}...')
                else:
                    updated_count += 1
            
            self.stdout.write(self.style.SUCCESS(
                f'Successfully processed {created_count} new, {updated_count} updated productos'
            ))
        
        except services.RedeCoAPIError as exc:
            self.stdout.write(self.style.ERROR(f'Error fetching productos: {exc}'))

    def fetch_causas(self, token):
        """Fetch causas catalog (requires authentication and product ID)."""
        self.stdout.write('Fetching Causas...')
        self.stdout.write(self.style.WARNING(
            '  Note: Causas endpoint requires a product ID. '
            'Fetching all productos first to get causas for each...'
        ))
        
        try:
            # First, get all productos to query causas for each
            productos = list(Producto.objects.all())
            
            if not productos:
                self.stdout.write(self.style.WARNING(
                    '  No productos in database. Run --productos first.'
                ))
                return
            
            total_created = 0
            total_updated = 0
            
            for producto in productos[:5]:  # Limit to first 5 to avoid too many API calls
                self.stdout.write(f'  Fetching causas for producto: {producto.producto_id}')
                
                try:
                    response = services.call_protected_endpoint(
                        f'catalogos/causas-list?product={producto.producto_id}',
                        token
                    )
                    
                    # Normalizar estructura de respuesta
                    causas_list = []
                    if isinstance(response, dict):
                        for key in ('causas', 'causes', 'listaCausas', 'causesList'):
                            val = response.get(key)
                            if isinstance(val, list) and val:
                                causas_list = val
                                break
                        
                        if not causas_list and isinstance(response.get('data'), dict):
                            nested = response.get('data')
                            for key in ('causas', 'causes', 'listaCausas', 'causesList'):
                                val = nested.get(key)
                                if isinstance(val, list) and val:
                                    causas_list = val
                                    break
                        
                        if not causas_list and isinstance(response.get('data'), list):
                            causas_list = response.get('data')
                    elif isinstance(response, list):
                        causas_list = response
                    
                    for causa in causas_list:
                        if not isinstance(causa, dict):
                            continue
                        
                        # Buscar los campos con diferentes nombres posibles
                        causa_id = causa.get('cause') or causa.get('causa_id') or causa.get('codigo')
                        causa_dsc = causa.get('description') or causa.get('descripcion') or causa.get('nombre')
                        
                        if not causa_id or not causa_dsc:
                            continue
                        
                        # Limitar causa_id a 4 caracteres
                        causa_id_str = str(causa_id)[:4]
                        
                        obj, created = Causa.objects.update_or_create(
                            causa_id=causa_id_str,
                            defaults={'causa_dsc': causa_dsc[:500]}  # Limitar a 500 caracteres
                        )
                        
                        if created:
                            total_created += 1
                        else:
                            total_updated += 1
                
                except services.RedeCoAPIError as exc:
                    self.stdout.write(self.style.WARNING(f'    Error for {producto.producto_id}: {exc}'))
                    continue
            
            self.stdout.write(self.style.SUCCESS(
                f'Successfully processed {total_created} new, {total_updated} updated causas'
            ))
        
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f'Error fetching causas: {exc}'))
