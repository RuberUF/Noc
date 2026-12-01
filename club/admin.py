from django.contrib import admin
from django import forms
from django.apps import apps

from . import models


class UsuarioAdminForm(forms.ModelForm):
    contrasena = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput,
        required=True
    )

    class Meta:
        model = models.Usuarios
        fields = '__all__'

    def save(self, commit=True):
        usuario = super().save(commit=False)

        # Convertir la contraseña escrita a un hash seguro
        usuario.set_password(self.cleaned_data["contrasena"])

        if commit:
            usuario.save()

        return usuario


@admin.register(models.Usuarios)
class UsuariosAdmin(admin.ModelAdmin):
    form = UsuarioAdminForm


admin.site.register(models.Personas)
admin.site.register(models.Deportes)
admin.site.register(models.Asistencias)
@admin.register(models.Auditorias)
class AuditoriasAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'usuario', 'tabla', 'accion', 'desc_accion')
    list_filter = ('tabla', 'accion', 'fecha')
    search_fields = ('usuario', 'tabla', 'accion', 'desc_accion')
    readonly_fields = ('usuario', 'tabla', 'accion', 'desc_accion', 'fecha')

    def get_readonly_fields(self, request, obj=None):
        # Permite cargar auditorías históricas; los registros existentes siguen protegidos.
        return () if obj is None else self.readonly_fields

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
admin.site.register(models.Categorias)
admin.site.register(models.ConceptoPago)
admin.site.register(models.EstadoAsistencias)
admin.site.register(models.TipoPago)

# El superadmin puede crear y mantener registros de todas las tablas del club.
# Los modelos que ya tienen formularios o permisos especiales conservan esa configuración.
for modelo in apps.get_app_config('club').get_models():
    if not modelo._meta.proxy and not modelo._meta.swapped and not admin.site.is_registered(modelo):
        admin.site.register(modelo)
