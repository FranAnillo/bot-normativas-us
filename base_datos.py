import re
import faiss
from sentence_transformers import SentenceTransformer
from PyPDF2 import PdfReader
import os
import numpy as np
EMBEDDING_MODEL = SentenceTransformer('all-MiniLM-L6-v2')

def extraer_texto_pdf(archivo_pdf):
    """Extrae el texto de un archivo PDF."""
    lector = PdfReader(archivo_pdf)
    texto = ""
    for pagina in lector.pages:
        texto += pagina.extract_text()
    return texto

def dividir_por_articulos(texto):
    """Divide el texto en fragmentos basados en los artículos."""
    articulos = re.split(r'(Artículo \d+)', texto)
    fragmentos = []
    
    # Combinar títulos de artículos con su contenido
    for i in range(1, len(articulos), 2):
        titulo = articulos[i].strip()
        contenido = articulos[i + 1].strip() if i + 1 < len(articulos) else ""
        fragmentos.append(f"{titulo}\n{contenido}")
    
    return fragmentos

def crear_indice_documento(fragmentos):
    """Crea un índice FAISS a partir de los fragmentos."""
    embeddings = EMBEDDING_MODEL.encode(fragmentos)
    dimension = embeddings.shape[1]
    indice = faiss.IndexFlatL2(dimension)
    indice.add(embeddings)
    return indice, fragmentos

def cargar_datos(archivo_pdf):
    """Carga datos desde un único archivo PDF y los organiza por artículos."""
    if not archivo_pdf.endswith(".pdf"):
        raise ValueError("El archivo proporcionado no es un PDF.")

    if not os.path.exists(archivo_pdf):
        raise FileNotFoundError(f"El archivo '{archivo_pdf}' no existe.")

    # Extraer texto del archivo PDF
    texto = extraer_texto_pdf(archivo_pdf)

    # Dividir el texto en fragmentos por artículos
    fragmentos = dividir_por_articulos(texto)

    # Crear índice FAISS o equivalente
    indice, fragmentos = crear_indice_documento(fragmentos)

    return indice, fragmentos


def buscar_fragmento(pregunta, fragmentos, indice, max_articulos=10):
    """
    Busca el artículo más relevante para una pregunta usando FAISS.
    Retorna uno o varios artículos con sus títulos.
    """
    pregunta_embedding = EMBEDDING_MODEL.encode([pregunta])
    _, resultados = indice.search(np.array(pregunta_embedding, dtype="float32"), max_articulos)
    indices_relevantes = resultados[0]

    articulos_relevantes = []
    titulos = []
    for idx in indices_relevantes:
        if 0 <= idx < len(fragmentos):
            articulos_relevantes.append(fragmentos[idx])
            titulo = fragmentos[idx].split('\n')[0]  # Primera línea como título del artículo
            titulos.append(titulo)

    return "\n\n".join(articulos_relevantes), titulos
