"""
Django management command to load Zacatecas geographical data locally from SEPOMEX API.
This provides a fallback when SEPOMEX API is unavailable.

Usage:
    python manage.py load_zacatecas_data
    
This command will:
1. Fetch ALL postal codes for Zacatecas from SEPOMEX API
2. Fetch municipios and colonias for each postal code
3. Store everything in the local database for offline access
"""

from django.core.management.base import BaseCommand
from redeco_frontend.models import Estado, CodigoPostal, Municipio, Colonia
from redeco_frontend import services
import time


class Command(BaseCommand):
    help = 'Load complete Zacatecas geographical data from SEPOMEX API as local fallback'

    def add_arguments(self, parser):
        parser.add_argument(
            '--delay',
            type=float,
            default=0.5,
            help='Delay in seconds between API calls (default: 0.5)'
        )

    def handle(self, *args, **options):
        delay = options['delay']
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.SUCCESS('Cargando datos geográficos completos de Zacatecas desde SEPOMEX API'))
        self.stdout.write(self.style.SUCCESS('=' * 70))
        
        # Get Zacatecas state
        try:
            zacatecas = Estado.objects.get(clave_edo=32)
            self.stdout.write(f'Estado encontrado: {zacatecas.estado} (Clave: {zacatecas.clave_edo})')
        except Estado.DoesNotExist:
            self.stdout.write(self.style.ERROR('Estado de Zacatecas no encontrado. Primero ejecuta fetch_catalogs --estados'))
            return
            self.stdout.write(self.style.ERROR('Estado de Zacatecas no encontrado. Primero ejecuta fetch_catalogs --estados'))
            return

        self.stdout.write('\n' + '─' * 70)
        self.stdout.write('PASO 1: Obteniendo códigos postales de Zacatecas...')
        self.stdout.write('─' * 70)
        
        # Step 1: Get all postal codes for Zacatecas
        codigos_postales = []
        try:
            response = services.call_public_endpoint(
                'sepomex/codigos-postales/',
                params={'estado_id': 32}
            )
            
            # Extract postal codes from response
            if isinstance(response, dict):
                cp_list = response.get('codigos_postales', [])
                if not cp_list:
                    cp_list = response.get('codigosPostales', [])
                if not cp_list:
                    cp_list = response.get('data', {}).get('codigos_postales', [])
                
                # Extract CP values - try different field names
                for item in cp_list:
                    cp_value = item.get('codigo_sepomex') or item.get('cp') or item.get('codigoPostal')
                    if cp_value:
                        # Convert to 5-digit string
                        cp_str = str(cp_value).zfill(5)
                        if cp_str not in codigos_postales:
                            codigos_postales.append(cp_str)
            elif isinstance(response, list):
                for item in response:
                    cp_value = item.get('codigo_sepomex') or item.get('cp') or item.get('codigoPostal')
                    if cp_value:
                        cp_str = str(cp_value).zfill(5)
                        if cp_str not in codigos_postales:
                            codigos_postales.append(cp_str)
            
            self.stdout.write(self.style.SUCCESS(f'✓ Encontrados {len(codigos_postales)} códigos postales'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'✗ Error obteniendo códigos postales: {str(e)}'))
            return

        if not codigos_postales:
            self.stdout.write(self.style.ERROR('No se encontraron códigos postales para Zacatecas'))
            return

        # Step 2: For each postal code, get municipios and colonias
        total_municipios = 0
        total_colonias = 0
        processed_cps = 0
        errors = 0

        self.stdout.write('\n' + '─' * 70)
        self.stdout.write(f'PASO 2: Procesando {len(codigos_postales)} códigos postales...')
        self.stdout.write('─' * 70)

        for i, cp in enumerate(codigos_postales, 1):
            try:
                # Save postal code
                CodigoPostal.objects.get_or_create(
                    cp=cp,
                    estado=zacatecas,
                    defaults={'municipio_id': 0, 'municipio_nombre': ''}
                )
                
                # Get municipios for this CP
                try:
                    mun_response = services.call_public_endpoint(
                        'sepomex/municipios/',
                        params={'estado_id': 32, 'cp': cp}
                    )
                    
                    municipios = []
                    if isinstance(mun_response, dict):
                        municipios = mun_response.get('municipios', [])
                        if not municipios:
                            municipios = mun_response.get('data', {}).get('municipios', [])
                    elif isinstance(mun_response, list):
                        municipios = mun_response
                    
                    for mun in municipios:
                        mun_id = mun.get('municipioId') or mun.get('municipio_id')
                        mun_nombre = mun.get('municipio') or mun.get('nombre', '')
                        
                        if mun_id and mun_nombre:
                            municipio, created = Municipio.objects.get_or_create(
                                municipio_id=mun_id,
                                estado=zacatecas,
                                defaults={
                                    'municipio_nombre': mun_nombre,
                                    'cp': cp
                                }
                            )
                            if created:
                                total_municipios += 1
                            
                            # Update CP in CodigoPostal
                            CodigoPostal.objects.filter(cp=cp, estado=zacatecas).update(
                                municipio_id=mun_id,
                                municipio_nombre=mun_nombre
                            )
                    
                    time.sleep(delay / 2)  # Small delay between calls
                    
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f'  ⚠ CP {cp}: Error municipios - {str(e)[:50]}'))
                
                # Get colonias for this CP
                try:
                    col_response = services.call_public_endpoint(
                        'sepomex/colonias/',
                        params={'cp': cp}
                    )
                    
                    colonias = []
                    if isinstance(col_response, dict):
                        colonias = col_response.get('colonias', [])
                        if not colonias:
                            colonias = col_response.get('data', {}).get('colonias', [])
                    elif isinstance(col_response, list):
                        colonias = col_response
                    
                    for col in colonias:
                        col_id = col.get('coloniaId') or col.get('colonia_id')
                        col_nombre = col.get('colonia') or col.get('nombre', '')
                        mun_id = col.get('municipioId') or col.get('municipio_id')
                        tipo_loc_id = col.get('tipoLocalidadId') or col.get('tipo_localidad_id')
                        tipo_loc = col.get('tipoLocalidad') or col.get('tipo_localidad', '')
                        
                        if col_id and col_nombre:
                            # Try to find the municipio
                            municipio_obj = None
                            if mun_id:
                                try:
                                    municipio_obj = Municipio.objects.get(municipio_id=mun_id, estado=zacatecas)
                                except Municipio.DoesNotExist:
                                    pass
                            
                            colonia, created = Colonia.objects.get_or_create(
                                colonia_id=col_id,
                                cp=cp,
                                defaults={
                                    'colonia_nombre': col_nombre,
                                    'municipio': municipio_obj,
                                    'tipo_localidad_id': tipo_loc_id,
                                    'tipo_localidad': tipo_loc
                                }
                            )
                            if created:
                                total_colonias += 1
                    
                    time.sleep(delay / 2)
                    
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f'  ⚠ CP {cp}: Error colonias - {str(e)[:50]}'))
                
                processed_cps += 1
                
                # Progress update every 10 CPs
                if i % 10 == 0:
                    progress = (i / len(codigos_postales)) * 100
                    self.stdout.write(f'  Progreso: {i}/{len(codigos_postales)} ({progress:.1f}%) - Municipios: {total_municipios}, Colonias: {total_colonias}')
                
                time.sleep(delay)
                
            except Exception as e:
                errors += 1
                self.stdout.write(self.style.ERROR(f'  ✗ CP {cp}: Error general - {str(e)}'))
                continue

        # Final summary
        self.stdout.write('\n' + '=' * 70)
        self.stdout.write(self.style.SUCCESS('RESUMEN DE CARGA'))
        self.stdout.write('=' * 70)
        self.stdout.write(f'Códigos postales procesados: {processed_cps}/{len(codigos_postales)}')
        self.stdout.write(f'Municipios únicos creados: {total_municipios}')
        self.stdout.write(f'Colonias creadas: {total_colonias}')
        self.stdout.write(f'Errores: {errors}')
        
        # Show total records in database
        total_mun_db = Municipio.objects.filter(estado=zacatecas).count()
        total_col_db = Colonia.objects.filter(cp__in=codigos_postales).count()
        total_cp_db = CodigoPostal.objects.filter(estado=zacatecas).count()
        
        self.stdout.write('\n' + '─' * 70)
        self.stdout.write('TOTAL EN BASE DE DATOS:')
        self.stdout.write('─' * 70)
        self.stdout.write(f'Códigos Postales: {total_cp_db}')
        self.stdout.write(f'Municipios: {total_mun_db}')
        self.stdout.write(f'Colonias: {total_col_db}')
        
        self.stdout.write('\n' + '=' * 70)
        self.stdout.write(self.style.SUCCESS('✅ Proceso completado'))
        self.stdout.write(self.style.SUCCESS('Los datos están disponibles como fallback cuando la API no responda'))
        self.stdout.write('=' * 70)
