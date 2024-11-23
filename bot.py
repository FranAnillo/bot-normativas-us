import os
import logging
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from transformers import pipeline, AutoModelForCausalLM, AutoTokenizer
from base_datos import cargar_datos, buscar_fragmento

# Configuración del registro
logging.basicConfig(level=logging.INFO)

# # Cargar el modelo de generación de texto (GPT-Neo)
# tokenizer = AutoTokenizer.from_pretrained("EleutherAI/gpt-neo-1.3B")
# modelo_generador = AutoModelForCausalLM.from_pretrained("EleutherAI/gpt-neo-1.3B")

# generador = pipeline(
#     "text-generation", 
#     model=modelo_generador, 
#     tokenizer=tokenizer, 
#     truncation=True,  # Truncar entradas largas
#     pad_token_id=tokenizer.eos_token_id
# )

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
            # Crear el texto de entrada para el generador
            entrada = f"Pregunta: {pregunta_usuario}\nContexto: {articulo_relevante}\nRespuesta:"
            
            # # Generar la respuesta usando GPT-Neo
            # respuesta_generada = generador(
            #     entrada, 
            #     max_new_tokens=200, 
            #     temperature=0.7, 
            #     num_return_sequences=1
            # )[0]["generated_text"]

            # # Extraer solo la parte relevante de la respuesta
            respuesta = articulo_relevante

            if len(respuesta.split()) < 5:
                respuesta = "Lo siento, la información encontrada no es suficiente para responder claramente tu pregunta."

            # Agregar los artículos utilizados y normativa en la respuesta final
            normativa = "Normativa General de la Universidad"  # Cambiar según corresponda
            respuesta += f"\n\n---\nArtículos utilizados:\n" + "\n".join(titulos)
            respuesta += f"\nNormativa: {normativa}"
        except Exception as e:
            logging.error(f"Error al generar respuesta con el modelo GPT-Neo: {e}")
            respuesta = "Lo siento, ocurrió un error al procesar tu pregunta."
    else:
        respuesta = "Lo siento, no encontré información relevante en la base de datos para tu pregunta."

    # Enviar la respuesta al usuario
    await update.message.reply_text(respuesta)


# Función principal para configurar y ejecutar el bot
def main():
    """Carga los datos y ejecuta el bot de Telegram."""
    # Ruta del directorio donde se encuentran los PDFs
    directorio_pdfs = "normativas_pdf/"  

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
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("No se encontró el token del bot en las variables de entorno.")

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    application.bot_data['indice'] = indice
    application.bot_data['fragmentos'] = fragmentos

    # Agregar handler para mensajes
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Ejecutar el bot
    application.run_polling()

if __name__ == '__main__':
    main()
