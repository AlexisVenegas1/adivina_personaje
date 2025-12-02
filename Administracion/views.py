from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Avg
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password 
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .forms import UserRegisterForm, Form_db, ConfigForm 
from Principal.models import Usuarios, Partida, Personajes_db, ConfiguracionWeb 
from .decorators import admin_required 
from .services import FlowService 
import uuid 

# ==========================================
# GESTIÓN DE ACCESO (Auth)
# ==========================================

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
            except Exception:
                messages.error(request, 'Error al crear usuario. Intenta nuevamente.')
        else:
            # Mostramos el primer error que encontremos para no saturar
            for _, errors in form.errors.items():
                for error in errors:
                    messages.error(request, error)
    else:
        form = UserRegisterForm()

    return render(request, 'register.html', {'form': form})

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        
        user = authenticate(request, username=username, password=password)

        if user is not None:
            # Sincronizamos o creamos el perfil extendido
            usuario_custom, created = Usuarios.objects.get_or_create(
                usuario=user.username,
                defaults={
                    'correo': user.email, 
                    'contrasena': make_password(password),
                    'rol': 'NORMAL'
                }
            )

            # Actualizamos la pass en nuestra tabla por si la cambió
            if not created:
                usuario_custom.contrasena = make_password(password)
                usuario_custom.save()

            # Candado: Si está baneado, no entra
            if not usuario_custom.activo:
                messages.error(request, 'Tu cuenta ha sido desactivada por administración.')
                return render(request, 'login.html')

            login(request, user)
            
            # Guardamos datos clave en sesión para acceso rápido (Avatar/Rol)
            request.session['user_avatar'] = usuario_custom.avatar
            request.session['user_rol'] = usuario_custom.rol

            messages.success(request, f'¡Bienvenido {user.username}!')
            return redirect('dashboard_admin') if usuario_custom.rol == 'ADMIN' else redirect('index')
        else:
            messages.error(request, 'Credenciales incorrectas.')

    return render(request, 'login.html')

@login_required
def user_logout(request):
    logout(request)
    messages.success(request, 'Sesión cerrada.')
    return redirect('index')

@login_required
def profile_view(request):
    # Perfil del usuario (Avatar y datos)
    usuario_custom, _ = Usuarios.objects.get_or_create(
        usuario=request.user.username,
        defaults={'correo': request.user.email}
    )
    
    if request.method == 'POST':
        nuevo_avatar = request.POST.get('avatar_option')
        if nuevo_avatar:
            usuario_custom.avatar = nuevo_avatar
            usuario_custom.save()
            request.session['user_avatar'] = nuevo_avatar
            messages.success(request, 'Avatar actualizado.')
            return redirect('profile')

    # Generamos la lista de avatares disponibles (1.png a 6.png)
    avatars = [f"avatars/{i}.png" for i in range(1, 7)]
    
    # Stats personales simples
    total_partidas = Partida.objects.filter(usuario=request.user).count()
    victorias = Partida.objects.filter(usuario=request.user, ganada=True).count()

    context = {
        'perfil': usuario_custom,
        'avatars': avatars,
        'total_partidas': total_partidas,
        'victorias': victorias
    }
    return render(request, 'profile.html', context)


# ==========================================
# PANEL DE ADMINISTRACIÓN
# ==========================================

@admin_required 
def dashboard_admin(request):
    return render(request, 'dashboard.html')

