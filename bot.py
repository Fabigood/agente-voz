"""Agente de voz local: hablas en el navegador y te contesta hablando.

Cadena: micrófono -> Whisper (voz a texto) -> modelo en Ollama -> Piper (texto a voz).
Todo corre en tu PC.

    .venv\\Scripts\\python.exe bot.py
    abrir http://localhost:7860
"""

import json
import os
import sys
import urllib.request
from pathlib import Path

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.frames.frames import LLMRunFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.services.ollama.llm import OLLamaLLMService
from pipecat.services.piper.tts import PiperTTSService
from pipecat.services.whisper.stt import WhisperSTTService
from pipecat.transcriptions.language import Language
from pipecat.workers.runner import WorkerRunner

from seguridad import SoloLocal

CARPETA = Path(__file__).parent
MODELO = "qwen2.5:7b"  # el cerebro
OIDO = "small"  # tamaño de Whisper: base es más rápido, medium entiende mejor
VOZ = "es_MX-claude-high"

# Cambia este texto para cambiar la personalidad del agente.
INSTRUCCIONES = (
    "Eres un asistente de voz. Contesta siempre en español, en una o dos frases cortas. "
    "Tu respuesta se leerá en voz alta: no uses listas, símbolos ni emojis."
)

# Si están las librerías de NVIDIA (requirements-gpu.txt), el oído usa la tarjeta gráfica.
LIBRERIAS_NVIDIA = list(Path(sys.prefix, "Lib", "site-packages", "nvidia").glob("*/bin"))
for carpeta in LIBRERIAS_NVIDIA:
    os.environ["PATH"] = f"{carpeta}{os.pathsep}{os.environ['PATH']}"


def crear_oido():
    return WhisperSTTService(
        device="cuda" if LIBRERIAS_NVIDIA else "cpu",
        compute_type="int8_float16" if LIBRERIAS_NVIDIA else "int8",
        settings=WhisperSTTService.Settings(model=OIDO, language=Language.ES),
    )


def crear_cerebro():
    return OLLamaLLMService(
        settings=OLLamaLLMService.Settings(model=MODELO, system_instruction=INSTRUCCIONES)
    )


def crear_boca():
    return PiperTTSService(
        download_dir=CARPETA / "voces",
        settings=PiperTTSService.Settings(voice=VOZ),
    )


sesion = None  # la conversación en curso


async def bot(runner_args: RunnerArguments):
    """El programa de Pipecat llama a esta función cada vez que alguien se conecta."""
    global sesion
    transporte = await create_transport(runner_args)

    # Una conversación a la vez: cada una carga sus modelos, y varias juntas agotan la memoria.
    while sesion:
        anterior, sesion = sesion, None
        await anterior.cancel(reason="empezó otra conversación")

    contexto = LLMContext()  # memoria de la conversación
    usuario, asistente = LLMContextAggregatorPair(
        contexto,
        # El VAD detecta cuándo empiezas y terminas de hablar.
        user_params=LLMUserAggregatorParams(vad_analyzer=SileroVADAnalyzer()),
    )

    cadena = Pipeline(
        [
            transporte.input(),  # tu voz
            crear_oido(),
            usuario,  # guarda lo que dijiste
            crear_cerebro(),
            crear_boca(),
            transporte.output(),  # su voz
            asistente,  # guarda lo que contestó
        ]
    )

    trabajo = PipelineWorker(
        cadena,
        params=PipelineParams(enable_metrics=True),
        idle_timeout_secs=runner_args.pipeline_idle_timeout_secs,
    )
    sesion = trabajo

    @transporte.event_handler("on_client_connected")
    async def al_conectar(_transporte, _cliente):
        contexto.add_message({"role": "user", "content": "Saluda en una frase corta."})
        await trabajo.queue_frames([LLMRunFrame()])

    @transporte.event_handler("on_client_disconnected")
    async def al_salir(_transporte, _cliente):
        await trabajo.cancel()

    ejecutor = WorkerRunner(handle_sigint=runner_args.handle_sigint)
    try:
        await ejecutor.add_workers(trabajo)
        await ejecutor.run()
    finally:
        if sesion is trabajo:
            sesion = None


def precargar():
    """Descarga y carga todo antes de la primera conversación."""
    print("Preparando oído y voz (la primera vez se descargan)...")
    crear_oido()
    crear_boca()
    pedido = json.dumps({"model": MODELO, "keep_alive": "30m"}).encode()
    print("Cargando el modelo, puede tardar un par de minutos la primera vez...")
    try:
        urllib.request.urlopen("http://localhost:11434/api/generate", pedido, timeout=300).read()
    except OSError as error:
        print(f"No pude cargar el modelo. ¿Abriste Ollama e hiciste 'ollama pull {MODELO}'? ({error})")


if __name__ == "__main__":
    from pipecat.runner.run import app, main

    app.add_middleware(SoloLocal)
    sys.argv[1:1] = ["-t", "webrtc"]  # solo el navegador; los demás transportes no se usan
    precargar()
    main()
