from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Personajes_db
import random

# -------- Helpers --------
def _rand_personaje():
    c = Personajes_db.objects.count()
    if c == 0:
        return None
    return Personajes_db.objects.all()[random.randint(0, c - 1)]

def _norm(x):
    return str(x or "").strip().lower()

def _cmp(a, b):
    # Verde si es exactamente igual; rojo en caso contrario
    return "ok" if _norm(a) == _norm(b) and a != "" else "miss"

def _pack(p):
    return {
        "id": p.id,
        "nombre": getattr(p, "nombre", "") or "",
        "genero": getattr(p, "genero", "") or "",
        "especie": getattr(p, "especie", "") or "",
        "origen": getattr(p, "origen", "") or "",
        "afiliacion": getattr(p, "afiliacion", "") or "",
        "imagen": getattr(p, "imagen", "") or "",
    }

# -------- Vistas --------
def index(request):
    return render(request, "index.html")

def dragon_ball(request):
    objetivo = _rand_personaje()
    if not objetivo:
        return render(request, "dragon_ball.html", {"no_data": True})
    request.session["answer_id"] = objetivo.id
    return render(request, "dragon_ball.html", {
        "no_data": False,
        "len_nombre": len(objetivo.nombre),
    })

@require_POST
def check_guess(request):
    guess_name = (request.POST.get("guess") or "").strip()
    ans_id = request.session.get("answer_id")

    objetivo_obj = Personajes_db.objects.filter(id=ans_id).first()
    if not objetivo_obj:
        return JsonResponse({"ok": False, "message": "Partida no activa. Recarga la página."}, status=400)

    objetivo = _pack(objetivo_obj)
    guess_obj = Personajes_db.objects.filter(nombre__iexact=guess_name).first()

    # Si no existe el personaje escrito, pintamos todo en rojo con el nombre tipeado
    if not guess_obj:
        row = {
            "imagen": "",
            "nombre": guess_name or "—",
            "genero": "—",
            "especie": "—",
            "origen": "—",
            "afiliacion": "—",
            "status": {
                "nombre": "miss",
                "genero": "miss",
                "especie": "miss",
                "origen": "miss",
                "afiliacion": "miss",
            }
        }
        # No devolvemos panel => no se revela nada
        return JsonResponse({"ok": True, "correct": False, "row": row})

    g = _pack(guess_obj)
    status = {
        "nombre": _cmp(g["nombre"], objetivo["nombre"]),
        "genero": _cmp(g["genero"], objetivo["genero"]),
        "especie": _cmp(g["especie"], objetivo["especie"]),
        "origen": _cmp(g["origen"], objetivo["origen"]),
        "afiliacion": _cmp(g["afiliacion"], objetivo["afiliacion"]),
    }
    correcto = all(v == "ok" for v in status.values())

    row = {
        "imagen": g["imagen"],
        "nombre": g["nombre"],
        "genero": g["genero"],
        "especie": g["especie"],
        "origen": g["origen"],
        "afiliacion": g["afiliacion"],
        "status": status
    }

    # Solo si es correcto, devolvemos el panel (solución)
    resp = {"ok": True, "correct": correcto, "row": row}
    if correcto:
        resp["panel"] = objetivo
        resp["answer"] = objetivo["nombre"]
    return JsonResponse(resp)

def nuevo_personaje(request):
    objetivo = _rand_personaje()
    if not objetivo:
        return JsonResponse({"ok": True, "no_data": True})
    request.session["answer_id"] = objetivo.id
    return JsonResponse({"ok": True, "no_data": False, "len_nombre": len(objetivo.nombre)})

def buscar_nombres(request):
    q = (request.GET.get("q") or "").strip()
    if not q:
        return JsonResponse({"ok": True, "results": []})
    results = (Personajes_db.objects
               .filter(nombre__icontains=q)
               .order_by("nombre")
               .values_list("nombre", flat=True)[:10])
    return JsonResponse({"ok": True, "results": list(results)})
