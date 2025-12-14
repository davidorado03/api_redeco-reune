from django.contrib import admin
from .models import (
    APIToken, Cliente, Estado, MedioRecepcion, NivelAtencion, 
    Producto, Causa, CodigoPostal, Municipio, Colonia, Queja,
    EnvioQueja, DetalleEnvioQueja, ConfiguracionInstitucion
)


@admin.register(APIToken)
class APITokenAdmin(admin.ModelAdmin):
    list_display = ['username', 'created_at', 'updated_at']
    search_fields = ['username']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Queja)
class QuejaAdmin(admin.ModelAdmin):
    list_display = ['folio', 'quejas_denominacion', 'num_mes', 'created_at', 'sent_to_api']
    list_filter = ['sent_to_api', 'num_mes', 'num_trimestre', 'pori']
    search_fields = ['folio', 'quejas_denominacion', 'quejas_folio_atencion']
    readonly_fields = ['folio', 'created_at']
    ordering = ['-created_at']


@admin.register(ConfiguracionInstitucion)
class ConfiguracionInstitucionAdmin(admin.ModelAdmin):
    list_display = ['institucion_clave', 'sector', 'activo', 'updated_at']
    list_filter = ['activo']
    search_fields = ['institucion_clave', 'sector']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ['rfc', 'nombre', 'tipo_persona', 'estado_nombre', 'created_at']
    list_filter = ['tipo_persona', 'sexo', 'estado_nombre']
    search_fields = ['nombre', 'rfc', 'codigo_postal']
    ordering = ['-created_at']


@admin.register(Estado)
class EstadoAdmin(admin.ModelAdmin):
    list_display = ['clave_edo', 'estado']
    search_fields = ['estado']


@admin.register(MedioRecepcion)
class MedioRecepcionAdmin(admin.ModelAdmin):
    list_display = ['medio_id', 'medio_dsc']
    search_fields = ['medio_dsc']


@admin.register(NivelAtencion)
class NivelAtencionAdmin(admin.ModelAdmin):
    list_display = ['nivel_id', 'nivel_dsc']
    search_fields = ['nivel_dsc']


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ['producto_id', 'producto_dsc']
    search_fields = ['producto_id', 'producto_dsc']


@admin.register(Causa)
class CausaAdmin(admin.ModelAdmin):
    list_display = ['causa_id', 'causa_dsc']
    search_fields = ['causa_id', 'causa_dsc']


@admin.register(CodigoPostal)
class CodigoPostalAdmin(admin.ModelAdmin):
    list_display = ['cp', 'estado', 'municipio_nombre']
    list_filter = ['estado']
    search_fields = ['cp', 'municipio_nombre']


@admin.register(Municipio)
class MunicipioAdmin(admin.ModelAdmin):
    list_display = ['municipio_id', 'municipio_nombre', 'estado', 'cp']
    list_filter = ['estado']
    search_fields = ['municipio_nombre', 'cp']


@admin.register(Colonia)
class ColoniaAdmin(admin.ModelAdmin):
    list_display = ['colonia_id', 'colonia_nombre', 'cp', 'municipio', 'tipo_localidad']
    search_fields = ['colonia_nombre', 'cp']
    list_filter = ['cp', 'tipo_localidad']


@admin.register(EnvioQueja)
class EnvioQuejaAdmin(admin.ModelAdmin):
    list_display = ['nombre_envio', 'fecha_envio', 'total_quejas', 'quejas_exitosas', 'quejas_fallidas', 'estado']
    list_filter = ['estado', 'fecha_envio']
    search_fields = ['nombre_envio', 'descripcion']
    readonly_fields = ['nombre_envio', 'fecha_envio', 'created_at', 'updated_at']
    ordering = ['-fecha_envio']


@admin.register(DetalleEnvioQueja)
class DetalleEnvioQuejaAdmin(admin.ModelAdmin):
    list_display = ['envio', 'queja', 'exitoso', 'created_at']
    list_filter = ['exitoso', 'created_at']
    search_fields = ['envio__nombre_envio', 'queja__folio']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
