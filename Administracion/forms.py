from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.contrib.auth.hashers import make_password 
import re
from Principal.models import Personajes_db, Usuarios
from Principal.models import ConfiguracionWeb
USERNAME_REGEX = re.compile(r'^[A-Za-z0-9]+$')

class UserRegisterForm(forms.ModelForm):
    password1 = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput()
    )
    password2 = forms.CharField(
        label="Repite la contraseña",
        strip=False,
        widget=forms.PasswordInput()
    )

    class Meta:
        model = User
        fields = ['username', 'email']
        labels = {
            'username': 'Nombre de usuario',
            'email': 'Correo electrónico',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Estilos
        field_cfg = {
            'username':  {'placeholder': 'Tu usuario'},
            'email':     {'placeholder': 'tu@correo.com'},
            'password1': {'placeholder': '••••••••'},
            'password2': {'placeholder': 'Repite tu contraseña'},
        }
        for name, field in self.fields.items():
            classes = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = (classes + ' input').strip()
            if name in field_cfg:
                field.widget.attrs.setdefault('placeholder', field_cfg[name]['placeholder'])

        for name in ['password1', 'password2']:
            field = self.fields.get(name)
            if field:
                classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = (classes + ' input').strip()
                field.widget.attrs.setdefault('placeholder', field_cfg[name]['placeholder'])

    def clean_username(self):
        username = (self.cleaned_data.get('username') or '').strip()
        if not username: raise ValidationError("Obligatorio.")
        if not USERNAME_REGEX.match(username): raise ValidationError("Solo letras y números.")
        if User.objects.filter(username__iexact=username).exists(): raise ValidationError("Usuario ya existe.")
        if Usuarios.objects.filter(usuario__iexact=username).exists(): raise ValidationError("Usuario ya registrado en sistema.")
        return username

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip()
        if not email: raise ValidationError("Obligatorio.")
        if User.objects.filter(email__iexact=email).exists(): raise ValidationError("Correo ya usado.")
        if Usuarios.objects.filter(correo__iexact=email).exists(): raise ValidationError("Correo ya registrado.")
        return email

    def clean_password1(self):
        p = self.cleaned_data.get('password1') or ''
        if len(p) < 6: raise ValidationError("Mínimo 6 caracteres.")
        return p

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2: raise ValidationError("Las contraseñas no coinciden.")
        return cleaned_data

    def save(self, commit=True):
        username = self.cleaned_data['username']
        email = self.cleaned_data['email']
        password = self.cleaned_data['password1']

        # 1. Crear User de Django (Ya hashea solo)
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )

        # 2. Crear Usuario Custom (Hasheamos manual)
        Usuarios.objects.create(
            usuario=username,
            correo=email,
            contrasena=make_password(password), # <--- CORRECCIÓN DE SEGURIDAD
            rol="NORMAL",
        )
        return user

class Form_db(forms.ModelForm):
    class Meta:
        model = Personajes_db
        fields = '__all__'

class ConfigForm(forms.ModelForm):
    class Meta:
        model = ConfiguracionWeb
        fields = '__all__'
        labels = {
            'titulo_web': 'Nombre del Sitio Web',
            'mensaje_bienvenida': 'Texto de Bienvenida (Home)',
            'logo': 'Logo Corporativo (Opcional)'
        }