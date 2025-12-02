from django.shortcuts import render, redirect
from Principal.models import Usuarios
from functools import wraps

def admin_required(view_func):
    @wraps(view_func)
    def wrapper_func(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return render(request, '403.html', {
                'message': "Registrate o inicia sesion primero."
            }, status=403)        
        try:
            usuario_db = Usuarios.objects.get(usuario=request.user.username)
            
            if usuario_db.rol == 'ADMIN':
                return view_func(request, *args, **kwargs)
            else:
                return render(request, '403.html', {
                    'message': f"Acceso no autorizado. Se requiere rol: ADMIN. Tu rol actual es: {usuario_db.rol}"
                }, status=403)
                
        except Usuarios.DoesNotExist:
            return render(request, '403.html', {
                'message': "Usuario no registrado, registrate primero."
            }, status=403)

    return wrapper_func