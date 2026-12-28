import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, patch

import menu_us as menu
from bot import manejar


class Menu(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.ctx = NS(user_data={}, bot=NS(username="normativas_us_bot"))
        self.msg = NS(chat=NS(type="private"), from_user=None, text="/start", photo=["imagen"],
                      reply_photo=AsyncMock(), reply_text=AsyncMock(), message_id=2)
        self.update = NS(effective_message=self.msg)

    async def test_recorrido(self):
        pendientes = ["inicio"]
        vistos = set()
        while pendientes:
            pagina = pendientes.pop()
            if pagina in vistos:
                continue
            vistos.add(pagina)
            cuerpo, teclas = menu.pantalla(pagina)
            self.assertLessEqual(len(cuerpo.encode("utf-16-le")) // 2, 1024)
            self.assertNotIn("Ficha pendiente", cuerpo)
            for fila in teclas.inline_keyboard:
                for boton in fila:
                    if boton.url:
                        self.assertTrue(boton.url.startswith("https://"))
                    else:
                        self.assertLessEqual(len(boton.callback_data.encode()), 64)
                        pendientes.append(boton.callback_data[3:])
        self.assertEqual(len(vistos), 2 + len(menu.SECCIONES) + len(menu.FICHAS) + 2)
        self.assertEqual({tema for k, (_, items) in menu.SECCIONES.items() if k != "modelos"
                          for tema, _ in items}, set(menu.FICHAS))

    async def test_foto(self):
        for cmd in ("/start", "/menu", "/start menu"):
            self.msg.text = cmd
            await manejar(self.update, self.ctx)
        self.assertEqual(self.msg.reply_photo.await_count, 3)
        self.assertTrue(menu.IMAGEN.read_bytes().startswith(b"\xff\xd8"))
        self.msg.reply_text.assert_not_awaited()

    async def test_fallback(self):
        with patch.object(menu, "IMAGEN") as archivo:
            archivo.open.side_effect = FileNotFoundError
            await manejar(self.update, self.ctx)
        self.msg.reply_text.assert_awaited_once()
        self.assertIn("reply_markup", self.msg.reply_text.call_args.kwargs)

    async def test_grupo(self):
        self.msg.chat.type = "group"
        self.msg.entities = []
        self.msg.text = "/menu"
        await manejar(self.update, self.ctx)
        self.msg.reply_text.assert_not_awaited()
        self.msg.text = "/menu@normativas_us_bot"
        await manejar(self.update, self.ctx)
        boton = self.msg.reply_text.call_args.kwargs["reply_markup"].inline_keyboard[0][0]
        self.assertEqual(boton.url, "https://t.me/normativas_us_bot?start=menu")
        self.msg.reply_photo.assert_not_awaited()

    async def test_edicion(self):
        query = NS(message=self.msg, data="us:comp.0", answer=AsyncMock(),
                   edit_message_caption=AsyncMock(), edit_message_text=AsyncMock())
        await menu.navegar(NS(callback_query=query), self.ctx)
        query.answer.assert_awaited_once()
        self.assertIn("compensación", query.edit_message_caption.call_args.kwargs["caption"])
        self.msg.photo = []
        query.data = "us:inicio"
        await menu.navegar(NS(callback_query=query), self.ctx)
        query.edit_message_text.assert_awaited_once()
