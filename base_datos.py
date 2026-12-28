"""Consulta local de fichas revisadas y, opcionalmente, del texto oficial."""
import json
import re
import unicodedata
from datetime import date
from pathlib import Path

if __package__:
    from .recuperar import seleccionar
else:
    from recuperar import seleccionar

RAIZ = Path(__file__).resolve().parent
DATOS = json.loads((RAIZ / "catalogo.json").read_text(encoding="utf8"))
FUENTES = DATOS["fuentes"]
INDICE = RAIZ / "textos.local.json"
PORTAL = "https://www.us.es/laUS/secretaria-general/normativas"


def palabras(texto):
    limpio = unicodedata.normalize("NFD", texto.lower())
    limpio = "".join(c for c in limpio if not unicodedata.combining(c))
    return set(re.findall(r"[a-z0-9]+", limpio))


def aviso(hoy=None):
    if (hoy or date.today()).isoformat() >= DATOS["revisar"]:
        return "Revisión pendiente. Consulta la versión aplicable en " + PORTAL
    return ""


def buscar(pregunta, filtro="todas"):
    q = palabras(pregunta)
    if {"30", "creditos"} <= q:
        q.add("permanencia")
    if q & {"compensar", "compensacion", "compensatoria", "compensatorio", "compensarme"}:
        q.add("compensacion")
        if filtro == "todas":
            filtro = "comp"
    if {"no", "presento"} <= q:
        q.add("presentado")
    for variantes, termino in [
        ({"solapamiento", "solapan", "coincidencia", "pisan"}, "coinciden"),
        ({"reclamar", "reclamacion", "impugnar", "apelar", "recurro", "reclamo", "recurrir"}, "apelacion"),
        ({"reviso", "revisar", "revision", "revisan"}, "revision"),
        ({"convalidacion", "convalidaciones"}, "reconocimiento"),
        ({"publican", "publicacion", "publicar", "publicarse"}, "publicar"),
        ({"np"}, "presentado"),
        ({"compensarme"}, "compensacion"),
    ]:
        if q & variantes:
            q.add(termino)
    if "nombre" in q and q & {"tfg", "tfm", "tfe"} and not q & {"sentido", "legal"}:
        return []
    if "honor" in q and filtro == "todas":
        filtro = "eva"
    if "nombre" in q and filtro == "todas":
        filtro = "nombre"
    ranking = []
    for ficha in DATOS["fichas"]:
        if filtro not in ("todas", ficha["fuente"]):
            continue
        if "apelacion" in q and q & {"tfg", "tfm", "tfe"} and ficha["fuente"] != "tfg":
            continue
        if ficha["fuente"] == "comp" and filtro != "comp":
            continue
        if ficha["fuente"] == "ets" and not q & {"etsii", "adjudicacion", "oficio"}:
            continue
        if ficha["fuente"] == "nombre" and "nombre" not in q and filtro != "nombre":
            continue
        claves = palabras(ficha["claves"])
        comunes = q & claves
        fuertes = comunes - set("no mismo dia dos curso fecha cuando plazo examen examenes "
                                 "primera segunda primero trabajo solicitud creditos ultima "
                                 "asignatura evaluacion nota notas practica practicas master "
                                 "presento cuantas menos diez centro oficio".split())
        if not fuertes and len(comunes) < 2:
            continue
        puntos = len(comunes) + len(fuertes)
        if ficha["fuente"] == "comp" and comunes & {"plazo", "cuando", "solicitud", "solicitar"}:
            puntos += 3
        if ficha["fuente"] == "comp" and comunes & {"tfg", "master", "optativa", "practicas"}:
            puntos += 4
        if "presentado" in comunes or "gracia" in comunes:
            puntos += 5
        if "coinciden" in comunes or {"mismo", "dia"} <= comunes:
            puntos += 4
        if comunes & {"tfg", "tfm"} and "apelacion" in comunes:
            puntos += 4
        ranking.append((puntos, ficha))
    ranking.sort(key=lambda par: -par[0])
    return [f for p, f in ranking[:2] if p >= ranking[0][0] - 1]


def responder(pregunta, filtro="todas"):
    if aviso():
        return aviso()
    cursos = re.findall(r"\b(20\d\d)\s*[/–-]\s*(\d{2,4})\b", pregunta)
    if any(a != "2026" or b not in ("27", "2027") for a, b in cursos):
        return "Solo hay fichas del curso 2026/27. Consulta " + PORTAL
    bloques = []
    for ficha in buscar(pregunta, filtro):
        fuente = FUENTES[ficha["fuente"]]
        bloques.append(f'{ficha["tema"]}\n{ficha["resumen"]}\n'
                       f'{fuente["titulo"]} · {ficha["articulo"]}\n{fuente["url"]}')
    if not bloques:
        return ("Sin coincidencia fiable en el filtro " + filtro +
                ". Consulta /normativas o prueba /texto con palabras clave.\n" + PORTAL)
    return "\n\n".join(bloques) + "\n\nOrientación · 2026/27 · " + DATOS["revision"]


def texto(consulta, filtro="todas"):
    if aviso():
        return aviso()
    if any(a != "2026" or b not in ("27", "2027") for a, b in
           re.findall(r"\b(20\d\d)\s*[/–-]\s*(\d{2,4})\b", consulta)):
        return "Índice limitado al curso 2026/27. Consulta " + PORTAL
    if not INDICE.exists():
        return "Índice de textos no instalado. Consulta /fuentes."
    indice = json.loads(INDICE.read_text(encoding="utf8"))
    if indice["revision"] != DATOS["revision"]:
        return "Índice pendiente de actualizar. Consulta /fuentes."
    resultado = seleccionar(consulta, indice["paginas"], filtro)
    if not resultado:
        return "Sin coincidencia suficiente. Consulta /fuentes."
    codigo, numero, pasaje = resultado
    fuente = FUENTES[codigo]
    lugar = "BOUS" if codigo == "mat" else f"pág. PDF {numero}"
    return (f'{fuente["titulo"]} · {lugar} · extracto orientativo\n'
            f'{pasaje[:2200]}\n{fuente["url"]}')
