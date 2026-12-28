import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import actualizar
import base_datos as db
from bot import aplicacion, manejar


class Consultas(unittest.TestCase):
    def test_temas(self):
        for pregunta, esperado in [
            ("compensatoria con tres convocatorias", "Requisitos"),
            ("plazo de compensación", "Plazo"),
            ("¿puedo compensar el TFG?", "Asignaturas excluidas"),
            ("no me presento al examen", "Permanencia"),
            ("me quedan 30 créditos", "Permanencia"),
            ("convocatoria de gracia", "Convocatorias de gracia"),
            ("coinciden dos exámenes finales", "Coincidencia"),
            ("revision de nota", "Revisión"),
            ("reclamar nota definitiva", "Recurso"),
            ("cuándo salen las notas", "Publicación"),
            ("ampliar matrícula", "Ampliación"),
            ("TFG", "Matrícula de TFG"),
            ("adjudicación de oficio ETSII", "Adjudicación"),
            ("proyecto docente", "Proyecto"),
            ("mediación", "Mediación"),
            ("plagio", "Plagio"),
        ]:
            with self.subTest(pregunta=pregunta):
                self.assertIn(esperado, db.buscar(pregunta)[0]["tema"])

    def test_limites(self):
        self.assertFalse(db.buscar("beca de transporte"))
        self.assertFalse(db.buscar("compensatoria", "eva"))
        self.assertTrue(db.aviso(date(2027, 7, 1)))
        self.assertFalse(db.aviso(date(2026, 12, 28)))
        with patch.object(db, "aviso", return_value=""):
            self.assertIn("Solo hay", db.responder("matrícula 2025/26"))
            for f in db.DATOS["fichas"]:
                self.assertTrue(db.FUENTES[f["fuente"]]["url"].startswith("https://"))
                salida = db.responder(f["claves"], f["fuente"])
                self.assertIn(db.FUENTES[f["fuente"]]["url"], salida)
                self.assertLess(len(salida), 4096)

    def test_html(self):
        html = "<p>Artículo 20. Permanencia</p><p>" + "Estudiantes " * 60 + "</p>"
        self.assertEqual(len(actualizar.extraer("mat", html.encode())), 1)
        with self.assertRaises(ValueError):
            actualizar.extraer("mat", b"<p>Error</p>")

    def test_indice(self):
        with tempfile.TemporaryDirectory() as carpeta:
            destino = Path(carpeta) / "indice.json"
            with patch.object(actualizar, "INDICE", destino), \
                 patch.object(actualizar, "urlopen") as abrir, \
                 patch.object(actualizar, "extraer", return_value=["prueba local"]), \
                 patch("builtins.print"):
                abrir.return_value.__enter__.return_value.read.return_value = b"ejemplo"
                with self.assertRaises(SystemExit):
                    actualizar.actualizar()
                self.assertFalse(destino.exists())
                actualizar.actualizar(True)
                self.assertEqual(len(json.loads(destino.read_text())["paginas"]), len(db.FUENTES))
                previo = destino.read_bytes()
                abrir.side_effect = TimeoutError
                with self.assertRaises(TimeoutError):
                    actualizar.actualizar(True)
                self.assertEqual(previo, destino.read_bytes())


class Telegram(unittest.IsolatedAsyncioTestCase):
    async def test_comandos(self):
        self.assertEqual(len(aplicacion("123:test").handlers[0]), 2)
        mensaje = SimpleNamespace(reply_text=AsyncMock())
        update = SimpleNamespace(effective_message=mensaje)
        ctx = SimpleNamespace(user_data={})
        for comando in ["/normativa eva", "/normativa ../privado", "/fuentes", "/help"]:
            mensaje.text = comando
            await manejar(update, ctx)
            self.assertEqual(ctx.user_data["filtro"], "eva")
            self.assertLess(len(mensaje.reply_text.call_args.args[0]), 4096)
