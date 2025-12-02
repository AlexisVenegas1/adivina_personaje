from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password 
from .forms import UserRegisterForm, Form_db, ConfigForm 
from Principal.models import Usuarios, Partida, Personajes_db, ConfiguracionWeb 
from django.db.models import Count, Avg, Sum, Q
from .decorators import admin_required 
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .services import FlowService 
import uuid 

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
                messages.error(request, 'Ocurrió un error al crear el usuario. Intenta nuevamente.')
        else:
            for field, errors in form.errors.items():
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
            # Sincronizamos el usuario personalizado
            # NOTA: Usamos make_password para guardar la clave segura en tu tabla también
            usuario_custom, created = Usuarios.objects.get_or_create(
                usuario=user.username,
                defaults={
                    'correo': user.email, 
                    'contrasena': make_password(password), # <--- CORRECCIÓN DE SEGURIDAD
                    'rol': 'NORMAL'
                }
            )

            # Si ya existía, actualizamos la contraseña hasheada por si la cambió
            if not created:
                usuario_custom.contrasena = make_password(password)
                usuario_custom.save()

            # Validación de Baneo
            if not usuario_custom.activo:
                messages.error(request, 'Tu cuenta ha sido desactivada por el administrador.')
                return render(request, 'login.html')

            login(request, user)
            
            # Guardamos datos en sesión
            request.session['user_avatar'] = usuario_custom.avatar
            request.session['user_rol'] = usuario_custom.rol

            messages.success(request, f'¡Bienvenido {user.username}!')

            if usuario_custom.rol == 'ADMIN':
                return redirect('dashboard_admin')
            else:
                return redirect('index')
        else:
            messages.error(request, 'Credenciales incorrectas.')

    return render(request, 'login.html')

@login_required
def user_logout(request):
    logout(request)
    messages.success(request, 'Sesión cerrada correctamente.')
    return redirect('index')

# ----------- DASHBOARD ADMIN -----------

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
            return render(request, 'CRUD_agregar_db.html', {'form': form}) # Corregí el nombre del template aquí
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
    messages.success(request, 'Personaje eliminado correctamente.')
    return redirect('crud_ver_db')

# ----------- MÉTRICAS -----------
@admin_required
def dashboard_metrics(request):
    # 1. USUARIOS
    total_usuarios = Usuarios.objects.count()
    vip_users = Usuarios.objects.filter(rol='VIP').count()
    admin_users = Usuarios.objects.filter(rol='ADMIN').count()
    normal_users = total_usuarios - (vip_users + admin_users)
    
    cuentas_habilitadas = Usuarios.objects.filter(activo=True).count()
    cuentas_deshabilitadas = Usuarios.objects.filter(activo=False).count()
    
    # Actividad
    usuarios_activos = Partida.objects.values('usuario').distinct().count()
    usuarios_inactivos = total_usuarios - usuarios_activos

    # 2. PARTIDAS
    total_partidas = Partida.objects.count()
    ganadas = Partida.objects.filter(ganada=True).count()
    perdidas = Partida.objects.filter(ganada=False).count()
    
    win_rate = 0
    if total_partidas > 0:
        win_rate = int((ganadas / total_partidas) * 100)

    # 3. TIEMPOS
    stats_game = Partida.objects.filter(ganada=True).aggregate(
        avg_time=Avg('tiempo_segundos'),
        avg_tries=Avg('intentos')
    )
    avg_time = int(stats_game['avg_time'] or 0)
    avg_tries = round(stats_game['avg_tries'] or 0, 1)

    # --- CORRECCIÓN VISUAL: CÁLCULO DEL PORCENTAJE EN PYTHON ---
    if total_usuarios > 0:
        activos_percent = int((usuarios_activos / total_usuarios) * 100)
    else:
        activos_percent = 0

    context = {
        'total_usuarios': total_usuarios,
        'vip_users': vip_users,
        'normal_users': normal_users,
        'usuarios_activos': usuarios_activos,
        'usuarios_inactivos': usuarios_inactivos,
        'cuentas_habilitadas': cuentas_habilitadas,
        'cuentas_deshabilitadas': cuentas_deshabilitadas,
        
        'activos_percent': activos_percent, # Variable lista para el HTML
        
        'total_partidas': total_partidas,
        'ganadas': ganadas,
        'perdidas': perdidas,
        'win_rate': win_rate,
        
        'avg_time': avg_time,
        'avg_tries': avg_tries,
    }
    return render(request, 'dashboard_metrics.html', context)

# ----------- PERFIL DE USUARIO -----------
@login_required
def profile_view(request):
    # Usamos get_or_create para evitar error si el usuario custom no existe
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
            messages.success(request, 'Avatar actualizado correctamente.')
            return redirect('profile')

    avatars = [f"avatars/{i}.png" for i in range(1, 7)]
    
    total_partidas = Partida.objects.filter(usuario=request.user).count()
    victorias = Partida.objects.filter(usuario=request.user, ganada=True).count()

    context = {
        'perfil': usuario_custom,
        'avatars': avatars,
        'total_partidas': total_partidas,
        'victorias': victorias
    }
    return render(request, 'profile.html', context)

