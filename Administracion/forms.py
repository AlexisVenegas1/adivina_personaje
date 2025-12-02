from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.contrib.auth.hashers import make_password 
import re
from Principal.models import Personajes_db, Usuarios, ConfiguracionWeb

USERNAME_REGEX = re.compile(r'^[A-Za-z0-9]+$')

class UserRegisterForm(forms.ModelForm):
    password1 = forms.CharField(label="Contraseña", strip=False, widget=forms.PasswordInput())
    password2 = forms.CharField(label="Repite la contraseña", strip=False, widget=forms.PasswordInput())

    class Meta:
        model = User
        fields = ['username', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Estilos Tailwind por defecto
        for name, field in self.fields.items():
            field.widget.attrs['class'] = 'input'
            
    def clean_username(self):
        username = (self.cleaned_data.get('username') or '').strip()
        if not username: raise ValidationError("Obligatorio.")
        if not USERNAME_REGEX.match(username): raise ValidationError("Solo letras y números.")
        if User.objects.filter(username__iexact=username).exists(): raise ValidationError("Usuario ya existe.")
        return username

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip()
        if User.objects.filter(email__iexact=email).exists(): raise ValidationError("Correo ya registrado.")
        return email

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

        user = User.objects.create_user(username=username, email=email, password=password)
        
        # Espejo en tabla personalizada
        Usuarios.objects.create(
            usuario=username,
            correo=email,
            contrasena=make_password(password),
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