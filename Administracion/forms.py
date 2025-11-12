from django.contrib.auth.forms import UserCreationForm
from django import forms
from django.contrib.auth.models import User

class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(label='Correo electrónico', widget=forms.EmailInput())

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
        labels = {
            'username': 'Nombre de usuario',
            'email': 'Correo electrónico',
            'password1': 'Contraseña',
            'password2': 'Repite la contraseña',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Aplica clase 'input' y placeholders consistentes
        field_cfg = {
            'username':   {'placeholder': 'Tu usuario'},
            'email':      {'placeholder': 'tu@correo.com'},
            'password1':  {'placeholder': '••••••••'},
            'password2':  {'placeholder': 'Repite tu contraseña'},
        }

        for name, field in self.fields.items():
            classes = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = (classes + ' input').strip()
            if name in field_cfg:
                field.widget.attrs.setdefault('placeholder', field_cfg[name]['placeholder'])
