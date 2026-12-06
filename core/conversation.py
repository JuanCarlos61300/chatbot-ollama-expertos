"""Gestión del historial y del estado de la conversación."""


class Conversation:
    """Mantiene el historial de mensajes y el experto activo.

    Los mensajes se guardan con el formato {"role": ..., "content": ...} que
    espera ollama.chat. El prompt del experto activo se guarda aparte del
    diálogo, de modo que se puede cambiar de experto conservando o reiniciando
    el historial.
    """

    def __init__(self) -> None:
        self._system_prompt: str | None = None
        self._history: list[dict] = []

    @property
    def messages(self) -> list[dict]:
        """Historial completo listo para enviar al modelo (sistema + diálogo)."""
        mensajes: list[dict] = []
        if self._system_prompt:
            mensajes.append({"role": "system", "content": self._system_prompt})
        mensajes.extend(dict(mensaje) for mensaje in self._history)
        return mensajes

    def set_expert(self, system_prompt: str, keep_history: bool = True) -> None:
        """Activa un experto, conservando o reiniciando el historial."""
        if not system_prompt or not system_prompt.strip():
            raise ValueError("El experto necesita un prompt de sistema no vacio")
        self._system_prompt = system_prompt
        if not keep_history:
            self._history.clear()

    def add_user(self, content: str) -> None:
        """Añade el mensaje del usuario al historial."""
        self._add("user", content)

    def add_assistant(self, content: str) -> None:
        """Añade la respuesta del asistente al historial."""
        self._add("assistant", content)

    def remove_last(self) -> None:
        """Elimina el último mensaje (por ejemplo, si la petición al modelo falla)."""
        if self._history:
            self._history.pop()

    def reset(self) -> None:
        """Reinicia el diálogo conservando el experto activo."""
        self._history.clear()

    def _add(self, role: str, content: str) -> None:
        if not content or not content.strip():
            raise ValueError("No se puede añadir un mensaje vacio al historial")
        self._history.append({"role": role, "content": content})

    def __len__(self) -> int:
        """Número de mensajes del diálogo (sin contar el prompt de sistema)."""
        return len(self._history)
