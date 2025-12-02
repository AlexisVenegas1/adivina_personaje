from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_POST
import random
import time
from .models import Personajes_db, Partida, IntentoDetalle, Usuarios

# -------- Helpers --------
def _rand_personaje():
    c = Personajes_db.objects.count()
    if c == 0:
        return None
    return Personajes_db.objects.all()[random.randint(0, c - 1)]

def _norm(x):
    return str(x or "").strip().lower()

def _cmp(a, b):
    return "ok" if _norm(a) == _norm(b) and a != "" else "miss"

def _pack(p):
    img_obj = getattr(p, "imagen", None)
    img_url = ""
    if img_obj and hasattr(img_obj, 'url'):
        try:
            img_url = img_obj.url
        except ValueError:
            img_url = ""

    return {
        "id": p.id,
        "nombre": getattr(p, "nombre", "") or "",
        "genero": getattr(p, "genero", "") or "",
        "especie": getattr(p, "especie", "") or "",
        "origen": getattr(p, "origen", "") or "",
        "afiliacion": getattr(p, "afiliacion", "") or "",
        # --- NUEVOS CAMPOS ---
        "primera_aparicion": getattr(p, "primera_aparicion", "") or "Desconocido",
        "color_pelo": getattr(p, "color_pelo", "") or "Desconocido",
        # ---------------------
        "imagen": img_url,
    }

# -------- Vistas del Juego --------
def index(request):
    return render(request, "index.html")

def dragon_ball(request):
    if not request.user.is_authenticated:
        return render(request, "dragon_ball.html", {"locked": True})

    objetivo = _rand_personaje()
    if not objetivo:
        return render(request, "dragon_ball.html", {"no_data": True})
    
    # INICIO DE PARTIDA
    request.session["answer_id"] = objetivo.id
    request.session["intentos"] = 0
    request.session["start_time"] = time.time()
    request.session["revealed_attrs"] = [] 

    # === LÓGICA VIP: SCOUTER DE DIFICULTAD ===
    dificultad = None
    # Verificamos si en la sesión está guardado el rol, sino asumimos normal
    user_rol = request.session.get('user_rol', 'NORMAL')
    
    if user_rol in ['VIP', 'ADMIN']:
        total_jugado = Partida.objects.filter(personaje=objetivo).count()
        if total_jugado > 0:
            ganadas = Partida.objects.filter(personaje=objetivo, ganada=True).count()
            porcentaje = int((ganadas / total_jugado) * 100)
            
            if porcentaje >= 80: dificultad = "Insecto 🐛 (Muy Fácil)"
            elif porcentaje >= 50: dificultad = "Guerrero 🥋 (Normal)"
            elif porcentaje >= 20: dificultad = "Elite 🔥 (Difícil)"
            else: dificultad = "Dios de la Destrucción ⚛️ (Extremo)"
        else:
            dificultad = "Desconocido ❓ (Sé el primero)"

    return render(request, "dragon_ball.html", {
        "no_data": False,
        "locked": False,
        "len_nombre": len(objetivo.nombre),
        "dificultad_vip": dificultad,
    })

@require_POST
def check_guess(request):
    if not request.user.is_authenticated:
        return JsonResponse({"ok": False, "message": "Debes iniciar sesión."})

    guess_name = (request.POST.get("guess") or "").strip()
    ans_id = request.session.get("answer_id")

    objetivo_obj = Personajes_db.objects.filter(id=ans_id).first()
    if not objetivo_obj:
        return JsonResponse({"ok": False, "message": "Partida caducada. Recarga."}, status=400)

    guess_obj = Personajes_db.objects.filter(nombre__iexact=guess_name).first()
    
    if not guess_obj:
        return JsonResponse({
            "ok": False, 
            "message": f"'{guess_name}' no existe en la base de datos."
        })

    intentos = request.session.get("intentos", 0) + 1
    request.session["intentos"] = intentos

    objetivo = _pack(objetivo_obj)
    g = _pack(guess_obj)
    
    # COMPARACIÓN EXTENDIDA
    status = {
        "nombre": _cmp(g["nombre"], objetivo["nombre"]),
        "genero": _cmp(g["genero"], objetivo["genero"]),
        "especie": _cmp(g["especie"], objetivo["especie"]),
        "origen": _cmp(g["origen"], objetivo["origen"]),
        "afiliacion": _cmp(g["afiliacion"], objetivo["afiliacion"]),
        "primera_aparicion": _cmp(g["primera_aparicion"], objetivo["primera_aparicion"]),
        "color_pelo": _cmp(g["color_pelo"], objetivo["color_pelo"]),
    }
    
    # Revelado Inteligente
    revealed_list = request.session.get("revealed_attrs", [])
    for key, val in status.items():
        if val == "ok" and key not in revealed_list:
            revealed_list.append(key)
    request.session["revealed_attrs"] = revealed_list

    correcto = all(v == "ok" for v in status.values())

    if correcto:
        start_time = request.session.get("start_time", time.time())
        duration = int(time.time() - start_time)
        
        p = Partida.objects.create(
            usuario=request.user,
            personaje=objetivo_obj,
            intentos=intentos,
            ganada=True,
            tiempo_segundos=duration
        )
        IntentoDetalle.objects.create(partida=p, personaje_intento=guess_obj, es_correcto=True)

    row = {
        "imagen": g["imagen"],
        "nombre": g["nombre"],
        "genero": g["genero"],
        "especie": g["especie"],
        "origen": g["origen"],
        "afiliacion": g["afiliacion"],
        "primera_aparicion": g["primera_aparicion"],
        "color_pelo": g["color_pelo"],
        "status": status
    }

    resp = {"ok": True, "correct": correcto, "row": row, "intentos": intentos}
    if correcto:
        resp["panel"] = objetivo
        resp["answer"] = objetivo["nombre"]
        
    return JsonResponse(resp)

