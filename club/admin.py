from django.contrib import admin
from django import forms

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

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
admin.site.register(models.Categorias)
admin.site.register(models.ConceptoPago)
admin.site.register(models.EstadoAsistencias)
admin.site.register(models.TipoPago)
