import asyncio
import os
from pathlib import Path
from ollama_us import consultar_ia
from consultas import consulta as consultar
import sys
from base_datos import FUENTES, responder, texto

AYUDA = ("Orientación estudiantil US · 2026/27. No envíes datos personales.\n"
         "Pregunta, por ejemplo, «¿Me coinciden dos exámenes finales?»\n"
         "/ia pregunta — buscar con Ollama local\n"
         "/normativas — filtros\n/normativa eva — elegir fuente\n"
         "/normativa todas — quitar filtro\n/fuentes — enlaces oficiales\n"
         "/borrador — modelos de escritos\n/norma — consultar sin filtro previo\n/texto proyecto docente — buscar en documentos instalados")


async def manejar(update, context):
    mensaje = update.effective_message
    comando, _, consulta = mensaje.text.partition(" ")
    comando = comando.split("@")[0].lower()
    filtro = context.user_data.get("filtro", "todas")
    if comando in ("/start", "/help"):
        salida = AYUDA
    elif comando in ("/fuentes", "/normativas"):
        salida = f"Filtro actual: {filtro}\n/normativa todas\n" + "\n".join(
            f'{k} · {v["titulo"]}' + ("\n" + v["url"] if comando == "/fuentes" else "")
            for k, v in FUENTES.items())
    elif comando == "/normativa":
        codigo = consulta.strip().lower()
        if codigo in FUENTES or codigo == "todas":
            context.user_data["filtro"] = codigo
            salida = "Filtro seleccionado: " + codigo
        else:
            salida = "Usa un código de /normativas o /normativa todas."
    elif comando in ("/norma", "/borrador"):
        salida = consultar(comando, consulta)
    elif comando == "/ia":
        salida = await asyncio.to_thread(consultar_ia, consulta, filtro)
    elif comando == "/texto":
        salida = await asyncio.to_thread(texto, consulta, filtro)
    else:
        salida = responder(mensaje.text, filtro)
    await mensaje.reply_text(salida, disable_web_page_preview=True)


def aplicacion(token):
    from telegram.ext import Application, CommandHandler, MessageHandler, filters
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler(["start", "help", "normativas", "normativa",
                                    "fuentes", "texto", "norma", "borrador", "ia"], manejar))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, manejar))
    return app


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(responder(" ".join(sys.argv[1:])))
    else:
        token = os.environ.get("TELEGRAM_BOT_TOKEN")
        if not token and os.getenv("CREDENTIALS_DIRECTORY"):
            token = (Path(os.environ["CREDENTIALS_DIRECTORY"]) / "telegram").read_text().strip()
        if not token:
            sys.exit("Falta TELEGRAM_BOT_TOKEN. Para consulta local: python bot.py 'compensatoria'")
        from telegram.error import InvalidToken
        try:
            aplicacion(token).run_polling()
        except InvalidToken:
            sys.exit("Credencial de Telegram no válida. Usa --nuevo-token.")
