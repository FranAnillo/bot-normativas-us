import fitz  # PyMuPDF
import re
import sqlite3

# Función para extraer capítulos, artículos y contenido del PDF
def extraer_articulos_y_capitulos_pdf(ruta_pdf):
    try:
        with fitz.open(ruta_pdf) as pdf:
            texto_completo = ""
            for pagina in pdf:
                texto_completo += pagina.get_text()

        # Dividir el texto en capítulos y artículos
        capitulos = re.split(r"(CAPÍTULO\s+[IVXLCDM]+\.?.*)", texto_completo)
        articulos_procesados = []

        for i in range(1, len(capitulos), 2):
            capitulo = capitulos[i].strip()  # Nombre del capítulo
            contenido_capitulo = capitulos[i + 1] if (i + 1) < len(capitulos) else ""

            # Dividir el contenido del capítulo en artículos
            articulos = re.split(r"(Artículo\s+\d+\.)", contenido_capitulo)
            for j in range(1, len(articulos), 2):
                articulo = articulos[j].strip()
                contenido = articulos[j + 1].strip() if (j + 1) < len(articulos) else ""

                if contenido:
                    articulos_procesados.append({
                        "capitulo": capitulo,
                        "articulo": articulo,
                        "contenido": contenido
                    })
        return articulos_procesados
    except Exception as e:
        print(f"Error al extraer artículos y capítulos: {e}")
        return []

# Función para guardar artículos y capítulos en la base de datos
def guardar_articulos_en_bd(tema, ruta_pdf):
    articulos = extraer_articulos_y_capitulos_pdf(ruta_pdf)
    
    try:
        conn = sqlite3.connect("normativas_us.db")
        cursor = conn.cursor()

        # Crear la tabla con la columna 'capitulo' si no existe
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS normativas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tema TEXT,
                capitulo TEXT,
                articulo TEXT,
                contenido TEXT
            )
        ''')

        for articulo in articulos:
            capitulo = articulo["capitulo"]
            articulo_texto = articulo["articulo"]
            contenido = articulo["contenido"]

            cursor.execute("INSERT INTO normativas (tema, capitulo, articulo, contenido) VALUES (?, ?, ?, ?)", 
                           (tema, capitulo, articulo_texto, contenido))
        
        conn.commit()
        print("Artículos y capítulos guardados correctamente en la base de datos.")
    except Exception as e:
        print(f"Error al guardar artículos en la base de datos: {e}")
    finally:
        conn.close()

# Función para limpiar contenido en la base de datos
def limpiar_y_actualizar_contenido():
    try:
        conn = sqlite3.connect("normativas_us.db")
        cursor = conn.cursor()

        # Seleccionar todos los registros de la tabla normativas
        cursor.execute("SELECT id, contenido FROM normativas")
        registros = cursor.fetchall()

        for id_, contenido in registros:
            # Eliminar cualquier secuencia de 2 o más saltos de línea
            contenido_limpio = re.sub(r"(\n\s*){2,}", "", contenido)

            # Eliminar el texto específico
            contenido_limpio = contenido_limpio.replace(
                "1 Artículo derogado por el Acuerdo 1.1 del Consejo de Gobierno en la sesión de 18 de marzo de 2010", ""
            )
            contenido_limpio = contenido_limpio.replace("Textos consolidados","")
            contenido_limpio = contenido_limpio.replace("Este documento es de carácter informativo y no tiene valor jurídico.","")
            # Actualizar el contenido en la base de datos
            cursor.execute("UPDATE normativas SET contenido = ? WHERE id = ?", (contenido_limpio.strip(), id_))
        
        conn.commit()
        print("Registros actualizados y limpiados con éxito.")
    except Exception as e:
        print(f"Error al actualizar registros: {e}")
    finally:
        conn.close()

# Función para conectar a la base de datos
def conectar_bd():
    return sqlite3.connect("normativas_us.db")

# Función para eliminar todos los registros de la base de datos
def eliminar_todos_los_registros():
    try:
        conn = conectar_bd()
        cursor = conn.cursor()

        # Eliminar todos los registros de la tabla normativas
        cursor.execute("DELETE FROM normativas")
        
        # Confirmar los cambios
        conn.commit()
        print("Todos los registros han sido eliminados con éxito.")
    except Exception as e:
        print(f"Error al eliminar los registros: {e}")
    finally:
        conn.close()
