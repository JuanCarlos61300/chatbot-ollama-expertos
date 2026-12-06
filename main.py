"""Punto de entrada: chatbot de expertos temáticos con Ollama y gemma3:1b."""

from core.chatbot import MODEL, Chatbot, OllamaNoDisponibleError
from core.conversation import Conversation
from experts.expert_prompts import EXPERTS

AYUDA = (
    "Opciones disponibles:\n"
    "  /experto    cambiar de experto\n"
    "  /reiniciar  borrar el diálogo y seguir con el mismo experto\n"
    "  /ayuda      mostrar estas opciones\n"
    "  /salir      terminar el programa"
)
RECORDATORIO = "(/experto cambiar | /reiniciar borrar diálogo | /ayuda | /salir)"


def elegir_experto(en_conversacion: bool = False) -> dict | None:
    """Muestra el menú de expertos y devuelve el elegido.

    Devuelve None si el usuario sale (al inicio) o cancela (en plena conversación).
    """
    print("\nExpertos disponibles:")
    for opcion, experto in EXPERTS.items():
        print(f"  {opcion}. {experto['name']}: {experto['description']}")
    print("  0. " + ("Volver a la conversación" if en_conversacion else "Salir"))

    while True:
        try:
            opcion = input("Elige experto (número): ").strip()
        except (KeyboardInterrupt, EOFError):
            return None
        if opcion == "0":
            return None
        if opcion in EXPERTS:
            return EXPERTS[opcion]
        print("Opción no válida. Escribe 1, 2, 3 o 0.")


def mostrar_experto(experto: dict) -> None:
    print(f"\n>>> Experto activo: {experto['name']} ({experto['description']})")
    print(AYUDA)


def cambiar_experto(conversation: Conversation, actual: dict) -> dict:
    """Cambia de experto conservando o reiniciando el historial según elija el usuario."""
    nuevo = elegir_experto(en_conversacion=True)
    if nuevo is None or nuevo is actual:
        print(f"Sigues con: {actual['name']}.")
        return actual

    conservar = False
    if len(conversation) > 0:
        try:
            respuesta = input(
                "¿Conservar el historial de la conversación con el nuevo experto? [s/N]: "
            )
        except (KeyboardInterrupt, EOFError):
            respuesta = ""
        conservar = respuesta.strip().lower() in ("s", "si", "sí", "y")

    conversation.set_expert(nuevo["system_prompt"], keep_history=conservar)
    estado = "historial conservado" if conservar else "diálogo reiniciado"
    print(f"[ok] Cambio de experto realizado ({estado}).")
    mostrar_experto(nuevo)
    return nuevo


def main() -> None:
    print("=" * 62)
    print(f"Chatbot de expertos temáticos con Ollama (modelo local {MODEL})")
    print("Funciona 100% offline con el servicio local de Ollama.")
    print("=" * 62)

    conversation = Conversation()
    chatbot = Chatbot(conversation)

    print(f"\nComprobando Ollama y el modelo {MODEL}...")
    try:
        chatbot.check_model_available()
    except OllamaNoDisponibleError as error:
        print(f"\n[error] {error}")
        return
    print(f"[ok] Ollama responde y el modelo {MODEL} está disponible.")

    experto = elegir_experto()
    if experto is None:
        print("Hasta pronto.")
        return

    conversation.set_expert(experto["system_prompt"])
    mostrar_experto(experto)

    while True:
        try:
            user_text = input(f"\n[{experto['name']}] Tú: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nHasta pronto.")
            break

        if not user_text:
            continue

        comando = user_text.lower()
        if comando == "/salir":
            print("Hasta pronto.")
            break
        if comando == "/ayuda":
            print(AYUDA)
            continue
        if comando == "/reiniciar":
            conversation.reset()
            print(f"[ok] Diálogo reiniciado. Sigues con: {experto['name']}.")
            continue
        if comando == "/experto":
            experto = cambiar_experto(conversation, experto)
            continue

        print(f"\n{experto['name']}: ", end="", flush=True)
        try:
            chatbot.ask(user_text)
        except OllamaNoDisponibleError as error:
            print(f"\n[error] {error}")
        except KeyboardInterrupt:
            print("\n[interrumpido] Respuesta cancelada; no se ha guardado en el historial.")
        print(RECORDATORIO)


if __name__ == "__main__":
    main()
