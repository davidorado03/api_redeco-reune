from django.core.management.base import BaseCommand
from redeco_frontend.models import Causa, APIToken, Producto
from django.conf import settings
import requests
import json


class Command(BaseCommand):
    help = 'Populate Causa table with data from REDECO API (requires productos)'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--test-product',
            type=str,
            help='Test with a specific product ID',
        )

    def handle(self, *args, **options):
        self.stdout.write('Starting Causa population...')
        
        try:
            # Get authentication token from database or generate new one
            try:
                token_obj = APIToken.objects.latest('created_at')
                token = token_obj.token
                self.stdout.write('Using existing token from database')
            except APIToken.DoesNotExist:
                self.stdout.write('No token found, generating new one...')
                # Get credentials from settings
                username = getattr(settings, 'REDECO_USERNAME', 'UCISA')
                password = getattr(settings, 'REDECO_PASSWORD', 'Ucisa.condusef.api_24')
                
                base = getattr(settings, 'REDECO_API_BASE', 'https://api.condusef.gob.mx')
                url = f"{base.rstrip('/')}/auth/users/token/"
                payload = {"username": username, "password": password}
                
                resp = requests.request('GET', url, json=payload, timeout=10)
                if resp.status_code >= 400:
                    self.stdout.write(self.style.ERROR(f'API returned {resp.status_code}: {resp.text}'))
                    return
                
                data = resp.json()
                token = data.get('token') or data.get('data', {}).get('token_access')
                
                if not token:
                    self.stdout.write(self.style.ERROR('Failed to get authentication token'))
                    return
                
                # Save token to database
                APIToken.objects.create(username=username, token=token)
                self.stdout.write('Generated and saved new token')
            
            # Get productos from database first
            test_product = options.get('test_product')
            if test_product:
                self.stdout.write(f'Testing with specific product: {test_product}')
                productos = [type('obj', (object,), {'producto_id': test_product})]
            else:
                productos = Producto.objects.all()
                if not productos.exists():
                    self.stdout.write(self.style.ERROR('No productos found in database. Run populate_productos first.'))
                    return
            
            self.stdout.write(f'Found {len(productos)} producto(s) to process')
            
            base = getattr(settings, 'REDECO_API_BASE', 'https://api.condusef.gob.mx')
            # Don't use Bearer prefix - API expects token directly
            headers = {'Authorization': token}
            
            # Test token first
            test_url = f"{base.rstrip('/')}/catalogos/products-list"
            test_resp = requests.get(test_url, headers=headers, timeout=10)
            if test_resp.status_code == 401:
                self.stdout.write(self.style.WARNING('Token expired, generating new token...'))
                username = getattr(settings, 'REDECO_USERNAME', 'UCISA')
                password = getattr(settings, 'REDECO_PASSWORD', 'Ucisa.condusef.api_24')
                
                url = f"{base.rstrip('/')}/auth/users/token/"
                payload = {"username": username, "password": password}
                
                resp = requests.request('GET', url, json=payload, timeout=10)
                if resp.status_code >= 400:
                    self.stdout.write(self.style.ERROR(f'API returned {resp.status_code}: {resp.text}'))
                    return
                
                data = resp.json()
                
                # Extract token using same logic as services.py
                token = None
                if isinstance(data, dict):
                    # direct keys
                    token = data.get('token') or data.get('access')

                    # common nested location
                    if not token:
                        nested = data.get('data')
                        if isinstance(nested, dict):
                            token = nested.get('token_access') or nested.get('token') or nested.get('access')

                    # another known shape: data contains 'user' with token_access
                    if not token:
                        user = data.get('user')
                        if isinstance(user, dict):
                            token = user.get('token_access') or user.get('token') or user.get('access')

                # fallback: search any string value that looks like a JWT
                if not token and isinstance(data, dict):
                    for v in data.values():
                        if isinstance(v, str) and v.count('.') == 2:
                            token = v
                            break
                
                if not token:
                    self.stdout.write(self.style.ERROR(f'Unable to find token in API response: {data}'))
                    return
                
                # Update token in database
                APIToken.objects.update_or_create(
                    username=username,
                    defaults={'token': token}
                )
                headers = {'Authorization': token}
                self.stdout.write('Generated and saved new token')
            
            # Clear existing causas
            deleted_count = Causa.objects.all().delete()[0]
            self.stdout.write(f'Deleted {deleted_count} existing causas')
            
            # Collect all unique causas across all products
            causas_dict = {}  # Using dict to avoid duplicates: {causa_id: causa_dsc}
            
            for producto in productos:
                producto_id = producto.producto_id
                self.stdout.write(f'Fetching causas for product: {producto_id}...')
                
                # Call causas-list endpoint with product parameter
                causas_url = f"{base.rstrip('/')}/catalogos/causas-list/"
                params = {'product': producto_id}
                
                try:
                    self.stdout.write(f'  URL: {causas_url}')
                    self.stdout.write(f'  Params: {params}')
                    self.stdout.write(f'  Headers: Authorization: Bearer {token[:20]}...')
                    
                    causas_resp = requests.get(causas_url, headers=headers, params=params, timeout=10)
                    
                    self.stdout.write(f'  Status Code: {causas_resp.status_code}')
                    
                    if causas_resp.status_code >= 400:
                        self.stdout.write(self.style.WARNING(f'  API returned {causas_resp.status_code}'))
                        self.stdout.write(f'  Response: {causas_resp.text[:500]}')
                        continue
                    
                    causas_result = causas_resp.json()
                    self.stdout.write(f'  Raw response: {json.dumps(causas_result, indent=2, ensure_ascii=False)[:1000]}...')
                    
                    # Extract causas from response
                    causas_list = []
                    if isinstance(causas_result, dict):
                        causas_list = causas_result.get('causas') or causas_result.get('data') or []
                    elif isinstance(causas_result, list):
                        causas_list = causas_result
                    
                    if causas_list:
                        for causa_data in causas_list:
                            causa_id = causa_data.get('causaId')
                            causa_dsc = causa_data.get('causa') or causa_data.get('causaDsc')
                            
                            if causa_id and causa_dsc:
                                # Store unique causas
                                if causa_id not in causas_dict:
                                    causas_dict[causa_id] = causa_dsc
                        
                        self.stdout.write(f'  Found {len(causas_list)} causas for product {producto_id}')
                    else:
                        self.stdout.write(f'  No causas found for product {producto_id}')
                        
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f'  Error fetching causas for product {producto_id}: {str(e)}'))
                    import traceback
                    self.stdout.write(traceback.format_exc())
                    continue
            
            # Insert all unique causas into database
            created_count = 0
            for causa_id, causa_dsc in causas_dict.items():
                try:
                    Causa.objects.create(
                        causa_id=str(causa_id)[:4],  # Limit to 4 chars as per model
                        causa_dsc=causa_dsc[:500]  # Limit to 500 chars as per model
                    )
                    created_count += 1
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f'  Error creating causa {causa_id}: {str(e)}'))
            
            self.stdout.write(self.style.SUCCESS(f'Successfully created {created_count} unique causas'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error populating causas: {str(e)}'))

