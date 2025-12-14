from django.db import models
from django.utils import timezone


class APIToken(models.Model):
    """Modelo para almacenar el token de la API REDECO."""
    username = models.CharField(max_length=100, unique=True)
    token = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Token API'
        verbose_name_plural = 'Tokens API'
    
    def __str__(self):
        return f"Token for {self.username}"


class Cliente(models.Model):
    """Modelo para catálogo de clientes."""
    
    TIPO_PERSONA_CHOICES = [
        (1, 'Persona Física'),
        (2, 'Persona Moral'),
    ]
    
    SEXO_CHOICES = [
        ('H', 'Hombre'),
        ('M', 'Mujer'),
    ]
    
    # Campos principales
    nombre = models.CharField(max_length=255, verbose_name='Nombre del cliente')
    rfc = models.CharField(max_length=13, unique=True, verbose_name='RFC')
    tipo_persona = models.IntegerField(choices=TIPO_PERSONA_CHOICES, verbose_name='Tipo de persona')
    
    # Datos geográficos
    estado_id = models.IntegerField(verbose_name='Entidad Federativa (ID)')
    estado_nombre = models.CharField(max_length=100, verbose_name='Entidad Federativa', blank=True)
    codigo_postal = models.CharField(max_length=5, verbose_name='Código Postal')
    municipio_id = models.IntegerField(verbose_name='Municipio (ID)', null=True, blank=True)
    municipio_nombre = models.CharField(max_length=100, verbose_name='Municipio', blank=True)
    colonia_id = models.IntegerField(verbose_name='Colonia (ID)', null=True, blank=True)
    colonia_nombre = models.CharField(max_length=100, verbose_name='Colonia', blank=True)
    localidad = models.CharField(max_length=8, verbose_name='Localidad (ID)', blank=True)
    localidad_nombre = models.CharField(max_length=100, verbose_name='Localidad', blank=True)
    
    # Campos solo para persona física
    sexo = models.CharField(max_length=1, choices=SEXO_CHOICES, verbose_name='Sexo', null=True, blank=True)
    edad = models.IntegerField(verbose_name='Edad', null=True, blank=True)
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Fecha de actualización')
    
    class Meta:
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.nombre} - {self.rfc}"
    
    def clean(self):
        """Validaciones personalizadas."""
        from django.core.exceptions import ValidationError
        
        # Si es persona física (1), sexo y edad son opcionales pero comunes
        # Si es persona moral (2), sexo y edad deben estar vacíos
        if self.tipo_persona == 2:
            if self.sexo or self.edad:
                raise ValidationError('Las personas morales no pueden tener sexo o edad.')
        
        # Validar edad máximo 3 dígitos
        if self.edad is not None and (self.edad < 0 or self.edad > 999):
            raise ValidationError('La edad debe estar entre 0 y 999.')
        
        # Validar formato de CP (5 dígitos)
        if self.codigo_postal and (len(self.codigo_postal) != 5 or not self.codigo_postal.isdigit()):
            raise ValidationError('El código postal debe tener 5 dígitos.')


class Estado(models.Model):
    """Catálogo de estados de la república mexicana."""
    clave_edo = models.IntegerField(primary_key=True, verbose_name='Clave del Estado')
    estado = models.CharField(max_length=100, verbose_name='Nombre del Estado')
    
    class Meta:
        verbose_name = 'Estado'
        verbose_name_plural = 'Estados'
        ordering = ['estado']
    
    def __str__(self):
        return self.estado


class MedioRecepcion(models.Model):
    """Catálogo de medios de recepción (REDECO/REUNE)."""
    medio_id = models.IntegerField(primary_key=True, verbose_name='ID del Medio')
    medio_dsc = models.CharField(max_length=255, verbose_name='Descripción')
    
    class Meta:
        verbose_name = 'Medio de Recepción'
        verbose_name_plural = 'Medios de Recepción'
        ordering = ['medio_id']
    
    def __str__(self):
        return self.medio_dsc


class NivelAtencion(models.Model):
    """Catálogo de niveles de atención (REUNE)."""
    nivel_id = models.IntegerField(primary_key=True, verbose_name='ID del Nivel')
    nivel_dsc = models.CharField(max_length=255, verbose_name='Descripción')
    
    class Meta:
        verbose_name = 'Nivel de Atención'
        verbose_name_plural = 'Niveles de Atención'
        ordering = ['nivel_id']
    
    def __str__(self):
        return self.nivel_dsc


class Producto(models.Model):
    """Catálogo de productos (REUNE)."""
    producto_id = models.CharField(max_length=50, primary_key=True, verbose_name='Código del Producto')
    producto_dsc = models.CharField(max_length=500, verbose_name='Descripción')
    
    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['producto_id']
    
    def __str__(self):
        return f"{self.producto_id} - {self.producto_dsc}"


