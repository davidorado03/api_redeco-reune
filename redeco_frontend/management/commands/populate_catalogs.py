"""
Django management command to populate catalog tables with initial data.
"""
from django.core.management.base import BaseCommand
from redeco_frontend.models import Estado


class Command(BaseCommand):
    help = 'Populate catalog tables with initial data'

    def handle(self, *args, **options):
        self.stdout.write('Populating Estados...')
        
        estados = [
            (1, 'Aguascalientes'),
            (2, 'Baja California'),
            (3, 'Baja California Sur'),
            (4, 'Campeche'),
            (5, 'Coahuila de Zaragoza'),
            (6, 'Colima'),
            (7, 'Chiapas'),
            (8, 'Chihuahua'),
            (9, 'Ciudad de México'),
            (10, 'Durango'),
            (11, 'Guanajuato'),
            (12, 'Guerrero'),
            (13, 'Hidalgo'),
            (14, 'Jalisco'),
            (15, 'México'),
            (16, 'Michoacán de Ocampo'),
            (17, 'Morelos'),
            (18, 'Nayarit'),
            (19, 'Nuevo León'),
            (20, 'Oaxaca'),
            (21, 'Puebla'),
            (22, 'Querétaro'),
            (23, 'Quintana Roo'),
            (24, 'San Luis Potosí'),
            (25, 'Sinaloa'),
            (26, 'Sonora'),
            (27, 'Tabasco'),
            (28, 'Tamaulipas'),
            (29, 'Tlaxcala'),
            (30, 'Veracruz de Ignacio de la Llave'),
            (31, 'Yucatán'),
            (32, 'Zacatecas'),
        ]
        
        created_count = 0
        for clave, nombre in estados:
            estado, created = Estado.objects.get_or_create(
                clave_edo=clave,
                defaults={'estado': nombre}
            )
            if created:
                created_count += 1
                self.stdout.write(f'  Created: {nombre}')
        
        self.stdout.write(self.style.SUCCESS(
            f'Successfully created {created_count} estados, '
            f'{len(estados) - created_count} already existed'
        ))
