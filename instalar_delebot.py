"""Sincroniza solo el núcleo de consulta, sin credenciales ni documentos descargados."""
from pathlib import Path
import shutil
import sys

ARCHIVOS = ("catalogo.json", "recuperar.py", "base_datos.py", "consultas.py")


def instalar(raiz):
    if not (raiz / "src/dispatcher.py").is_file():
        raise ValueError("No se encuentra el dispatcher de DeleBot")
    destino = raiz / "src/normativa_us"
    destino.mkdir(exist_ok=True)
    (destino / "__init__.py").touch()
    for nombre in ARCHIVOS:
        shutil.copyfile(Path(__file__).with_name(nombre), destino / nombre)
    shutil.copyfile(Path(__file__).with_name("adaptador_delebot.py"), raiz / "src/commands/normativa.py")


if __name__ == "__main__":
    instalar(Path(sys.argv[1]))