class Causa(models.Model):
    """Catálogo de causas (REUNE)."""
    causa_id = models.CharField(max_length=4, primary_key=True, verbose_name='Código de la Causa')
    causa_dsc = models.CharField(max_length=500, verbose_name='Descripción')
    
    class Meta:
        verbose_name = 'Causa'
        verbose_name_plural = 'Causas'
        ordering = ['causa_id']
    
    def __str__(self):
        return f"{self.causa_id} - {self.causa_dsc}"


class CodigoPostal(models.Model):
    """Catálogo de códigos postales (SEPOMEX)."""
    cp = models.CharField(max_length=5, verbose_name='Código Postal')
    estado = models.ForeignKey(Estado, on_delete=models.CASCADE, verbose_name='Estado')
    municipio_id = models.IntegerField(verbose_name='Municipio ID', null=True, blank=True)
    municipio_nombre = models.CharField(max_length=100, verbose_name='Municipio', blank=True)
    
    class Meta:
        verbose_name = 'Código Postal'
        verbose_name_plural = 'Códigos Postales'
        ordering = ['cp']
        unique_together = ['cp', 'estado']
    
    def __str__(self):
        return f"{self.cp} - {self.estado.estado}"


class Municipio(models.Model):
    """Catálogo de municipios (SEPOMEX)."""
    municipio_id = models.IntegerField(verbose_name='Municipio ID')
    municipio_nombre = models.CharField(max_length=100, verbose_name='Municipio')
    estado = models.ForeignKey(Estado, on_delete=models.CASCADE, verbose_name='Estado')
    cp = models.CharField(max_length=5, verbose_name='Código Postal', blank=True)
    
    class Meta:
        verbose_name = 'Municipio'
        verbose_name_plural = 'Municipios'
        ordering = ['estado', 'municipio_nombre']
        unique_together = ['municipio_id', 'estado']
    
    def __str__(self):
        return f"{self.municipio_nombre} - {self.estado.estado}"


class Colonia(models.Model):
    """Catálogo de colonias (SEPOMEX)."""
    colonia_id = models.IntegerField(verbose_name='Colonia ID')
    colonia_nombre = models.CharField(max_length=100, verbose_name='Colonia')
    cp = models.CharField(max_length=5, verbose_name='Código Postal')
    municipio = models.ForeignKey(Municipio, on_delete=models.CASCADE, verbose_name='Municipio', null=True, blank=True)
    tipo_localidad_id = models.IntegerField(verbose_name='Tipo Localidad ID', null=True, blank=True)
    tipo_localidad = models.CharField(max_length=50, verbose_name='Tipo Localidad', blank=True)
    
    class Meta:
        verbose_name = 'Colonia'
        verbose_name_plural = 'Colonias'
        ordering = ['cp', 'colonia_nombre']
        unique_together = ['colonia_id', 'cp']
    
    def __str__(self):
        return f"{self.colonia_nombre} - CP {self.cp}"


class ConfiguracionInstitucion(models.Model):
    """Configuración global de la institución financiera para envíos REUNE."""
    institucion_clave = models.CharField(max_length=255, verbose_name='Institución Clave', 
                                         help_text='Nombre completo de la institución financiera')
    sector = models.CharField(max_length=100, verbose_name='Sector',
                              help_text='Sector al que pertenece (ej: Uniones de crédito)')
    activo = models.BooleanField(default=True, verbose_name='Activo')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Configuración de Institución'
        verbose_name_plural = 'Configuraciones de Institución'
    
    def __str__(self):
        return f"{self.institucion_clave} - {self.sector}"
    
    @classmethod
    def get_active(cls):
        """Obtiene la configuración activa."""
        return cls.objects.filter(activo=True).first()


