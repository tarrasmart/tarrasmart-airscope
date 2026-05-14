import os
import time
import json
import tempfile
from fastapi import FastAPI
from pydantic import BaseModel
import redis
import requests

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
USE_WHISPER = os.getenv("USE_WHISPER", "false").lower() in ("1", "true", "yes")
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")

r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

app = FastAPI(title="Tarrasmart ASR (skeleton)")

# optional import of faster-whisper
_whisper_available = False
_whisper_model = None
try:
    from faster_whisper import WhisperModel
    _whisper_available = True
    if USE_WHISPER:
        # instantiate model lazily (may be large)
        _whisper_model = WhisperModel(WHISPER_MODEL)
except Exception:
    _whisper_available = False


class TranscriptionRequest(BaseModel):
    channel_id: str
    audio_url: str | None = None
    sample_text: str | None = "Simulated speech fragment: hello world"
    lang: str | None = "en"


def transcribe_with_whisper_from_file(path: str, lang: str | None = None) -> str:
    if not _whisper_available or _whisper_model is None:
        raise RuntimeError("Whisper model not available")
    segments, info = _whisper_model.transcribe(path, language=lang or None)
    text = " ".join([seg.text for seg in segments])
    return text


@app.post("/transcribe")
def transcribe(req: TranscriptionRequest):
    """Transcription endpoint. If `USE_WHISPER=true` and `audio_url` provided,
    the service will attempt to download and transcribe using faster-whisper.
    Otherwise it returns a simulated transcript (for testing/demo).
    """
    timestamp = time.time()

    if USE_WHISPER and req.audio_url:
        try:
            with tempfile.NamedTemporaryFile(delete=True) as tmp:
                # stream download
                resp = requests.get(req.audio_url, stream=True, timeout=30)
                resp.raise_for_status()
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        tmp.write(chunk)
                tmp.flush()
                text = transcribe_with_whisper_from_file(tmp.name, req.lang)
                transcript = {
                    "type": "transcript",
                    "channel_id": req.channel_id,
                    "text": text,
                    "lang": req.lang,
                    "ts": timestamp,
                    "source": "whisper",
                }
                r.publish("tarrasmart:events", json.dumps(transcript))
                return {"status": "ok", "published": transcript}
        except Exception as e:
            # fallback to simulated
            sim_text = req.sample_text + f" (whisper_error:{e})"
            transcript = {
                "type": "transcript",
                "channel_id": req.channel_id,
                "text": sim_text,
                "lang": req.lang,
                "ts": timestamp,
                "source": "simulated",
            }
            r.publish("tarrasmart:events", json.dumps(transcript))
            return {"status": "ok", "published": transcript, "error": str(e)}

    # Simulated transcription
    transcript = {
        "type": "transcript",
        "channel_id": req.channel_id,
        "text": req.sample_text,
        "lang": req.lang,
        "ts": timestamp,
        "source": "simulated",
    }
    r.publish("tarrasmart:events", json.dumps(transcript))
    return {"status": "ok", "published": transcript}