def nuevo_personaje(request):
    if not request.user.is_authenticated:
        return JsonResponse({"ok": False})
    
    objetivo = _rand_personaje()
    if not objetivo:
        return JsonResponse({"ok": True, "no_data": True})
    
    request.session["answer_id"] = objetivo.id
    request.session["intentos"] = 0 
    request.session["start_time"] = time.time()
    request.session["revealed_attrs"] = []
    
    return JsonResponse({"ok": True, "no_data": False, "len_nombre": len(objetivo.nombre)})

@require_POST
def rendicion(request):
    if not request.user.is_authenticated:
        return JsonResponse({"ok": False})

    ans_id = request.session.get("answer_id")
    if not ans_id:
        return JsonResponse({"ok": False, "message": "No hay partida activa."})

    objetivo_obj = Personajes_db.objects.filter(id=ans_id).first()
    if not objetivo_obj:
        return JsonResponse({"ok": False})

    start_time = request.session.get("start_time", time.time())
    duration = int(time.time() - start_time)
    intentos = request.session.get("intentos", 0)

    Partida.objects.create(
        usuario=request.user,
        personaje=objetivo_obj,
        intentos=intentos,
        ganada=False,
        tiempo_segundos=duration
    )

    objetivo = _pack(objetivo_obj)
    request.session["answer_id"] = None
    
    return JsonResponse({"ok": True, "panel": objetivo})

def buscar_nombres(request):
    q = (request.GET.get("q") or "").strip()
    if not q:
        return JsonResponse({"ok": True, "results": []})
    results = (Personajes_db.objects
               .filter(nombre__icontains=q)
               .order_by("nombre")
               .values_list("nombre", flat=True)[:10])
    return JsonResponse({"ok": True, "results": list(results)})

def terms_view(request):
    return render(request, "terms.html")

def privacy_view(request):
    return render(request, "privacy.html")

@require_POST
def get_hint(request):
    if not request.user.is_authenticated:
        return JsonResponse({"ok": False, "message": "Debes iniciar sesión"})
    
    try:
        usuario_custom = Usuarios.objects.get(usuario=request.user.username)
        if usuario_custom.rol not in ['VIP', 'ADMIN']:
             return JsonResponse({"ok": False, "message": "Esta función es exclusiva para miembros VIP 💎"})
    except Usuarios.DoesNotExist:
        return JsonResponse({"ok": False, "message": "Error de usuario"})

    ans_id = request.session.get("answer_id")
    if not ans_id:
        return JsonResponse({"ok": False, "message": "No hay partida activa"})

    objetivo = Personajes_db.objects.filter(id=ans_id).first()
    if not objetivo:
        return JsonResponse({"ok": False})

    # Lista ampliada de pistas
    campos_posibles = ['genero', 'especie', 'origen', 'afiliacion', 'primera_aparicion', 'color_pelo']
    revelados = request.session.get("revealed_attrs", [])
    
    campos_disponibles = [c for c in campos_posibles if c not in revelados]
    
    if not campos_disponibles:
        return JsonResponse({"ok": False, "message": "¡Ya has descubierto todas las pistas posibles!"})

    campo_elegido = random.choice(campos_disponibles)
    valor = getattr(objetivo, campo_elegido)
    
    revelados.append(campo_elegido)
    request.session["revealed_attrs"] = revelados

    return JsonResponse({
        "ok": True,
        "campo": campo_elegido, 
        "valor": valor
    })

def vip_info_view(request):
    return render(request, "vip_info.html")