@admin_required
def site_config_view(request):
    # Configuración Singleton (ID=1 siempre)
    config_obj, _ = ConfiguracionWeb.objects.get_or_create(id=1)
    
    if request.method == 'POST':
        form = ConfigForm(request.POST, request.FILES, instance=config_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Configuración guardada.")
            return redirect('site_config')
    else:
        form = ConfigForm(instance=config_obj)
    
    return render(request, 'config_site.html', {'form': form})

@admin_required
def manage_users(request):
    # Panel para Banear / Dar VIP
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        action = request.POST.get('action')
        
        try:
            target = Usuarios.objects.get(id=user_id)
            
            # Protección: No tocar a otros admins
            if target.rol == 'ADMIN':
                messages.error(request, "No puedes modificar a un Administrador.")
            else:
                if action == 'toggle_status':
                    target.activo = not target.activo
                    msg = "Usuario activado." if target.activo else "Usuario bloqueado."
                    target.save()
                    messages.success(request, msg)
                    
                elif action == 'toggle_vip':
                    target.rol = 'NORMAL' if target.rol == 'VIP' else 'VIP'
                    msg = f"Rol cambiado a {target.rol}."
                    target.save()
                    messages.success(request, msg)
            
        except Usuarios.DoesNotExist:
            messages.error(request, "Usuario no encontrado.")
        
        return redirect('manage_users')

    usuarios = Usuarios.objects.all().order_by('-id')
    return render(request, 'manage_users.html', {'usuarios': usuarios})


# ==========================================
# CRUD DE PERSONAJES
# ==========================================

@admin_required
def crud_db(request):
    personajes = Personajes_db.objects.all()
    return render(request, 'CRUD_ver_db.html', {'personajes_db': personajes})

@admin_required 
def agregar_personaje_db(request):
    if request.method == 'POST':
        form = Form_db(request.POST, request.FILES)  
        if form.is_valid():
            form.save()
            messages.success(request, 'Personaje creado.')
            return redirect('crud_ver_db')  
        else:
            messages.error(request, 'Error en el formulario.')
    else:
        form = Form_db()
    return render(request, 'CRUD_agregar_db.html', {'form': form})

@admin_required
def editar_personaje_db(request, id):
    personaje = get_object_or_404(Personajes_db, id=id)
    if request.method == 'POST':
        form = Form_db(request.POST, request.FILES, instance=personaje)
        if form.is_valid():
            form.save()
            messages.success(request, 'Personaje actualizado.')
            return redirect('crud_ver_db')
    else:
        form = Form_db(instance=personaje)
    return render(request, 'CRUD_agregar_db.html', {'form': form})

@admin_required
def eliminar_personaje_db(request, id):
    personaje = get_object_or_404(Personajes_db, id=id)
    personaje.delete()
    messages.success(request, 'Personaje eliminado.')
    return redirect('crud_ver_db')


# ==========================================
# MÉTRICAS Y ANALÍTICA
# ==========================================

@admin_required
def dashboard_metrics(request):
    # Calculamos totales básicos para las tarjetas KPI
    total_users = Usuarios.objects.count()
    total_games = Partida.objects.count()
    
    # Win Rate Global
    ganadas = Partida.objects.filter(ganada=True).count()
    win_rate = int((ganadas / total_games) * 100) if total_games > 0 else 0

    # Tiempos promedio (solo de victorias)
    stats = Partida.objects.filter(ganada=True).aggregate(
        avg_time=Avg('tiempo_segundos'),
        avg_tries=Avg('intentos')
    )
    
    context = {
        'total_usuarios': total_users,
        'total_partidas': total_games,
        'win_rate': win_rate,
        'avg_time': int(stats['avg_time'] or 0),
        'avg_tries': round(stats['avg_tries'] or 0, 1),
        
        # Datos necesarios para el render inicial del gráfico
        'usuarios_activos': Partida.objects.values('usuario').distinct().count(),
        'usuarios_inactivos': total_users - Partida.objects.values('usuario').distinct().count(),
    }
    return render(request, 'dashboard_metrics.html', context)

@admin_required
def api_metrics_data(request):
    """ API JSON para alimentar los gráficos Chart.js sin ensuciar el HTML """
    
    # Conteo de Roles
    vip = Usuarios.objects.filter(rol='VIP').count()
    admin = Usuarios.objects.filter(rol='ADMIN').count()
    normal = Usuarios.objects.count() - (vip + admin)
    
    # Estado de Cuentas
    habilitadas = Usuarios.objects.filter(activo=True).count()
    deshabilitadas = Usuarios.objects.filter(activo=False).count()
    
    # Resultados de Juego
    ganadas = Partida.objects.filter(ganada=True).count()
    perdidas = Partida.objects.filter(ganada=False).count()

    return JsonResponse({
        "roles": {"vip": vip, "normal": normal, "admin": admin},
        "estado": {"habilitadas": habilitadas, "deshabilitadas": deshabilitadas},
        "juego": {"ganadas": ganadas, "perdidas": perdidas}
    })


# ==========================================
# PASARELA DE PAGOS (Flow)
# ==========================================

@login_required
def iniciar_pago_vip(request):
    """ Crea la orden en Flow usando la estrategia 'Caballo de Troya' para el usuario """
    
    # ID único compuesto: "Usuario-UUID" para recuperarlo en el retorno
    orden_id = f"{request.user.username}-{str(uuid.uuid4())[:8]}"
    
    flow = FlowService()
    response = flow.create_order(
        commerce_order=orden_id, 
        subject="Suscripción VIP - Web Adivinanzas", 
        amount=5000, 
        email=request.user.email
    )

    if "url" in response and "token" in response:
        return redirect(f"{response['url']}?token={response['token']}")
    else:
        messages.error(request, "Error conectando con Webpay. Intenta más tarde.")
        return redirect('index')

@csrf_exempt 
def confirmacion_flow(request):
    # Webhook: Flow nos avisa por detrás. En local no llega, pero en prod es vital.
    return JsonResponse({'status': 'ok'})

@csrf_exempt
def retorno_flow(request):
    """ El usuario vuelve de Webpay. Validamos el pago y damos el VIP. """
    token = request.POST.get('token')
    flow = FlowService()
    
    try:
        status = flow.get_status(token)
        
        # Status 2 = Pagado Exitoso
        if status.get('status') == 2:
            
            # Recuperamos usuario del ID de orden
            order_id = status.get('commerceOrder')
            if not order_id or '-' not in order_id:
                raise ValueError("ID de orden inválido")

            username_pagador = order_id.split('-')[0]

            # Activamos VIP en la base de datos
            user_custom, _ = Usuarios.objects.get_or_create(
                usuario=username_pagador,
                defaults={'correo': status.get('payer'), 'rol': 'VIP', 'contrasena': 'auth_placeholder'}
            )
            user_custom.rol = 'VIP'
            user_custom.save()
            
            return redirect('finish_payment')
            
        else:
            messages.error(request, "Pago rechazado o anulado.")
            return redirect('index')
            
    except Exception:
        messages.error(request, "Error técnico validando el pago.")
        return redirect('index')

@login_required
def finish_payment(request):
    """ Pantalla de éxito y refresco de sesión """
    try:
        u = Usuarios.objects.get(usuario=request.user.username)
        request.session['user_rol'] = u.rol
        request.session['user_avatar'] = u.avatar
        messages.success(request, f"¡Felicidades {u.usuario}! Ahora eres VIP 👑")
    except:
        pass
    return redirect('index')