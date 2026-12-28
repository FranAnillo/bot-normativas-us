import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import actualizar
import revision
import base_datos as db
from bot import aplicacion, manejar


class Consultas(unittest.TestCase):
    def test_temas(self):
        for pregunta, esperado in [
            ("¿Cómo reviso mi nota?", "Revisión"),
            ("¿Cuándo se publican las notas?", "Publicación"),
            ("¿Puedo reclamar mi TFG?", "Depósito"),
            ("¿Qué es una matrícula de honor?", "Matrícula de honor"),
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
                with patch.object(revision, "PENDIENTE", destino.with_name("pendiente")), \
                     patch.object(revision, "PANEL", destino.with_name("panel.html")), \
                     patch.object(revision, "INDICE", destino), \
                     patch.object(revision, "urlopen") as boletin:
                    boletin.return_value.__enter__.return_value.read.return_value = (
                        "Número 32 - 28 de diciembre de 2026".encode())
                    actualizar.actualizar(True)
                    self.assertIn("Nuevo número", revision.PANEL.read_text())
                    with self.assertRaises(ValueError):
                        revision.aprobar("incorrecta")
                    self.assertFalse(destino.exists())
                    revision.aprobar(revision.huella(revision.PENDIENTE.read_bytes()))
                self.assertEqual(len(json.loads(destino.read_text())["paginas"]), len(db.FUENTES))
                previo = destino.read_bytes()
                abrir.side_effect = TimeoutError
                with self.assertRaises(TimeoutError):
                    actualizar.actualizar(True)
                self.assertEqual(previo, destino.read_bytes())


class Telegram(unittest.IsolatedAsyncioTestCase):
    async def test_comandos(self):
        self.assertEqual(len(aplicacion("123:test").handlers[0]), 2)
        mensaje = SimpleNamespace(reply_text=AsyncMock(), chat=SimpleNamespace(type='private'), from_user=None)
        update = SimpleNamespace(effective_message=mensaje)
        ctx = SimpleNamespace(user_data={}, bot=SimpleNamespace(username="normativas_us_bot"))
        for comando in ["/normativa eva", "/normativa ../privado", "/fuentes", "/help"]:
            mensaje.text = comando
            await manejar(update, ctx)
            self.assertEqual(ctx.user_data["filtro"], "eva")
            self.assertLess(len(mensaje.reply_text.call_args.args[0]), 4096)


class SiguienteVersion(unittest.TestCase):
    def test_fuentes(self):
        from consultas import consulta
        self.assertIn("31/2026", consulta("/fuentes", ""))
        self.assertLess(len(consulta("/fuentes", "")), 4096)
        self.assertIn("nombre", db.buscar("¿Cómo cambio el nombre sentido?")[0]["fuente"])
        self.assertIn("Coincidencia", db.buscar("se me pisan dos exámenes")[0]["tema"])

    def test_busqueda(self):
        import recuperar
        paginas = {"eva": ["convocatoria y nota", "otro párrafo " * 300 + "REVISIÓN del examen"]}
        self.assertEqual(recuperar.seleccionar("revision examen", paginas, "todas")[:2], ("eva", 2))
        self.assertIsNone(recuperar.seleccionar("revision examen", paginas, "mat"))
        self.assertIsNone(recuperar.seleccionar("becas", paginas, "todas"))

    def test_hibrida(self):
        import recuperar
        from unittest.mock import MagicMock
        matriz = MagicMock()
        matriz.__matmul__.return_value = [0.1, 0.9]
        with patch.dict("os.environ", MODELO_LOCAL_US="simulado"), \
             patch.object(recuperar, "modelo"), patch.object(recuperar, "vectores", return_value=matriz):
            self.assertEqual(recuperar.seleccionar("nota", {"eva": ["nota uno", "nota dos"]}, "eva")[1], 2)

    def test_borradores(self):
        from consultas import consulta
        with patch("consultas.aviso", return_value=""):
            self.assertIn("Art. 17", consulta("/borrador", "coincidencia"))
            self.assertIn("siete días", consulta("/borrador", "apelacion"))
            self.assertNotIn("privado", consulta("/borrador", "privado"))
