from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
import random
import time

from .models import Personajes_db, Partida, IntentoDetalle, Usuarios, ConfiguracionWeb

# ==============================================================================
# HELPERS Y UTILIDADES
# ==============================================================================

def _rand_personaje():
    """Selecciona un personaje aleatorio de la base de datos."""
    count = Personajes_db.objects.count()
    if count == 0: return None
    return Personajes_db.objects.all()[random.randint(0, count - 1)]

def _norm(x):
    """Normaliza cadenas para comparación insensible a mayúsculas/espacios."""
    return str(x or "").strip().lower()

def _cmp(a, b):
    """Compara dos atributos: ok (verde) o miss (rojo)."""
    return "ok" if _norm(a) == _norm(b) and a != "" else "miss"

def _pack(p):
    """Empaqueta un personaje en un diccionario seguro para JSON."""
    img_url = ""
    if p.imagen and hasattr(p.imagen, 'url'):
        try: img_url = p.imagen.url
        except ValueError: pass

    return {
        "id": p.id,
        "nombre": getattr(p, "nombre", "") or "",
        "genero": getattr(p, "genero", "") or "",
        "especie": getattr(p, "especie", "") or "",
        "origen": getattr(p, "origen", "") or "",
        "afiliacion": getattr(p, "afiliacion", "") or "",
        "primera_aparicion": getattr(p, "primera_aparicion", "") or "Desconocido",
        "color_pelo": getattr(p, "color_pelo", "") or "Desconocido",
        "imagen": img_url,
    }


# ==============================================================================
# VISTAS PÚBLICAS (Home, Legales, Contacto)
# ==============================================================================

def index(request):
    return render(request, "index.html")

def vip_info_view(request):
    return render(request, "vip_info.html")

def terms_view(request):
    return render(request, "terms.html")

def privacy_view(request):
    return render(request, "privacy.html")

def contact_view(request):
    if request.method == 'POST':
        nombre = request.POST.get('name', '').strip()
        email_usuario = request.POST.get('email', '').strip()
        mensaje = request.POST.get('message', '').strip()

        if nombre and email_usuario and mensaje:
            try:
                # Obtener email destino desde configuración o settings
                config = ConfiguracionWeb.objects.first()
                destinatario = config.email_contacto if config else settings.EMAIL_HOST_USER
                
                asunto = f"Nuevo mensaje de contacto: {nombre}"
                cuerpo = f"Remitente: {nombre} <{email_usuario}>\n\nMensaje:\n{mensaje}"
                
                send_mail(
                    asunto, 
                    cuerpo, 
                    settings.EMAIL_HOST_USER, # Desde (Tu correo)
                    [destinatario],           # Para (Admin)
                    fail_silently=False,
                )
                messages.success(request, "¡Mensaje enviado! Te responderemos pronto.")
            except Exception:
                messages.error(request, "Error al enviar el correo. Verifica tu configuración SMTP.")
        else:
            messages.error(request, "Completa todos los campos.")
            
    return redirect('index')


# ==============================================================================
# LÓGICA DEL JUEGO
# ==============================================================================

def dragon_ball(request):
    """Vista principal del juego. Inicializa la partida."""
    if not request.user.is_authenticated:
        return render(request, "dragon_ball.html", {"locked": True})

    objetivo = _rand_personaje()
    if not objetivo:
        return render(request, "dragon_ball.html", {"no_data": True})
    
    # Inicializar sesión
    request.session["answer_id"] = objetivo.id
    request.session["intentos"] = 0
    request.session["start_time"] = time.time()
    request.session["revealed_attrs"] = [] 

    # Scouter de Dificultad (VIP)
    dificultad = None
    user_rol = request.session.get('user_rol', 'NORMAL')
    
    if user_rol in ['VIP', 'ADMIN']:
        total = Partida.objects.filter(personaje=objetivo).count()
        if total > 0:
            wins = Partida.objects.filter(personaje=objetivo, ganada=True).count()
            ratio = int((wins / total) * 100)
            
            if ratio >= 80: dificultad = "Insecto 🐛 (Muy Fácil)"
            elif ratio >= 50: dificultad = "Guerrero 🥋 (Normal)"
            elif ratio >= 20: dificultad = "Elite 🔥 (Difícil)"
            else: dificultad = "Dios de la Destrucción ⚛️ (Extremo)"
        else:
            dificultad = "Desconocido ❓ (Sé el primero)"

    return render(request, "dragon_ball.html", {
        "no_data": False,
        "locked": False,
        "len_nombre": len(objetivo.nombre),
        "dificultad_vip": dificultad,
    })


