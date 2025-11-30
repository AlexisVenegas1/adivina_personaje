# Administracion/decorators.py
from django.shortcuts import redirect
from Principal.models import Usuarios

def admin_required(view_func):
    def wrapper_func(request, *args, **kwargs):
        # 1. Verificar si está logueado en Django
        if not request.user.is_authenticated:
            return redirect('login')
        
        # 2. Verificar su rol en tu tabla personalizada
        try:
            # Buscamos al usuario en TU tabla por su username
            usuario_db = Usuarios.objects.get(usuario=request.user.username)
            
            if usuario_db.rol == 'ADMIN':
                return view_func(request, *args, **kwargs)
            else:
                # Si es VIP o NORMAL, lo mandamos al inicio (o página de error)
                return redirect('index')
                
        except Usuarios.DoesNotExist:
            return redirect('login')

    return wrapper_func