"""Descarga solo fuentes del catálogo. No cambia fichas ni fechas de revisión."""
import argparse
import hashlib
import io
import json
from html.parser import HTMLParser
from urllib.request import urlopen
from pypdf import PdfReader
from base_datos import DATOS, FUENTES, INDICE


class Pagina(HTMLParser):
    def __init__(self):
        super().__init__()
        self.bloques = []
        self.oculto = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.oculto = True

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.oculto = False
        if tag in ("p", "li", "h2", "h3", "br"):
            self.bloques.append("\n")

    def handle_data(self, data):
        if not self.oculto:
            self.bloques.append(data)


def extraer(codigo, datos):
    if codigo == "mat":
        parser = Pagina()
        parser.feed(datos.decode("utf8"))
        bloques = [" ".join(p.split()) for p in "".join(parser.bloques).splitlines()]
        paginas = [p for p in bloques if len(p) > 40]
        if not any("Artículo 20" in p for p in bloques):
            raise ValueError("No se reconoce la resolución de matrícula")
    else:
        paginas = [p.extract_text() or "" for p in PdfReader(io.BytesIO(datos)).pages]
    if sum(map(len, paginas)) < 500:
        raise ValueError(f"{codigo}: contenido insuficiente")
    return paginas


def actualizar(aceptar=False):
    anterior = json.loads(INDICE.read_text(encoding="utf8")) if INDICE.exists() else {}
    nuevo = {"revision": DATOS["revision"], "paginas": {}, "huellas": {}}
    cambios = []
    for codigo, fuente in FUENTES.items():
        with urlopen(fuente["url"], timeout=45) as respuesta:
            datos = respuesta.read(32_000_001)
        if len(datos) > 32_000_000:
            raise ValueError(f"{codigo}: tamaño inesperado")
        paginas = extraer(codigo, datos)
        nuevo["paginas"][codigo] = paginas
        huella = hashlib.sha256("\n".join(paginas).encode()).hexdigest()
        nuevo["huellas"][codigo] = huella
        if anterior.get("huellas", {}).get(codigo) != huella:
            cambios.append(codigo)
        print(codigo, len(paginas), huella)
    if cambios and not aceptar:
        raise SystemExit("Revisa las fuentes antes de instalar con --aceptar: " + ", ".join(cambios))
    temporal = INDICE.with_suffix(".json.tmp")
    temporal.write_text(json.dumps(nuevo, ensure_ascii=False), encoding="utf8")
    temporal.replace(INDICE)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--aceptar", action="store_true")
    actualizar(cli.parse_args().aceptar)