class Queja(models.Model):
    """Modelo para registro de quejas con folio automático."""
    folio = models.CharField(max_length=20, primary_key=True, verbose_name='Folio')
    
    # Datos de la queja
    quejas_denominacion = models.CharField(max_length=255, verbose_name='Denominación')
    quejas_sector = models.CharField(max_length=10, verbose_name='Sector')
    quejas_num = models.IntegerField(verbose_name='Número de quejas')
    quejas_folio_atencion = models.CharField(max_length=50, verbose_name='Folio de atención', blank=True)
    
    # Relaciones
    medio_id = models.IntegerField(verbose_name='Medio de Recepción')
    nivel_id = models.IntegerField(verbose_name='Nivel de Atención')
    producto_id = models.CharField(max_length=50, verbose_name='Producto')
    causa_id = models.CharField(max_length=4, verbose_name='Causa')
    
    # Cliente (opcional, si se usa catálogo)
    cliente = models.ForeignKey(Cliente, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Cliente')
    
    # Datos del trimestre
    num_trimestre = models.IntegerField(verbose_name='Trimestre')
    num_mes = models.IntegerField(verbose_name='Mes')
    
    # PORI
    pori = models.CharField(max_length=10, choices=[('NO', 'NO'), ('SI', 'SI')], verbose_name='PORI')
    
    # Ubicación geográfica
    estados_id = models.IntegerField(verbose_name='Estado ID')
    codigo_postal = models.CharField(max_length=5, verbose_name='Código Postal', blank=True)
    municipio_id = models.IntegerField(verbose_name='Municipio ID', null=True, blank=True)
    colonia_id = models.IntegerField(verbose_name='Colonia ID', null=True, blank=True)
    localidad_id = models.IntegerField(verbose_name='Localidad ID', null=True, blank=True)
    
    # Datos de institución (tomados de ConfiguracionInstitucion)
    institucion_clave = models.CharField(max_length=255, verbose_name='Institución Clave', blank=True)
    sector = models.CharField(max_length=100, verbose_name='Sector Institución', blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')
    sent_to_api = models.BooleanField(default=False, verbose_name='Enviado a API')
    api_response = models.TextField(blank=True, verbose_name='Respuesta de la API')
    
    class Meta:
        verbose_name = 'Queja'
        verbose_name_plural = 'Quejas'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['num_mes', 'created_at']),
        ]
    
    def __str__(self):
        return f"Folio {self.folio} - {self.quejas_denominacion}"
    
    @staticmethod
    def generate_folio(year, month):
        """Generate next folio for given year and month.
        Format: YYYYMM## where ## is sequential number starting from 01
        Example: 20251201, 20251202, etc.
        """
        from django.db.models import Max
        
        # Get prefix for this month: YYYYMM
        prefix = f"{year:04d}{month:02d}"
        
        # Find the highest folio for this month
        last_folio = Queja.objects.filter(
            folio__startswith=prefix
        ).aggregate(Max('folio'))['folio__max']
        
        if last_folio:
            # Extract the sequential number and increment
            last_num = int(last_folio[6:])  # Get last 2 digits
            next_num = last_num + 1
        else:
            # First queja of the month
            next_num = 1
        
        # Format: YYYYMM## (pad number to 2 digits)
        return f"{prefix}{next_num:02d}"
    
    def save(self, *args, **kwargs):
        """Override save to auto-populate institucion_clave and sector from config."""
        if not self.institucion_clave or not self.sector:
            config = ConfiguracionInstitucion.get_active()
            if config:
                if not self.institucion_clave:
                    self.institucion_clave = config.institucion_clave
                if not self.sector:
                    self.sector = config.sector
        super().save(*args, kwargs)


class EnvioQueja(models.Model):
    """Modelo para registrar envíos por lotes de quejas a la API."""
    nombre_envio = models.CharField(max_length=100, unique=True, verbose_name='Nombre del Envío')
    fecha_envio = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Envío')
    descripcion = models.TextField(blank=True, verbose_name='Descripción')
    
    # Estadísticas del envío
    total_quejas = models.IntegerField(default=0, verbose_name='Total de Quejas')
    quejas_exitosas = models.IntegerField(default=0, verbose_name='Quejas Exitosas')
    quejas_fallidas = models.IntegerField(default=0, verbose_name='Quejas Fallidas')
    
    # Estado del envío
    estado = models.CharField(
        max_length=20,
        choices=[
            ('PENDIENTE', 'Pendiente'),
            ('EN_PROGRESO', 'En Progreso'),
            ('COMPLETADO', 'Completado'),
            ('FALLIDO', 'Fallido'),
        ],
        default='PENDIENTE',
        verbose_name='Estado'
    )
    
    # Respuesta completa de la API
    api_response = models.TextField(blank=True, verbose_name='Respuesta de la API')
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última Actualización')
    
    class Meta:
        verbose_name = 'Envío de Quejas'
        verbose_name_plural = 'Envíos de Quejas'
        ordering = ['-fecha_envio']
        indexes = [
            models.Index(fields=['-fecha_envio']),
        ]
    
    def __str__(self):
        return f"{self.nombre_envio} - {self.fecha_envio.strftime('%Y-%m-%d %H:%M')}"
    
    @staticmethod
    def generate_nombre_envio():
        """Generate a unique name for the batch submission based on date and time.
        Format: ENVIO_YYYYMMDD_HHMMSS
        Example: ENVIO_20251213_143025
        """
        from django.utils import timezone
        now = timezone.now()
        return f"ENVIO_{now.strftime('%Y%m%d_%H%M%S')}"


class DetalleEnvioQueja(models.Model):
    """Modelo para registrar el detalle de cada queja en un envío por lotes."""
    envio = models.ForeignKey(EnvioQueja, on_delete=models.CASCADE, related_name='detalles', verbose_name='Envío')
    queja = models.ForeignKey(Queja, on_delete=models.CASCADE, verbose_name='Queja')
    
    # Resultado del envío
    exitoso = models.BooleanField(default=False, verbose_name='Exitoso')
    mensaje_error = models.TextField(blank=True, verbose_name='Mensaje de Error')
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    
    class Meta:
        verbose_name = 'Detalle de Envío'
        verbose_name_plural = 'Detalles de Envío'
        ordering = ['created_at']
        unique_together = [['envio', 'queja']]
    
    def __str__(self):
        estado = '✓' if self.exitoso else '✗'
        return f"{estado} {self.queja.folio} en {self.envio.nombre_envio}"
