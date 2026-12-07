import csv
from django.contrib import admin
from django.http import HttpResponse
from .models import Contacto, ResultadoIA


admin.site.site_header = "Administración de Agenda de Contactos"
admin.site.site_title = "Agenda Admin"
admin.site.index_title = "Gestión de Contactos Personales"

@admin.action(description="Exportar contactos seleccionados a CSV")
def exportar_a_csv(modeladmin, request, queryset):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="contactos.csv"'
    writer = csv.writer(response)
    writer.writerow(['Nombre', 'Apellido', 'Email', 'Teléfono', 'Dirección', 'Fecha Registro'])
    for obj in queryset:
        writer.writerow([obj.nombre, obj.apellido, obj.email, obj.telefono, obj.direccion, obj.fecha_creacion])
    return response

@admin.register(Contacto)
class ContactoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'apellido', 'email', 'telefono', 'categoria', 'creado_por', 'fecha_creacion')
    search_fields = ('nombre', 'apellido', 'email', 'categoria')
    list_filter = ('categoria', 'fecha_creacion')
    actions = [exportar_a_csv]  


@admin.register(ResultadoIA)
class ResultadoIAAdmin(admin.ModelAdmin):
    list_display = ('contacto', 'clasificacion', 'nivel_prioridad', 'modelo', 'creado_por', 'creado_en')
    list_filter = ('nivel_prioridad', 'modelo', 'creado_en')
    search_fields = ('clasificacion', 'resumen', 'recomendacion', 'contacto__nombre', 'contacto__apellido')
    readonly_fields = ('contacto', 'clasificacion', 'resumen', 'recomendacion', 'nivel_prioridad', 'modelo', 'creado_por', 'creado_en')