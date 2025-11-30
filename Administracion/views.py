from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User

from .forms import UserRegisterForm, Form_db
from Principal.models import Usuarios, Personajes_db


# ----------- REGISTRO -----------
def user_register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    user = form.save()
                messages.success(request, f'Usuario {user.username} creado con éxito.')
                login(request, user)
                return redirect('index')
            except Exception as e:
                # Por si algo falla a nivel de BD, que el usuario vea algo
                messages.error(request, 'Ocurrió un error al crear el usuario. Intenta nuevamente.')
        else:
            # Volcar TODOS los errores del formulario en messages
            for field, errors in form.errors.items():
                # field == "__all__" corresponde a errores no asociados a un campo específico
                if field == '__all__':
                    field_name = "Error"
                else:
                    field_name = form.fields[field].label or field
                for error in errors:
                    messages.error(request, f"{field_name}: {error}")
    else:
        form = UserRegisterForm()

    return render(request, 'register.html', {'form': form})


# ----------- AUTENTICACIÓN -----------
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            # Sincronizamos/Obtenemos el usuario de tu tabla
            usuario_custom, created = Usuarios.objects.get_or_create(
                usuario=user.username,
                defaults={
                    'correo': user.email,
                    'contrasena': password,  
                    'rol': 'NORMAL', # Por defecto entran como Normal
                }
            )

            messages.success(request, f'¡Bienvenido {user.username}!')

            # --- AQUÍ ESTÁ LA LÓGICA DE ROLES ---
            if usuario_custom.rol == 'ADMIN':
                return redirect('dashboard_admin') # <--- Redirige al panel privado
            else:
                return redirect('index') # <--- Usuarios normales/VIP van al juego
            # ------------------------------------

        else:
            messages.error(request, 'Credenciales incorrectas.')

    return render(request, 'login.html')

@login_required
def user_logout(request):
    logout(request)
    messages.success(request, 'Sesión cerrada correctamente.')
    return redirect('index')

# ----------- DASHBOARD ADMIN -----------
from .decorators import admin_required 

@admin_required 
def dashboard_admin(request):
    return render(request, 'dashboard.html')

# ----------- CRUD ADMINISTRACIÓN PERSONAJES -----------
@admin_required
def crud_db(request):
    personajes_db = Personajes_db.objects.all()
    return render(request, 'CRUD_ver_db.html', {'personajes_db': personajes_db})

@admin_required 
def agregar_personaje_db(request):
    if request.method == 'POST':
        form = Form_db(request.POST, request.FILES)  
        if form.is_valid():
            form.save()
            messages.success(request, 'Personaje agregado correctamente.')
            return redirect('crud_ver_db')  
        else:
            messages.error(request, 'Revisa los errores del formulario.')
            return render(request, 'agregar_personaje_db.html', {'form': form})
    else:
        form = Form_db()  
        return render(request, 'CRUD_agregar_db.html', {'form': form})

@admin_required
def editar_personaje_db(request, id):
    instancias_personaje_db = get_object_or_404(Personajes_db, id=id)
    if request.method == 'POST':
        form = Form_db(request.POST, request.FILES, instance=instancias_personaje_db)
        if form.is_valid():
            form.save()
            messages.success(request, 'Personaje actualizado correctamente.')
            return redirect('crud_ver_db')
        return render(request, 'CRUD_agregar_db.html', {'form': form})
    else:
        form = Form_db(instance=instancias_personaje_db)
        return render(request, 'CRUD_agregar_db.html', {'form': form})

@admin_required
def eliminar_personaje_db(request, id):
    personaje = get_object_or_404(Personajes_db, id=id)
    personaje.delete()
    messages.success(request, 'personaje eliminado correctamente.')
    return redirect('crud_ver_db')
    