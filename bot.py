import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from base_datos import cargar_datos, buscar_fragmento
from PyPDF2 import PdfReader

# Configuración del registro
logging.basicConfig(level=logging.INFO)

def verificar_archivos(directorio):
    """Verifica que los archivos en el directorio sean válidos y legibles."""
    archivos_validos = []
    try:
        archivos = os.listdir(directorio)
        logging.info(f"Archivos disponibles en el directorio: {archivos}")
        for archivo in archivos:
            ruta = os.path.join(directorio, archivo)
            try:
                # Verifica si el archivo es un PDF válido
                reader = PdfReader(ruta)
                logging.info(f"Archivo válido: {archivo}, páginas: {len(reader.pages)}")
                archivos_validos.append(ruta)
            except Exception as e:
                logging.warning(f"Archivo inválido o corrupto: {archivo}. Error: {e}")
    except FileNotFoundError:
        logging.error(f"El directorio {directorio} no existe.")
    except Exception as e:
        logging.error(f"Error al verificar los archivos: {e}")
    return archivos_validos

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Maneja los mensajes del usuario y genera respuestas."""
    pregunta_usuario = update.message.text
    indice = context.bot_data['indice']
    fragmentos = context.bot_data['fragmentos']

    # Buscar el artículo relevante
    articulo_relevante, titulos = buscar_fragmento(pregunta_usuario, fragmentos, indice)

    # Registrar el flujo para depuración
    logging.info(f"Pregunta del usuario: {pregunta_usuario}")
    logging.info(f"Artículos relevantes encontrados: {titulos}")

    # Validar el artículo antes de pasarlo al modelo
    if articulo_relevante:
        try:
            respuesta = articulo_relevante

            if len(respuesta.split()) < 5:
                respuesta = "Lo siento, la información encontrada no es suficiente para responder claramente tu pregunta."

            # Agregar los artículos utilizados y normativa en la respuesta final
            normativa = "Normativa General de la Universidad"  # Cambiar según corresponda
            respuesta += f"\n\n---\nArtículos utilizados:\n" + "\n".join(titulos)
            respuesta += f"\nNormativa: {normativa}"
        except Exception as e:
            logging.error(f"Error al procesar la pregunta: {e}")
            respuesta = "Lo siento, ocurrió un error al procesar tu pregunta."
    else:
        respuesta = "Lo siento, no encontré información relevante en la base de datos para tu pregunta."

    # Enviar la respuesta al usuario
    await update.message.reply_text(respuesta)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Comando de inicio para probar el bot."""
    await update.message.reply_text("¡Bot activo y listo para responder tus preguntas!")

def main():
    """Carga los datos, configura el bot y establece el webhook."""
    # Ruta del directorio donde se encuentran los PDFs
    directorio_pdfs = "./normativas_pdf/"
    
    # Verificar archivos válidos
    archivos_validos = verificar_archivos(directorio_pdfs)
    if not archivos_validos:
        logging.error("No se encontraron archivos PDF válidos en el directorio.")
        return

    # Cargar datos usando base_datos.py
    try:
        logging.info("Cargando los datos desde los PDFs...")
        indice, fragmentos = cargar_datos(directorio_pdfs)
        logging.info(f"Datos cargados correctamente. Fragmentos totales: {len(fragmentos)}")
    except Exception as e:
        logging.error(f"Error al cargar los datos: {e}")
        return

    # Configurar el bot
    TELEGRAM_BOT_TOKEN = os.getenv('BOT_TOKEN')  # Cambiar a tu token de Telegram
    WEBHOOK_URL = os.getenv('WEBHOOK_URL')       # URL pública de tu aplicación en Railway
    PORT = int(os.getenv('PORT', 8443))          # Puerto configurado en Railway

    if not TELEGRAM_BOT_TOKEN or not WEBHOOK_URL:
        raise ValueError("BOT_TOKEN o WEBHOOK_URL no configurados en las variables de entorno.")

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    application.bot_data['indice'] = indice
    application.bot_data['fragmentos'] = fragmentos

    # Handlers de comandos y mensajes
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Configurar y ejecutar el webhook
    application.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=f"{TELEGRAM_BOT_TOKEN}",
        webhook_url=f"{WEBHOOK_URL}/{TELEGRAM_BOT_TOKEN}",
    )

if __name__ == "__main__":
    main()
