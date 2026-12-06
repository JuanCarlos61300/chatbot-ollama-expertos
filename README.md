# Chatbot de expertos con Ollama

Hecho por JuanCarlos61300

Un chatbot de consola en Python con el que puedes charlar con tres "expertos": uno de programación, otro de marketing y otro jurídico-legal. Por debajo usa el modelo `gemma3:1b` en local a través de Ollama, así que una vez descargado el modelo no necesita internet para nada.

## Qué hay en el proyecto
```
├── main.py                   # La consola: menú, comandos y bucle de chat
├── experts/
│   └── expert_prompts.py     # Los prompts que dan personalidad a cada experto
├── core/
│   ├── chatbot.py            # Habla con Ollama y controla los errores
│   └── conversation.py       # Guarda el historial y el experto activo
├── tests/test_chatbot.py     # Pruebas (con Ollama simulado)
├── requirements.txt
└── README.md
```

## Antes de empezar
Necesitas dos cosas:

1. **Ollama instalado y funcionando** (la app de escritorio o `ollama serve`). Lo tienes en https://ollama.com.
2. **El modelo descargado**. Esto se hace una sola vez y es lo único que pide internet:
```bash
ollama pull gemma3:1b
```

## Cómo arrancarlo
Hace falta Python 3.10 o superior.
```bash
python -m venv .venv
source .venv/bin/activate   # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Cómo se usa
Al arrancar, primero comprueba que Ollama responde y que tienes el modelo. Si todo está bien, te deja elegir experto con un número. Mientras charlas, el experto con el que hablas sale siempre delante de tu mensaje, y después de cada respuesta te recuerda qué comandos tienes.

| Comando | Para qué sirve |
|---|---|
| `/experto` | Cambiar de experto. Si ya habéis hablado, te pregunta si quieres conservar la conversación o empezar de cero |
| `/reiniciar` | Borrar la conversación y seguir con el mismo experto |
| `/ayuda` | Ver los comandos otra vez |
| `/salir` | Cerrar el programa |

## Cómo funciona por dentro
- **Los expertos**: cada uno tiene un prompt de sistema que le dice quién es, cómo debe hablar, cómo estructurar la respuesta, cuánto puede extenderse y qué hacer si le preguntas algo que no es de lo suyo (rechazarlo con amabilidad y sugerirte `/experto`).
- **La memoria**: el historial se guarda en memoria y se manda entero al modelo en cada pregunta, así que recuerda lo que habéis dicho. El prompt del experto va aparte, y por eso se puede cambiar de experto sin perder la charla si no quieres.
- **Cuando algo falla**: si Ollama no está arrancado o falta el modelo, te dice claramente qué hacer (`ollama serve` o `ollama pull gemma3:1b`). Y si una respuesta se corta o la cancelas con Ctrl+C, no se queda a medias en el historial.

## Pruebas
```bash
python -m unittest discover -s tests -v
```
No hace falta tener Ollama para pasarlas: lo simulan.
