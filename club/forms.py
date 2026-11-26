from django import forms
from .models import Usuarios

class FormLoginForm(forms.Form):
    rol = forms.ChoiceField(
        label="ROL",
        choices=[("", "Seleccione un rol...")] + Usuarios.ROL_CHOICES, 
        widget=forms.Select(attrs={
            'class': 'form-select' 
        })
    )
    usuario = forms.CharField(
        label="USUARIO",
        max_length=45, # CORREGIDO: Ajustado a los 45 caracteres de tu models.py 
        widget=forms.TextInput(attrs={
            'placeholder': 'Ingresa tu usuario',
            'class': 'form-control'
        })
    )
    
    contrasena = forms.CharField(
        label="CONTRASEÑA",
        max_length=255,
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Ingresa tu contraseña',
            'class': 'form-control'
        })
    )

class CambiarContrasenaForm(forms.Form):
    password_actual = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Introduce tu contraseña actual'}),
        label="Contraseña Actual"
    )
    password_nueva = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Mínimo 6 caracteres'}),
        label="Nueva Contraseña"
    )
    password_confirmar = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Repite la nueva contraseña'}),
        label="Confirmar Nueva Contraseña"
    )

    def clean(self):
        cleaned_data = super().clean()
        nueva = cleaned_data.get("password_nueva")
        confirmar = cleaned_data.get("password_confirmar")

        if nueva and confirmar and nueva != confirmar:
            raise forms.ValidationError("Las nuevas contraseñas no coinciden.")
        return cleaned_data
