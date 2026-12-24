# Agente de voz local

Hablas en el navegador y te contesta hablando, en español. Todo corre en tu PC.

```
micrófono -> Whisper (voz a texto) -> qwen2.5:7b en Ollama -> Piper (texto a voz)
```

Pipecat une las piezas y Silero detecta cuándo empiezas y terminas de hablar.

## Uso

```powershell
.\.venv\Scripts\python.exe bot.py
```

Abre http://localhost:7860, pulsa **Connect**, permite el micrófono y habla.

## Instalar desde cero

1. Instalar Ollama y ejecutar `ollama pull qwen2.5:7b`.
2. `uv venv --python 3.12 .venv`
3. `uv pip install --python .venv -r requirements.txt`

## Para cambiarlo

En `bot.py`: `INSTRUCCIONES` (personalidad), `MODELO`, `OIDO` y `VOZ`.

## Licencias

Piper (`piper-tts`) es GPL-3.0. Si vas a distribuir el agente a un cliente, revísalo antes.
