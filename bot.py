import logging
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import sqlite3
import spacy
import nltk
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer
from transformers import pipeline
import os
from dotenv import load_dotenv  # Import load_dotenv to load environment variables from .env file

# Descargar recursos NLTK
nltk.download('punkt')
nltk.download('punkt_tab')

# Cargar modelo de spaCy
nlp = spacy.load("es_core_news_md")

# Variables globales
normativa_seleccionada = None
esperando_cambio_normativa = False

# Lista de normativas disponibles
normativas_disponibles = ["Reglamento General de Régimen Electoral", "Normativa Reguladora de la Evaluación y Calificación de las Asignaturas"]

# Función de inicio para verificar el bot y pedir la normativa
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global normativa_seleccionada, esperando_cambio_normativa
    normativa_seleccionada = None  # Reiniciar normativa seleccionada
    esperando_cambio_normativa = False  # Reiniciar el estado de espera

    # Crear teclado con las normativas disponibles
    keyboard = [[normativa] for normativa in normativas_disponibles]
    reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)

    await update.message.reply_text(
        "¡Hola! Soy tu bot de normativas de la Universidad de Sevilla.\n"
        "Por favor, selecciona la normativa que deseas consultar:",
        reply_markup=reply_markup
    )

# Función para manejar la selección de normativa
async def seleccionar_normativa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global normativa_seleccionada
    seleccion = update.message.text.strip()

    if seleccion in normativas_disponibles:
        normativa_seleccionada = seleccion
        await update.message.reply_text(f"Has seleccionado: {normativa_seleccionada}. Ahora puedes hacer tu pregunta.")
    else:
        await update.message.reply_text("La normativa que has especificado no es válida. Por favor, usa los botones para seleccionar.")

# Función para manejar mensajes de texto (preguntas)
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global normativa_seleccionada, esperando_cambio_normativa

    if not normativa_seleccionada:
        await seleccionar_normativa(update, context)
        return

    if esperando_cambio_normativa:
        await manejar_respuesta_cambio(update, context)
        return

    user_text = update.message.text
    response = buscar_respuesta(user_text)  # Llama a la función de búsqueda
    await update.message.reply_text(response, parse_mode='Markdown')

    # Preguntar si quiere cambiar la normativa
    esperando_cambio_normativa = True
    keyboard = [["Sí", "No"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    await update.message.reply_text(
        "¿Quieres cambiar la normativa a consultar?",
        reply_markup=reply_markup
    )

# Función para manejar la respuesta sobre el cambio de normativa
async def manejar_respuesta_cambio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global esperando_cambio_normativa
    respuesta = update.message.text.strip().lower()

    if respuesta in ["sí", "si"]:
        esperando_cambio_normativa = False
        await start(update, context)
    elif respuesta == "no":
        esperando_cambio_normativa = False
        await update.message.reply_text("Puedes seguir haciendo preguntas sobre la normativa actual.")
    else:
        await update.message.reply_text("Respuesta no válida. Por favor, usa los botones para responder con 'Sí' o 'No'.")

def conectar_bd():
    return sqlite3.connect("normativas_us.db")

def extraer_palabras_clave(pregunta):
    doc = nlp(pregunta)
    palabras_clave = [token.lemma_ for token in doc if token.pos_ in ["NOUN", "PROPN", "VERB"]]
    palabras_importantes = {"incidencia", "examen", "matrícula", "honor", "problema", "evaluación", "calificación"}
    palabras_clave.extend([palabra for palabra in palabras_importantes if palabra in pregunta.lower()])
    return palabras_clave

def generar_resumen(contenido, num_sentencias=2):
    summarizer = pipeline("summarization", model="facebook/bart-large-cnn")
    resumen = summarizer(contenido, max_length=num_sentencias*30, min_length=num_sentencias*10, do_sample=False)
    return resumen[0]['summary_text']

def buscar_respuesta(pregunta):
    global normativa_seleccionada
    palabras_clave = extraer_palabras_clave(pregunta)
    if not palabras_clave:
        return "No entendí la pregunta. ¿Podrías formularla de otra manera?"

    consulta_clave = "%" + "%".join(palabras_clave) + "%"
    conn = None
    try:
        conn = conectar_bd()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT tema, contenido, articulo 
            FROM normativas 
            WHERE tema = ? AND (contenido LIKE ? OR articulo LIKE ?)
            ORDER BY 
                CASE 
                    WHEN contenido LIKE ? THEN 1
                    WHEN articulo LIKE ? THEN 2     
                    ELSE 3 
                END
        """, (normativa_seleccionada, consulta_clave, consulta_clave, consulta_clave, consulta_clave))

        resultado = cursor.fetchone()

        if not resultado:
            return "Lo siento, no encontré información relevante en las normativas para esa pregunta."

        tema, contenido, articulo = resultado
        resumen = generar_resumen(contenido)
        return f"*Resumen:*\n{resumen}\n\n*Contenido Completo:*\nNormativa: {tema}\nFuente: {articulo}\nContenido:\n{contenido}\n\n"
    except Exception as e:
        logging.error(f"Error al buscar en la base de datos: {e}")
        return f"Hubo un error al buscar en la base de datos: {e}"
    finally:
        if conn:
            conn.close()

# Configuración del bot
def main():
    load_dotenv()  # Load environment variables from .env file
    token = os.getenv('BOT_TOKEN')  # Access the token from environment variables
    if not token:
        raise ValueError("No BOT_TOKEN found in environment variables")
    
    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.run_polling()

if __name__ == '__main__':
    main()
