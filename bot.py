import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from transformers import pipeline, AutoModelForCausalLM, AutoTokenizer
from base_datos import cargar_datos, buscar_fragmento

# Configuración del registro
logging.basicConfig(level=logging.INFO)

async def seleccionar_normativa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Permite al usuario seleccionar una normativa disponible."""
    directorio_pdfs = "normativas_pdf/"
    normativas = [archivo for archivo in os.listdir(directorio_pdfs) if archivo.endswith(".pdf")]
    opciones = "\n".join(f"- {normativa}" for normativa in normativas)

    await update.message.reply_text(
        f"Selecciona una normativa usando el comando:\n/normativa [nombre]\n\nNormativas disponibles:\n{opciones}"
    )

async def configurar_normativa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Configura la normativa seleccionada por el usuario."""
    directorio_pdfs = "normativas_pdf/"
    normativa = "".join(context.args).strip()
    print ("ES ESTA:"+normativa)
    if not normativa:
        await update.message.reply_text("Por favor, especifica el nombre de la normativa. Usa /normativas para ver las disponibles.")
        return

    ruta_normativa = os.path.join(directorio_pdfs, normativa)
    if not os.path.exists(ruta_normativa):
        await update.message.reply_text(f"La normativa '{normativa}' no se encuentra. Usa /normativas para ver las disponibles.")
        return

    try:
        print(ruta_normativa)
        indice, fragmentos = cargar_datos(ruta_normativa)
        context.user_data["normativa"] = normativa
        context.user_data["indice"] = indice
        context.user_data["fragmentos"] = fragmentos

        await update.message.reply_text(f"Normativa '{normativa}' configurada correctamente.")
    except Exception as e:
        logging.error(f"Error al cargar la normativa: {e}")
        await update.message.reply_text("Ocurrió un error al cargar la normativa. Por favor, inténtalo nuevamente.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Maneja los mensajes del usuario y genera respuestas."""
    pregunta_usuario = update.message.text
    normativa = context.user_data.get("normativa")
    indice = context.user_data.get("indice")
    fragmentos = context.user_data.get("fragmentos")

    if not normativa or not indice or not fragmentos:
        await update.message.reply_text("Por favor, selecciona una normativa primero usando /normativa [nombre].")
        return

    # Buscar el artículo relevante
    articulo_relevante, titulos = buscar_fragmento(pregunta_usuario, fragmentos, indice)

    # Filtrar fragmentos vacíos
    articulo_relevante = "\n\n".join(
        [articulo for articulo in articulo_relevante.split("\n\n") if len(articulo.split()) > 5]
    )

    # Registrar el flujo para depuración
    logging.info(f"Pregunta del usuario: {pregunta_usuario}")
    logging.info(f"Artículos relevantes encontrados: {titulos}")

    # Validar el artículo antes de pasarlo al modelo
    if articulo_relevante:
        try:
            # Crear la respuesta final
            respuesta = articulo_relevante
            respuesta += f"\n\n---\nArtículos utilizados:\n" + "\n".join(titulos)
            respuesta += f"\n\n---\nNormativa: {normativa}"
        except Exception as e:
            logging.error(f"Error al generar respuesta: {e}")
            respuesta = "Lo siento, ocurrió un error al procesar tu pregunta."
    else:
        respuesta = "Lo siento, no encontré información relevante en la base de datos para tu pregunta."

    # Dividir la respuesta si es demasiado larga
    limite_telegram = 4096
    for i in range(0, len(respuesta), limite_telegram):
        await update.message.reply_text(respuesta[i:i+limite_telegram])

# Función principal para configurar y ejecutar el bot
def main():
    """Carga los datos y ejecuta el bot de Telegram."""
    TELEGRAM_BOT_TOKEN = os.getenv('7571661449:AAHzPEfjDH-iKTif7diUe2_oJspp2li29vk')  # Cambiar a tu token de Telegram
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("No se encontró el token del bot en las variables de entorno.")

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Comandos para configuración
    application.add_handler(CommandHandler("normativas", seleccionar_normativa))
    application.add_handler(CommandHandler("normativa", configurar_normativa))

    # Manejo de mensajes
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Ejecutar el bot
    application.run_polling()

if __name__ == '__main__':
    main()
