import os
import unittest
from unittest.mock import patch
import ollama_us as motor


class Seleccion(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    @patch("ollama_us.api")
    def test_local(self, api):
        api.return_value = {"models": [{"name": "qwen2.5:1.5b", "remote_host": "externo"},
                                      {"name": "llama3.1:8b"}]}
        self.assertEqual(motor.detectar(), "llama3.1:8b")

    @patch("ollama_us.aviso", return_value="")
    @patch("ollama_us.detectar", return_value="qwen2.5:1.5b")
    @patch("ollama_us.api")
    def test_seleccion(self, api, *_):
        api.return_value = {"message": {"content": '{"id":1,"texto":"mensaje no permitido"}'}}
        salida = motor.consultar_ia("¿Puedo ver lo que hice?", "eva")
        self.assertIn("Art. 26", salida)
        self.assertNotIn("mensaje no permitido", salida)
        self.assertIn("https://www.us.es/", salida)

    @patch("ollama_us.aviso", return_value="")
    @patch("ollama_us.detectar", return_value="qwen2.5:1.5b")
    @patch("ollama_us.api")
    def test_rechazo(self, api, *_):
        api.return_value = {"message": {"content": '{"id":0}'}}
        self.assertIn("Sin coincidencia", motor.consultar_ia("otro asunto"))
        api.return_value = {"message": {"content": '{"id":-1}'}}
        self.assertIn("no disponible", motor.consultar_ia("revisión"))
        api.side_effect = TimeoutError
        self.assertIn("no disponible", motor.consultar_ia("revisión"))

    @patch("ollama_us.api")
    def test_curso(self, api):
        motor.consultar_ia("matrícula 2025/26")
        motor.consultar_ia("x" * 501)
        api.assert_not_called()


class Conversacion(unittest.IsolatedAsyncioTestCase):
    async def enviar(self, texto, tipo="private", mencion=None):
        from types import SimpleNamespace as NS
        from telegram import Message, MessageEntity, Chat
        from datetime import datetime
        from unittest.mock import AsyncMock
        from bot import manejar
        entidades = []
        if mencion:
            inicio = len(texto[:texto.index(mencion)].encode("utf-16-le")) // 2
            entidades.append(MessageEntity("mention", inicio, len(mencion)))
        msg = Message(10, datetime.now(), Chat(9, tipo), text=texto, entities=entidades,
                      is_topic_message=tipo == "supergroup", message_thread_id=7)
        ctx = NS(bot=NS(username="normativas_us_bot"), user_data={})
        with patch.object(Message, "reply_text", new_callable=AsyncMock) as enviar, \
             patch("ollama_us.aviso", return_value=""):
            await manejar(NS(effective_message=msg), ctx)
            return enviar

    @patch("ollama_us.detectar", side_effect=AssertionError("No debería invocar al modelo"))
    async def test_casos_reales(self, _):
        for pregunta, inicio, articulo in [
            ("¿Puedo solicitar la compensatoria si solo me he presentado tres veces?",
             "No.", "Art. 7.1.d"),
            ("¿Qué puedo hacer si me coinciden dos exámenes finales?", "Puedes pedir", "Art. 17"),
            ("¿Cuánto tiempo tiene un profesor para publicar las notas?", "Para un parcial", "Art. 25"),
            ("¿Cuándo publican las notas definitivas?", "Las notas definitivas", "Art. 27"),
            ("¿Cómo reviso mi nota?", "Puedes revisar", "Art. 26"),
        ]:
            for prefijo in ("", "/ia "):
                with self.subTest(pregunta=pregunta, prefijo=prefijo):
                    envio = await self.enviar(prefijo + pregunta)
                    resultado = envio.call_args.args[0]
                    self.assertTrue(resultado.startswith("<b>" + inicio), resultado)
                    self.assertIn(articulo, resultado)
                    self.assertIn('<a href="https://', resultado)
                    self.assertEqual(envio.call_args.kwargs["parse_mode"], "HTML")

    @patch("bot.consultar_ia", return_value="resultado")
    async def test_silencio(self, ia):
        for texto, mencion in [("¿Cuándo?", None), ("/ia notas", None), ("/help", None),
                               ("/start@OtroBot", None), ("@normativas_us_bot2 hola", "@normativas_us_bot2"),
                               ("correo@normativas_us_bot", None), ("@otro_bot hola", "@otro_bot")]:
            (await self.enviar(texto, "group", mencion)).assert_not_awaited()
        ia.assert_not_called()

    @patch("bot.consultar_ia", return_value="resultado")
    async def test_menciones(self, ia):
        envio = await self.enviar("📌 ¿Mi nota? @Normativas_US_Bot", "supergroup", "@Normativas_US_Bot")
        ia.assert_called_once_with("📌 ¿Mi nota?", "todas")
        self.assertEqual(envio.call_args.kwargs["message_thread_id"], 7)
        self.assertEqual(envio.call_args.kwargs["reply_to_message_id"], 10)
        await self.enviar("@normativas_us_bot, ¿Mi nota?", "group", "@normativas_us_bot")
        ia.assert_called_with("¿Mi nota?", "todas")
        await self.enviar("/ia@normativas_us_bot prueba", "group")
        ia.assert_called_with("prueba", "todas")
        await self.enviar("Solo texto privado")
        ia.assert_called_with("Solo texto privado", "todas")
