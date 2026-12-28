"""Informe local de cambios y aprobación de una instantánea identificada."""
import argparse
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.request import urlopen
from base_datos import DATOS, FUENTES, INDICE, RAIZ

BOUS = "https://www.us.es/bous-numeros"
PENDIENTE = RAIZ / "revision.local.json"
PANEL = RAIZ / "revision.local.html"


def ultimo(datos):
    limpio = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", datos.decode("utf8"))).split())
    numeros = re.findall(r"Número\s+(\d+)\s*[-–]\s*\d+\s+de\s+\w+\s+(?:de\s+)?(20\d\d)", limpio, re.I)
    if not numeros:
        raise ValueError("No se pudo identificar el último BOUS")
    anio, numero = max((int(a), int(n)) for n, a in numeros)
    return f"{numero}/{anio}"


def huella(datos):
    return hashlib.sha256(datos).hexdigest()


def generar(nuevo):
    with urlopen(BOUS, timeout=30) as respuesta:
        nuevo["boletin"] = ultimo(respuesta.read(4_000_000))
    nuevo["catalogo"] = huella((RAIZ / "catalogo.json").read_bytes())
    datos = json.dumps(nuevo, ensure_ascii=False).encode()
    firma = huella(datos)
    previo = json.loads(INDICE.read_text(encoding="utf8")) if INDICE.exists() else {}
    filas = []
    for codigo, fuente in FUENTES.items():
        antes = previo.get("paginas", {}).get(codigo, [])
        ahora = nuevo["paginas"][codigo]
        diferencias = []
        for i in range(max(len(antes), len(ahora))):
            a = antes[i] if i < len(antes) else ""
            b = ahora[i] if i < len(ahora) else ""
            if a != b:
                diferencias.append(f"<details><summary>Bloque {i+1}</summary>"
                                   f"<h4>Anterior</h4><pre>{html.escape(a)}</pre>"
                                   f"<h4>Descargado</h4><pre>{html.escape(b)}</pre></details>")
        estado = "Sin cambios" if not diferencias else f"Revisar {len(diferencias)} bloques"
        filas.append(f'<section><h2><a href="{html.escape(fuente["url"])}">'
                     f'{html.escape(fuente["titulo"])}</a></h2><b>{estado}</b>'
                     + "".join(diferencias) + "</section>")
    aviso = ("Nuevo número pendiente de contraste" if nuevo["boletin"] !=
             previo.get("boletin", "31/2026") else "Sin cambio de número detectado")
    pagina = f"""<!doctype html><html lang="es"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Revisión de normativa US</title><style>
    body{{font:17px/1.5 system-ui;color:#17283f;background:#eef3f8;max-width:980px;margin:auto;padding:2rem}}
    section{{background:white;padding:1rem 2rem;margin:1rem 0;border-left:4px solid #941f38}}
    a{{color:#163f70}} summary{{cursor:pointer}} pre,code{{white-space:pre-wrap;overflow-wrap:anywhere}}
    </style><h1>Revisión de normativa US</h1><a href="{BOUS}">BOUS {nuevo['boletin']}</a> · {aviso}
    <p>Comprueba el sumario, las posibles derogaciones y la vigencia antes de aceptar.
    Si cambia el catálogo, vuelve a generar el informe.</p>
    {''.join(filas)}<h2>Aprobar esta descarga desde la terminal</h2>
    <code>python revision.py {firma}</code></html>"""
    PENDIENTE.write_bytes(datos)
    PANEL.write_text(pagina, encoding="utf8")
    print(PANEL, nuevo["boletin"], aviso)


def aprobar(firma):
    datos = PENDIENTE.read_bytes()
    nuevo = json.loads(datos)
    if firma != huella(datos) or nuevo["catalogo"] != huella((RAIZ / "catalogo.json").read_bytes()):
        raise ValueError("La revisión ha cambiado. Genera y revisa otro informe.")
    if nuevo["revision"] != DATOS["revision"] or set(nuevo["paginas"]) != set(FUENTES):
        raise ValueError("Catálogo incompatible")
    tmp = INDICE.with_suffix(".json.tmp")
    tmp.write_bytes(datos)
    tmp.replace(INDICE)
    print("Índice instalado", nuevo["boletin"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("firma")
    aprobar(cli.parse_args().firma)
