"""Recuperación local de pasajes con BM25 y similitud opcional multilingüe."""
import math
import os
import re
import unicodedata
from collections import Counter
from functools import lru_cache

VACIAS = set("el la los las para con del por que una uno unos unas en de a un y al se es mi "
             "como cuando puedo tengo cual son si hay me sin sobre ante su sus".split())


def tokens(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return [w for w in re.findall("[a-z0-9]+", s) if w not in VACIAS]


def pasajes(paginas, filtro):
    for codigo, paginas_doc in paginas.items():
        if filtro not in ("todas", codigo):
            continue
        for n, pagina in enumerate(paginas_doc, 1):
            palabras = pagina.split()
            for inicio in range(0, len(palabras), 110):
                trozo = " ".join(palabras[inicio:inicio + 150])
                if trozo:
                    yield codigo, n, trozo
                if inicio + 150 >= len(palabras):
                    break


@lru_cache(maxsize=1)
def modelo(ruta):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(ruta, device="cpu", local_files_only=True)


@lru_cache(maxsize=1)
def vectores(ruta, textos):
    return modelo(ruta).encode(list(textos), normalize_embeddings=True, show_progress_bar=False)


def seleccionar(consulta, paginas, filtro):
    claves = set(tokens(consulta))
    if not claves:
        return None
    piezas = list(pasajes(paginas, filtro))
    docs = [Counter(tokens(p[2])) for p in piezas]
    largos = [sum(d.values()) for d in docs]
    media = sum(largos) / max(1, len(docs)) or 1
    df = Counter(t for d in docs for t in claves.intersection(d))
    pesos = {t: math.log(1 + (len(docs) - df[t] + .5) / (df[t] + .5)) for t in claves}
    candidatos = []
    for p, d, tam in zip(piezas, docs, largos):
        comun = claves.intersection(d)
        if len(comun) < math.ceil(len(claves) * .65):
            continue
        valor = sum(pesos[t] * d[t] * 2.2 / (d[t] + 1.2 * (.25 + .75 * tam / media))
                    for t in comun)
        candidatos.append((valor, p))
    if not candidatos:
        return None
    candidatos.sort(key=lambda c: -c[0])
    ruta = os.getenv("MODELO_LOCAL_US")
    if ruta and len(candidatos) > 1:
        primeros = candidatos[:12]
        matriz = vectores(ruta, tuple(p[2] for _, p in primeros))
        similitudes = matriz @ modelo(ruta).encode(consulta, normalize_embeddings=True)
        return max(enumerate(primeros), key=lambda x:
                   .65 * x[1][0] / primeros[0][0] + .35 * float(similitudes[x[0]]))[1][1]
    return candidatos[0][1]
