from django.db import models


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
    localidad = models.CharField(max_length=8, verbose_name='Localidad', blank=True)
    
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
    producto_id = models.CharField(max_length=12, primary_key=True, verbose_name='Código del Producto')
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
    
    class Meta:
        verbose_name = 'Colonia'
        verbose_name_plural = 'Colonias'
        ordering = ['cp', 'colonia_nombre']
        unique_together = ['colonia_id', 'cp']
    
    def __str__(self):
        return f"{self.colonia_nombre} - CP {self.cp}"
