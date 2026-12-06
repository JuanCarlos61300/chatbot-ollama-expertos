"""Lógica principal del chatbot: conexión con Ollama y modelo local gemma3:1b."""

import ollama

from core.conversation import Conversation

MODEL = "gemma3:1b"


class OllamaNoDisponibleError(Exception):
    """El servicio de Ollama no responde o el modelo no está descargado."""


def _nombre_modelo(modelo) -> str | None:
    """Obtiene el nombre de un modelo de la respuesta de ollama.list()."""
    nombre = getattr(modelo, "model", None)
    if nombre is None and isinstance(modelo, dict):
        nombre = modelo.get("model") or modelo.get("name")
    return nombre


class Chatbot:
    """Chatbot que conversa con el modelo local gemma3:1b vía Ollama SDK.

    Funciona completamente offline: solo necesita el servicio local de
    Ollama arrancado y el modelo descargado (ollama pull gemma3:1b).
    """

    def __init__(self, conversation: Conversation | None = None, model: str = MODEL) -> None:
        self.conversation = conversation if conversation is not None else Conversation()
        self.model = model

    def check_model_available(self) -> None:
        """Comprueba que Ollama responde y que el modelo está descargado."""
        try:
            respuesta = ollama.list()
        except ConnectionError as error:
            raise OllamaNoDisponibleError(
                "No se pudo conectar con Ollama. Comprueba que el servicio está "
                "arrancado (ejecuta 'ollama serve' o abre la aplicación de Ollama)."
            ) from error
        except ollama.ResponseError as error:
            raise OllamaNoDisponibleError(f"Ollama devolvió un error: {error}") from error

        modelos = respuesta["models"] if isinstance(respuesta, dict) else respuesta.models
        descargados = {_nombre_modelo(m) for m in modelos}
        buscado = self.model if ":" in self.model else f"{self.model}:latest"
        if buscado not in descargados:
            raise OllamaNoDisponibleError(
                f"El modelo '{self.model}' no está descargado. "
                f"Descárgalo una vez con: ollama pull {self.model}"
            )

    def ask(self, user_text: str) -> str:
        """Envía la pregunta al modelo manteniendo el contexto del diálogo.

        Imprime cada trozo de la respuesta según llega (streaming). Si la
        petición falla o se interrumpe, el mensaje del usuario se retira del
        historial para que se pueda repetir sin duplicados.
        """
        self.conversation.add_user(user_text)
        completa = False
        try:
            partes: list[str] = []
            try:
                for trozo in ollama.chat(
                    model=self.model,
                    messages=self.conversation.messages,
                    stream=True,
                ):
                    texto = trozo["message"]["content"]
                    print(texto, end="", flush=True)
                    partes.append(texto)
            except ConnectionError as error:
                raise OllamaNoDisponibleError(
                    "Se perdió la conexión con Ollama. Comprueba que el servicio "
                    "sigue arrancado ('ollama serve')."
                ) from error
            except ollama.ResponseError as error:
                if error.status_code == 404:
                    raise OllamaNoDisponibleError(
                        f"El modelo '{self.model}' no está disponible. "
                        f"Descárgalo con: ollama pull {self.model}"
                    ) from error
                raise OllamaNoDisponibleError(f"Ollama devolvió un error: {error}") from error

            respuesta = "".join(partes)
            if not respuesta.strip():
                raise OllamaNoDisponibleError("El modelo devolvió una respuesta vacía.")
            print()
            self.conversation.add_assistant(respuesta)
            completa = True
            return respuesta
        finally:
            if not completa:
                self.conversation.remove_last()
