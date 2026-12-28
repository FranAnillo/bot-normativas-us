"""Comandos explícitos para DeleBot. No se guarda estado de consulta entre usuarios."""
import asyncio
import html
from ..normativa_us.consultas import consulta


async def handle(api, args):
    partes = args["text"].strip().split(maxsplit=1)
    if not partes or partes[0].lower().split("@")[0] != args["command"]:
        return
    argumento = partes[1] if len(partes) > 1 else ""
    salida = await asyncio.to_thread(consulta, args["command"], argumento)
    await api.send_message(args["chat_id"], args["thread_id"], html.escape(salida),
                           args["message_id"])
