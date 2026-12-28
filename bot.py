import asyncio
import html
import os
from pathlib import Path
from menu_us import Teclado, bienvenida, boton, navegar
from ollama_us import consultar_ia
from consultas import consulta as consultar
import sys
from base_datos import FUENTES, responder, texto

AYUDA = ("Pregúntame por la normativa de la Universidad de Sevilla.\n\n"
         "En privado, escribe tu pregunta directamente. En grupos, mencióname con @{usuario}.\n\n"
         "Por ejemplo, «¿Cuánto tardan en publicar las notas?»\n\n"
         "/fuentes · Normas oficiales\n/borrador · Modelos de escritos\n"
         "/help · Todos los comandos\n\nEvita incluir datos personales.")

COMANDOS = ("\n\n/normativas · Ver códigos\n/normativa eva · Filtrar en privado\n"
            "/normativa todas · Quitar el filtro\n/norma eva pregunta · Filtrar una consulta\n"
            "/ia pregunta · Equivale a preguntar directamente\n/texto palabras · Buscar en el índice")


def dirigir(mensaje, usuario):
    if mensaje.chat.type not in ("private", "group", "supergroup"):
        return None
    if mensaje.from_user and mensaje.from_user.is_bot:
        return None
    texto = mensaje.text.strip()
    destino = "@" + usuario.lower()
    primero = texto.split(maxsplit=1)[0] if texto else ""
    comando, arroba, nombre = primero.partition("@")
    dirigido = comando.startswith("/") and arroba and nombre.lower() == usuario.lower()
    if comando.startswith("/") and arroba and not dirigido:
        return None
    if mensaje.chat.type != "private" and not dirigido:
        # Telegram calcula offsets en UTF-16. parse_entity también maneja los emojis.
        menciones = [e for e in mensaje.entities if e.type == "mention"
                     and mensaje.parse_entity(e).lower() == destino]
        if not menciones:
            return None
        datos = mensaje.text.encode("utf-16-le")
        for e in sorted(menciones, key=lambda x: -x.offset):
            datos = datos[:2*e.offset] + b" \x00" + datos[2*(e.offset+e.length):]
        texto = datos.decode("utf-16-le").strip(" \t\r\n,:;")
    if not texto:
        return "/start", ""
    if not texto.startswith("/"):
        return "/ia", texto
    partes = texto.split(maxsplit=1)
    orden, _, nombre = partes[0].lower().partition("@")
    if nombre and nombre != usuario.lower():
        return None
    return orden, partes[1].strip() if len(partes) > 1 else ""


def formato(salida):
    lineas = salida.splitlines()
    if len(lineas) < 4 or not lineas[3].startswith("https://") or " · " not in lineas[2]:
        return html.escape(salida)
    titulo, cuerpo, norma, enlace = map(html.escape, lineas[:4])
    return f'<b>{titulo}</b>\n\n{cuerpo}\n\n<a href="{enlace}">{norma}</a>'


async def manejar(update, context):
    mensaje = update.effective_message
    ruta = dirigir(mensaje, context.bot.username)
    if ruta is None:
        return
    comando, consulta = ruta
    grupo = mensaje.chat.type != "private"
    filtro = "todas" if grupo else context.user_data.get("filtro", "todas")
    if comando in ("/start", "/menu"):
        await bienvenida(mensaje, context.bot.username)
        return
    if comando == "/help":
        salida = AYUDA.format(usuario=context.bot.username)
        salida += "\n/menu · Abrir el menú visual" + COMANDOS
    elif comando in ("/fuentes", "/normativas"):
        salida = f"Filtro actual: {filtro}\n" + "\n".join(
            f'{k} · {v["titulo"]}' + ("\n" + v["url"] if comando == "/fuentes" else "")
            for k, v in FUENTES.items())
    elif comando == "/normativa":
        codigo = consulta.strip().lower()
        if grupo:
            salida = "En grupos usa /norma eva seguido de la pregunta y mencióname."
        elif codigo in FUENTES or codigo == "todas":
            context.user_data["filtro"] = codigo
            salida = "Filtro seleccionado: " + codigo
        else:
            salida = "Usa un código de /normativas o /normativa todas."
    elif comando == "/borrador":
        salida = consultar(comando, consulta)
    elif comando in ("/ia", "/norma"):
        partes = consulta.split(maxsplit=1)
        if comando == "/norma":
            filtro = "todas"
            if partes and partes[0].lower() in FUENTES:
                filtro = partes[0].lower()
                consulta = partes[1] if len(partes) > 1 else ""
        salida = await asyncio.to_thread(consultar_ia, consulta, filtro)
    elif comando == "/texto":
        salida = await asyncio.to_thread(texto, consulta, filtro)
    else:
        return
    opciones = {"disable_web_page_preview": True}
    if grupo:
        opciones["reply_to_message_id"] = mensaje.message_id
        if mensaje.is_topic_message:
            opciones["message_thread_id"] = mensaje.message_thread_id
    if comando in ("/ia", "/norma"):
        salida = formato(salida)
        opciones["parse_mode"] = "HTML"
    if not grupo:
        opciones["reply_markup"] = Teclado([[boton("🏠 Abrir menú", "abrir")]])
    await mensaje.reply_text(salida, **opciones)


def aplicacion(token):
    from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler(["start", "menu", "help", "normativas", "normativa",
                                    "fuentes", "texto", "norma", "borrador", "ia"], manejar))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, manejar))
    app.add_handler(CallbackQueryHandler(navegar, pattern=r"^us:"), group=1)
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