# ----------- GESTIÓN DE USUARIOS (ADMIN) -----------
@admin_required
def manage_users(request):
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        action = request.POST.get('action')
        
        try:
            target_user = Usuarios.objects.get(id=user_id)
            
            # --- CORRECCIÓN BUG: PROTECCIÓN DE ADMIN ---
            if target_user.rol == 'ADMIN':
                messages.error(request, "No puedes modificar a otro Administrador.")
            else:
                if action == 'toggle_status':
                    target_user.activo = not target_user.activo
                    msg = "Usuario activado." if target_user.activo else "Usuario desactivado."
                    target_user.save()
                    messages.success(request, msg)
                    
                elif action == 'toggle_vip':
                    if target_user.rol == 'VIP':
                        target_user.rol = 'NORMAL'
                        msg = "VIP removido."
                    else:
                        target_user.rol = 'VIP'
                        msg = "VIP otorgado."
                    target_user.save()
                    messages.success(request, msg)
            
        except Usuarios.DoesNotExist:
            messages.error(request, "Usuario no encontrado.")
        
        return redirect('manage_users')

    usuarios = Usuarios.objects.all().order_by('-id')
    return render(request, 'manage_users.html', {'usuarios': usuarios})

@admin_required
def api_metrics_data(request):
    """
    Vista oculta que entrega los datos crudos para los gráficos.
    """
    # 1. USUARIOS
    total_usuarios = Usuarios.objects.count()
    vip_users = Usuarios.objects.filter(rol='VIP').count()
    admin_users = Usuarios.objects.filter(rol='ADMIN').count()
    normal_users = total_usuarios - (vip_users + admin_users)
    
    cuentas_habilitadas = Usuarios.objects.filter(activo=True).count()
    cuentas_deshabilitadas = Usuarios.objects.filter(activo=False).count()
    
    # 2. PARTIDAS
    ganadas = Partida.objects.filter(ganada=True).count()
    perdidas = Partida.objects.filter(ganada=False).count()

    # Devolvemos un JSON limpio, sin HTML de por medio
    data = {
        "roles": {
            "vip": vip_users,
            "normal": normal_users,
            "admin": admin_users
        },
        "estado": {
            "habilitadas": cuentas_habilitadas,
            "deshabilitadas": cuentas_deshabilitadas
        },
        "juego": {
            "ganadas": ganadas,
            "perdidas": perdidas
        }
    }
    return JsonResponse(data)

# ----------- PAGO VIP CON FLOW -----------
@login_required
def iniciar_pago_vip(request):
    """
    Crea la orden.
    ESTRATEGIA BLINDADA: Metemos el usuario dentro del ID de la orden.
    Formato: "USERNAME-UUID"
    """
    # Generamos un ID único corto
    unique_hash = str(uuid.uuid4())[:8]
    
    # CABALLO DE TROYA: "Usuario-Hash" (ej: Vegeta-a1b2c3d4)
    # Como tus usuarios son alfanuméricos (sin guiones), el guión es un separador seguro.
    orden_id = f"{request.user.username}-{unique_hash}"
    
    monto = 5000 
    concepto = "Suscripción VIP - Web Adivinanzas"
    email_usuario = request.user.email

    flow = FlowService()
    
    # Ya no dependemos de 'optional', usamos el orden_id modificado
    response = flow.create_order(
        orden_id, 
        concepto, 
        monto, 
        email_usuario
    )

    if "url" in response and "token" in response:
        redirect_url = f"{response['url']}?token={response['token']}"
        return redirect(redirect_url)
    else:
        print("Error Flow:", response)
        messages.error(request, "Error al conectar con la pasarela de pago.")
        return redirect('index')

@csrf_exempt 
def confirmacion_flow(request):
    return JsonResponse({'status': 'ok'})

@csrf_exempt
def retorno_flow(request):
    """
    Recibe el retorno. Extrae el usuario del commerceOrder.
    """
    token = request.POST.get('token')
    flow = FlowService()
    
    try:
        status_data = flow.get_status(token)
        print("DEBUG FLOW:", status_data) # Para que veas que funciona

        if status_data.get('status') == 2: # 2 = Pagado
            
            # RECUPERAR USUARIO DEL ID DE ORDEN
            # El ID viene como "Vegeta-a1b2c3d4"
            commerce_order = status_data.get('commerceOrder')
            
            if not commerce_order or '-' not in commerce_order:
                messages.error(request, "Error crítico: ID de orden inválido.")
                return redirect('index')

            # Cortamos el string en el guión para sacar el nombre
            username_pagador = commerce_order.split('-')[0]

            print(f"DEBUG: Usuario recuperado del ID: {username_pagador}")

            # Actualizamos DB
            usuario_custom, created = Usuarios.objects.get_or_create(
                usuario=username_pagador,
                defaults={
                    'correo': status_data.get('payer'),
                    'rol': 'VIP',
                    'contrasena': 'auth_placeholder'
                }
            )
            
            usuario_custom.rol = 'VIP'
            usuario_custom.save()
            
            return redirect('finish_payment')
            
        else:
            messages.error(request, "El pago no fue aprobado.")
            return redirect('index')
            
    except Exception as e:
        print("ERROR:", e)
        messages.error(request, "Error técnico procesando el pago.")
        return redirect('index')

@login_required
def finish_payment(request):
    """Página final de éxito"""
    try:
        # Forzamos actualización de sesión
        usuario_custom = Usuarios.objects.get(usuario=request.user.username)
        request.session['user_rol'] = usuario_custom.rol
        request.session['user_avatar'] = usuario_custom.avatar
        request.session.modified = True # Importante para asegurar que se guarde
        
        messages.success(request, f"¡Felicidades {request.user.username}! Ahora eres VIP 👑")
    except:
        pass
    return redirect('index')

@admin_required
def site_config_view(request):
    config_obj, created = ConfiguracionWeb.objects.get_or_create(id=1)
    
    if request.method == 'POST':
        form = ConfigForm(request.POST, request.FILES, instance=config_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Configuración actualizada correctamente.")
            return redirect('site_config')
    else:
        form = ConfigForm(instance=config_obj)
    
    return render(request, 'config_site.html', {'form': form})