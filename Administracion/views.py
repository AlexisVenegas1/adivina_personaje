from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.contrib.auth.models import User

from .forms import UserRegisterForm
from Principal.models import Usuarios


# ----------- REGISTRO -----------
def user_register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                # Crea el usuario de Django
                user = form.save(commit=False)
                user.save()

                # Guarda en tu tabla "Usuarios"
                Usuarios.objects.create(
                    usuario=user.username,
                    correo=user.email,
                    contrasena=form.cleaned_data.get('password1'),
                    rol="NORMAL",
                )

            messages.success(request, f'Usuario {user.username} creado con éxito.')
            login(request, user)
            return redirect('index')
        else:
            messages.error(request, 'Por favor corrige los errores del formulario.')
    else:
        form = UserRegisterForm()

    return render(request, 'register.html', {'form': form})


# ----------- LOGIN -----------
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            # Sincroniza con Usuarios si no existe
            Usuarios.objects.update_or_create(
                usuario=user.username,
                defaults={
                    'correo': user.email,
                    'contrasena': password,  # almacena texto, igual que tu modelo
                    'rol': 'NORMAL',
                }
            )

            messages.success(request, f'¡Bienvenido {user.username}!')
            return redirect('index')
        else:
            messages.error(request, 'Nombre de usuario o contraseña incorrectos.')

    return render(request, 'login.html')


# ----------- LOGOUT -----------
@login_required
def user_logout(request):
    logout(request)
    messages.success(request, 'Sesión cerrada correctamente.')
    return redirect('index')
