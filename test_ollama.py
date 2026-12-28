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
        salida = motor.consultar_ia("revisar examen", "eva")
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
