from django.contrib import admin
from .models import (
    Cliente, Estado, MedioRecepcion, NivelAtencion, 
    Producto, Causa, CodigoPostal, Municipio, Colonia
)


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
    list_display = ['colonia_id', 'colonia_nombre', 'cp', 'municipio']
    search_fields = ['colonia_nombre', 'cp']
    list_filter = ['cp']
