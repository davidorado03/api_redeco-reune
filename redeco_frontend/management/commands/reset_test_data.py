"""
Comando para limpiar datos de prueba de la base de datos.
Elimina todos los registros de clientes, quejas y envíos, y reinicia las secuencias de IDs.
"""

from django.core.management.base import BaseCommand
from django.db import connection
from redeco_frontend.models import Cliente, Queja, EnvioQueja, DetalleEnvioQueja


class Command(BaseCommand):
    help = 'Elimina todos los datos de prueba (clientes, quejas, envíos) y reinicia los IDs'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirmar que desea eliminar todos los datos',
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                self.style.WARNING(
                    '⚠️  ADVERTENCIA: Este comando eliminará TODOS los registros de:\n'
                    '   - Clientes\n'
                    '   - Quejas\n'
                    '   - Envíos de quejas\n'
                    '   - Detalles de envíos\n\n'
                    'Para confirmar, ejecute el comando con el flag --confirm:\n'
                    'docker-compose exec web python manage.py reset_test_data --confirm'
                )
            )
            return

        self.stdout.write(self.style.WARNING('Iniciando limpieza de datos de prueba...'))

        # Contar registros antes de eliminar
        count_clientes = Cliente.objects.count()
        count_quejas = Queja.objects.count()
        count_envios = EnvioQueja.objects.count()
        count_detalles = DetalleEnvioQueja.objects.count()

        self.stdout.write(f'\n📊 Registros encontrados:')
        self.stdout.write(f'   - Clientes: {count_clientes}')
        self.stdout.write(f'   - Quejas: {count_quejas}')
        self.stdout.write(f'   - Envíos: {count_envios}')
        self.stdout.write(f'   - Detalles de envío: {count_detalles}')
        self.stdout.write('')

        # Eliminar registros
        self.stdout.write('🗑️  Eliminando registros...')
        
        # Eliminar en orden para respetar relaciones de FK
        DetalleEnvioQueja.objects.all().delete()
        self.stdout.write(self.style.SUCCESS('   ✓ Detalles de envío eliminados'))
        
        EnvioQueja.objects.all().delete()
        self.stdout.write(self.style.SUCCESS('   ✓ Envíos eliminados'))
        
        Queja.objects.all().delete()
        self.stdout.write(self.style.SUCCESS('   ✓ Quejas eliminadas'))
        
        Cliente.objects.all().delete()
        self.stdout.write(self.style.SUCCESS('   ✓ Clientes eliminados'))

        # Reiniciar secuencias de IDs
        self.stdout.write('\n🔄 Reiniciando secuencias de IDs...')
        
        with connection.cursor() as cursor:
            # Obtener el nombre de la tabla para cada modelo
            cliente_table = Cliente._meta.db_table
            queja_table = Queja._meta.db_table
            envio_table = EnvioQueja._meta.db_table
            detalle_table = DetalleEnvioQueja._meta.db_table

            try:
                cursor.execute(f"ALTER SEQUENCE {cliente_table}_id_seq RESTART WITH 1;")
                self.stdout.write(self.style.SUCCESS(f'   ✓ Secuencia de {cliente_table} reiniciada'))
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'   ⚠ Error al reiniciar secuencia de {cliente_table}: {e}'))

            try:
                cursor.execute(f"ALTER SEQUENCE {queja_table}_id_seq RESTART WITH 1;")
                self.stdout.write(self.style.SUCCESS(f'   ✓ Secuencia de {queja_table} reiniciada'))
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'   ⚠ Error al reiniciar secuencia de {queja_table}: {e}'))

            try:
                cursor.execute(f"ALTER SEQUENCE {envio_table}_id_seq RESTART WITH 1;")
                self.stdout.write(self.style.SUCCESS(f'   ✓ Secuencia de {envio_table} reiniciada'))
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'   ⚠ Error al reiniciar secuencia de {envio_table}: {e}'))

            try:
                cursor.execute(f"ALTER SEQUENCE {detalle_table}_id_seq RESTART WITH 1;")
                self.stdout.write(self.style.SUCCESS(f'   ✓ Secuencia de {detalle_table} reiniciada'))
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'   ⚠ Error al reiniciar secuencia de {detalle_table}: {e}'))

        # Verificar limpieza
        self.stdout.write('\n✅ Limpieza completada!')
        self.stdout.write(f'📊 Registros actuales:')
        self.stdout.write(f'   - Clientes: {Cliente.objects.count()}')
        self.stdout.write(f'   - Quejas: {Queja.objects.count()}')
        self.stdout.write(f'   - Envíos: {EnvioQueja.objects.count()}')
        self.stdout.write(f'   - Detalles de envío: {DetalleEnvioQueja.objects.count()}')
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('✨ La base de datos está lista para producción!'))