def nuevo_personaje(request):
    """AJAX: Reinicia partida sin recargar."""
    if not request.user.is_authenticated: return JsonResponse({"ok": False})
    
    objetivo = _rand_personaje()
    if not objetivo: return JsonResponse({"ok": True, "no_data": True})
    
    request.session["answer_id"] = objetivo.id
    request.session["intentos"] = 0 
    request.session["start_time"] = time.time()
    request.session["revealed_attrs"] = []
    
    return JsonResponse({"ok": True, "no_data": False, "len_nombre": len(objetivo.nombre)})


@require_POST
def check_guess(request):
    """AJAX: Procesa intento y devuelve feedback."""
    if not request.user.is_authenticated:
        return JsonResponse({"ok": False, "message": "Sesión expirada."})

    guess_name = (request.POST.get("guess") or "").strip()
    ans_id = request.session.get("answer_id")

    target_obj = Personajes_db.objects.filter(id=ans_id).first()
    if not target_obj:
        return JsonResponse({"ok": False, "message": "Partida no encontrada."}, status=400)

    guess_obj = Personajes_db.objects.filter(nombre__iexact=guess_name).first()
    if not guess_obj:
        return JsonResponse({"ok": False, "message": f"'{guess_name}' no existe en la base de datos."})

    intentos = request.session.get("intentos", 0) + 1
    request.session["intentos"] = intentos

    target_data = _pack(target_obj)
    guess_data = _pack(guess_obj)
    
    status = {
        k: _cmp(guess_data[k], target_data[k]) 
        for k in ["nombre", "genero", "especie", "origen", "afiliacion", "primera_aparicion", "color_pelo"]
    }
    
    # Pistas Inteligentes: Guardar lo descubierto
    revealed = request.session.get("revealed_attrs", [])
    for k, v in status.items():
        if v == "ok" and k not in revealed:
            revealed.append(k)
    request.session["revealed_attrs"] = revealed

    is_win = all(v == "ok" for v in status.values())

    if is_win:
        duration = int(time.time() - request.session.get("start_time", time.time()))
        p = Partida.objects.create(
            usuario=request.user,
            personaje=target_obj,
            intentos=intentos,
            ganada=True,
            tiempo_segundos=duration
        )
        IntentoDetalle.objects.create(partida=p, personaje_intento=guess_obj, es_correcto=True)

    response = {
        "ok": True, 
        "correct": is_win, 
        "intentos": intentos,
        "row": {**guess_data, "status": status}
    }
    
    if is_win:
        response["panel"] = target_data
        
    return JsonResponse(response)


@require_POST
def rendicion(request):
    """AJAX: Rendirse y ver solución."""
    if not request.user.is_authenticated: return JsonResponse({"ok": False})

    ans_id = request.session.get("answer_id")
    target_obj = Personajes_db.objects.filter(id=ans_id).first()
    
    if target_obj:
        duration = int(time.time() - request.session.get("start_time", time.time()))
        Partida.objects.create(
            usuario=request.user,
            personaje=target_obj,
            intentos=request.session.get("intentos", 0),
            ganada=False,
            tiempo_segundos=duration
        )
        return JsonResponse({"ok": True, "panel": _pack(target_obj)})
        
    return JsonResponse({"ok": False})


@require_POST
def get_hint(request):
    """AJAX: Pista VIP."""
    if not request.user.is_authenticated: return JsonResponse({"ok": False})
    
    try:
        u = Usuarios.objects.get(usuario=request.user.username)
        if u.rol not in ['VIP', 'ADMIN']:
             return JsonResponse({"ok": False, "message": "Función exclusiva VIP 💎"})
    except:
        return JsonResponse({"ok": False, "message": "Error de usuario"})

    ans_id = request.session.get("answer_id")
    target_obj = Personajes_db.objects.filter(id=ans_id).first()
    if not target_obj: return JsonResponse({"ok": False})

    all_fields = ['genero', 'especie', 'origen', 'afiliacion', 'primera_aparicion', 'color_pelo']
    revealed = request.session.get("revealed_attrs", [])
    available = [f for f in all_fields if f not in revealed]
    
    if not available:
        return JsonResponse({"ok": False, "message": "¡Ya descubriste todo!"})

    choice = random.choice(available)
    revealed.append(choice)
    request.session["revealed_attrs"] = revealed

    return JsonResponse({
        "ok": True,
        "campo": choice, 
        "valor": getattr(target_obj, choice)
    })


def buscar_nombres(request):
    """AJAX: Autocompletado."""
    q = (request.GET.get("q") or "").strip()
    if not q: return JsonResponse({"ok": True, "results": []})
    
    results = (Personajes_db.objects
               .filter(nombre__icontains=q)
               .order_by("nombre")
               .values_list("nombre", flat=True)[:10])
               
    return JsonResponse({"ok": True, "results": list(results)})