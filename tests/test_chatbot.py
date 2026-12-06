"""Pruebas con Ollama simulado (sin servicio, sin modelo y sin red)."""

import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import ollama

from core.chatbot import MODEL, Chatbot, OllamaNoDisponibleError
from core.conversation import Conversation
from experts.expert_prompts import EXPERTS


def trozos(*textos):
    return iter([{"message": {"content": t}} for t in textos])


def silenciar(funcion, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return funcion(*args, **kwargs)


class PruebasExpertos(unittest.TestCase):
    def test_tres_expertos_con_prompts_distintos(self):
        self.assertEqual(len(EXPERTS), 3)
        prompts = [e["system_prompt"] for e in EXPERTS.values()]
        self.assertTrue(all(p.strip() for p in prompts))
        self.assertEqual(len(set(prompts)), 3)


class PruebasConversacion(unittest.TestCase):
    def test_sistema_primero_y_copia(self):
        conv = Conversation()
        conv.set_expert("eres un experto")
        conv.add_user("hola")
        mensajes = conv.messages
        self.assertEqual(mensajes[0], {"role": "system", "content": "eres un experto"})
        mensajes.append({"role": "user", "content": "intruso"})
        self.assertEqual(len(conv.messages), 2)

    def test_cambio_de_experto_conserva_o_reinicia(self):
        conv = Conversation()
        conv.set_expert("A")
        conv.add_user("hola")
        conv.add_assistant("buenas")
        conv.set_expert("B", keep_history=True)
        self.assertEqual(len(conv), 2)
        self.assertEqual(conv.messages[0]["content"], "B")
        conv.set_expert("C", keep_history=False)
        self.assertEqual(len(conv), 0)
        self.assertEqual(conv.messages, [{"role": "system", "content": "C"}])

    def test_reset_conserva_el_experto(self):
        conv = Conversation()
        conv.set_expert("A")
        conv.add_user("hola")
        conv.reset()
        self.assertEqual(conv.messages, [{"role": "system", "content": "A"}])

    def test_rechaza_vacios(self):
        conv = Conversation()
        with self.assertRaises(ValueError):
            conv.add_user("  ")
        with self.assertRaises(ValueError):
            conv.set_expert("")


class PruebasChatbot(unittest.TestCase):
    def setUp(self):
        self.conv = Conversation()
        self.conv.set_expert("eres un experto")
        self.bot = Chatbot(self.conv)

    def test_ask_hace_streaming_y_guarda_el_historial(self):
        with patch("core.chatbot.ollama.chat", return_value=trozos("Hola", " mundo")) as chat:
            respuesta = silenciar(self.bot.ask, "hola")
        self.assertEqual(respuesta, "Hola mundo")
        kwargs = chat.call_args.kwargs
        self.assertEqual(kwargs["model"], MODEL)
        self.assertTrue(kwargs["stream"])
        self.assertEqual(kwargs["messages"][0]["role"], "system")
        self.assertEqual([m["role"] for m in self.conv.messages], ["system", "user", "assistant"])

    def test_el_contexto_se_envia_en_el_segundo_mensaje(self):
        with patch("core.chatbot.ollama.chat", side_effect=[trozos("uno"), trozos("dos")]) as chat:
            silenciar(self.bot.ask, "primera")
            silenciar(self.bot.ask, "segunda")
        enviado = chat.call_args_list[1].kwargs["messages"]
        self.assertEqual([m["content"] for m in enviado][1:], ["primera", "uno", "segunda"])

    def test_servicio_caido_lanza_error_claro_y_limpia_el_historial(self):
        with patch("core.chatbot.ollama.chat", side_effect=ConnectionError("caido")):
            with self.assertRaises(OllamaNoDisponibleError) as ctx:
                silenciar(self.bot.ask, "hola")
        self.assertIn("ollama serve", str(ctx.exception))
        self.assertEqual(len(self.conv), 0)

    def test_modelo_no_descargado_sugiere_ollama_pull(self):
        error = ollama.ResponseError("model not found", 404)
        with patch("core.chatbot.ollama.chat", side_effect=error):
            with self.assertRaises(OllamaNoDisponibleError) as ctx:
                silenciar(self.bot.ask, "hola")
        self.assertIn("ollama pull gemma3:1b", str(ctx.exception))
        self.assertEqual(len(self.conv), 0)

    def test_fallo_a_mitad_de_respuesta_no_guarda_nada(self):
        def generador():
            yield {"message": {"content": "parcial"}}
            raise ConnectionError("corte")

        with patch("core.chatbot.ollama.chat", return_value=generador()):
            with self.assertRaises(OllamaNoDisponibleError):
                silenciar(self.bot.ask, "hola")
        self.assertEqual(len(self.conv), 0)

    def test_check_model_available(self):
        listado = SimpleNamespace(models=[SimpleNamespace(model="gemma3:1b")])
        with patch("core.chatbot.ollama.list", return_value=listado):
            self.bot.check_model_available()

    def test_check_model_sin_el_modelo(self):
        listado = SimpleNamespace(models=[SimpleNamespace(model="llama3:8b")])
        with patch("core.chatbot.ollama.list", return_value=listado):
            with self.assertRaises(OllamaNoDisponibleError) as ctx:
                self.bot.check_model_available()
        self.assertIn("ollama pull gemma3:1b", str(ctx.exception))

    def test_check_model_sin_servicio(self):
        with patch("core.chatbot.ollama.list", side_effect=ConnectionError("caido")):
            with self.assertRaises(OllamaNoDisponibleError) as ctx:
                self.bot.check_model_available()
        self.assertIn("ollama serve", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
