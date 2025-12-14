"""
Django management command to load only Zacatecas municipality geographical data.
Only loads data for Zacatecas capital and Guadalupe (98000-98999).

Usage:
    python manage.py load_zacatecas_municipio
"""

from django.core.management.base import BaseCommand
from redeco_frontend.models import Estado, CodigoPostal, Municipio, Colonia
from redeco_frontend import services
import time


class Command(BaseCommand):
    help = 'Load Zacatecas municipality (capital) geographical data as local fallback'

    def add_arguments(self, parser):
        parser.add_argument(
            '--delay',
            type=float,
            default=0.2,
            help='Delay in seconds between API calls (default: 0.2)'
        )

    def handle(self, *args, **options):
        delay = options['delay']
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.SUCCESS('Cargando datos del MUNICIPIO de Zacatecas'))
        self.stdout.write(self.style.SUCCESS('Solo CPs 98000-98999 (Zacatecas y Guadalupe)'))
        self.stdout.write(self.style.SUCCESS('=' * 70))
        
        # Get Zacatecas state
        try:
            zacatecas = Estado.objects.get(clave_edo=32)
            self.stdout.write(f'\nEstado: {zacatecas.estado} (Clave: {zacatecas.clave_edo})')
        except Estado.DoesNotExist:
            self.stdout.write(self.style.ERROR('Estado de Zacatecas no encontrado.'))
            return

        # Generate postal codes for Zacatecas municipality
        # 98000-98099: Zacatecas centro
        # 98600-98699: Guadalupe
        codigos_postales = []
        
        # Zacatecas centro
        for i in range(98000, 98100):
            codigos_postales.append(str(i))
        
        # Guadalupe
        for i in range(98600, 98700):
            codigos_postales.append(str(i))
        
        self.stdout.write(f'\nProbando {len(codigos_postales)} códigos postales...\n')

        # Process each postal code
        total_municipios = 0
        total_colonias = 0
        cps_validos = 0
        errors = 0

        for i, cp in enumerate(codigos_postales, 1):
            try:
                # Get colonias for this CP (this will tell us if CP is valid)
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
                    
                    if not colonias:
                        continue  # Skip invalid CPs
                    
                    cps_validos += 1
                    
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
                                
                                # Update CP
                                CodigoPostal.objects.filter(cp=cp, estado=zacatecas).update(
                                    municipio_id=mun_id,
                                    municipio_nombre=mun_nombre
                                )
                        
                        time.sleep(delay / 2)
                        
                    except Exception as e:
                        pass  # Continue with colonias
                    
                    # Process colonias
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
                    
                    # Progress update
                    if i % 20 == 0:
                        progress = (i / len(codigos_postales)) * 100
                        self.stdout.write(f'  Progreso: {i}/{len(codigos_postales)} ({progress:.1f}%) - CPs válidos: {cps_validos}, Colonias: {total_colonias}')
                    
                    time.sleep(delay)
                    
                except Exception as e:
                    continue  # Skip this CP
                    
            except Exception as e:
                errors += 1
                continue

        # Final summary
        total_mun_db = Municipio.objects.filter(estado=zacatecas).count()
        total_col_db = Colonia.objects.filter(cp__in=codigos_postales).count()
        total_cp_db = CodigoPostal.objects.filter(estado=zacatecas).count()
        
        self.stdout.write('\n' + '=' * 70)
        self.stdout.write(self.style.SUCCESS('RESUMEN'))
        self.stdout.write('=' * 70)
        self.stdout.write(f'Códigos postales probados: {len(codigos_postales)}')
        self.stdout.write(f'Códigos postales válidos: {cps_validos}')
        self.stdout.write(f'Municipios únicos: {total_mun_db}')
        self.stdout.write(f'Colonias cargadas: {total_col_db}')
        
        self.stdout.write('\n' + '=' * 70)
        self.stdout.write(self.style.SUCCESS('✅ Proceso completado'))
        self.stdout.write(self.style.SUCCESS('Datos disponibles como fallback local'))
        self.stdout.write('=' * 70)
