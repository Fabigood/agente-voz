# Agente de voz local

Hablas en el navegador y te contesta hablando, en español. Todo corre en tu PC.

```
micrófono -> Whisper (voz a texto) -> qwen2.5:7b en Ollama -> Piper (texto a voz)
```

Pipecat une las piezas y Silero detecta cuándo empiezas y terminas de hablar.

## Instalar desde cero

Necesitas Windows, [Ollama](https://ollama.com), [uv](https://docs.astral.sh/uv/) y Git.

```powershell
git clone https://github.com/Fabigood/agente-voz
cd agente-voz
ollama pull qwen2.5:7b
uv venv --python 3.12 .venv
uv pip install --python .venv -r requirements.txt
```

La primera vez se descargan el modelo (4,7 GB), el oído (Whisper) y la voz (Piper). Después todo funciona sin internet.

Con tarjeta NVIDIA, el oído va más rápido si además instalas (1,3 GB):

```powershell
uv pip install --python .venv -r requirements-gpu.txt
```

## Uso

```powershell
.\.venv\Scripts\python.exe bot.py
```

Abre http://localhost:7860, pulsa **Connect**, permite el micrófono y habla.

Solo responde a su propia página en esta PC (`seguridad.py`), y atiende una conversación a la vez: si abres otra, la anterior se corta. Lo que dices puede aparecer en los mensajes de la consola.

Pruebas: `.\.venv\Scripts\python.exe -m unittest`.

## Para cambiarlo

En `bot.py`: `INSTRUCCIONES` (personalidad), `MODELO`, `OIDO` y `VOZ`.

## Licencias

Piper (`piper-tts`) es GPL-3.0. Si vas a distribuir el agente a un cliente, revísalo antes.
