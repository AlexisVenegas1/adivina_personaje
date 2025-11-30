from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
import re
from Principal.models import Personajes_db

from Principal.models import Usuarios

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

        # Estilo para que se vea igual que el login (clase .input)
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

        # También aplica estilo a password1 / password2
        for name in ['password1', 'password2']:
            field = self.fields.get(name)
            if field:
                classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = (classes + ' input').strip()
                field.widget.attrs.setdefault('placeholder', field_cfg[name]['placeholder'])

    # ---------- Validaciones ----------

    def clean_username(self):
        username = (self.cleaned_data.get('username') or '').strip()

        if not username:
            raise ValidationError("El nombre de usuario es obligatorio.")

        if not USERNAME_REGEX.match(username):
            raise ValidationError(
                "El nombre de usuario solo puede contener letras y números "
                "(sin espacios ni caracteres especiales)."
            )

        # Unicidad en User
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("Ya existe un usuario con ese nombre.")

        # Unicidad en tu tabla Usuarios (por si acaso)
        if Usuarios.objects.filter(usuario__iexact=username).exists():
            raise ValidationError("Ya existe un registro con este nombre de usuario en el sistema.")

        return username

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip()

        if not email:
            raise ValidationError("El correo electrónico es obligatorio.")

        # Podrías añadir validación extra de formato si quisieras, pero EmailField ya lo hace.

        # Unicidad en User
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Ya existe un usuario con ese correo.")

        # Unicidad en Usuarios (porque el campo correo es unique)
        if Usuarios.objects.filter(correo__iexact=email).exists():
            raise ValidationError("Ya existe un usuario registrado con este correo en el sistema.")

        return email

    def clean_password1(self):
        password1 = self.cleaned_data.get('password1') or ''

        if len(password1) < 6:
            raise ValidationError("La contraseña debe tener al menos 6 caracteres.")
        if len(password1) > 16:
            raise ValidationError("La contraseña no puede tener más de 16 caracteres.")

        return password1

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')

        if password1 and password2 and password1 != password2:
            raise ValidationError("Las contraseñas no coinciden.")

        return cleaned_data

    # ---------- Guardar en User + Usuarios ----------

    def save(self, commit=True):
        """
        Crea el usuario en auth_user y también en la tabla Usuarios.
        """
        username = self.cleaned_data['username']
        email = self.cleaned_data['email']
        password = self.cleaned_data['password1']

        # User de Django (usa hash)
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )

        # Registro espejo en tu tabla Usuarios (guarda contraseña en texto, como tienes ahora)
        Usuarios.objects.create(
            usuario=username,
            correo=email,
            contrasena=password,
            rol="NORMAL",
        )

        return user


class Form_db(forms.ModelForm):
    class Meta:
        model = Personajes_db
        fields = '__all__'
