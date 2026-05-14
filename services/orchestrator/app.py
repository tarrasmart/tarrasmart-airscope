import os
import time
import random
import threading
import requests
import json

ASR_URL = os.getenv("ASR_URL", "http://localhost:8001/transcribe")
CV_URL = os.getenv("CV_URL", "http://localhost:8002/analyze_frame")
NLP_URL = os.getenv("NLP_URL", "http://localhost:8003/analyze_text")

CHANNELS = os.getenv("CHANNELS", "chan1,chan2").split(",")


def send_cycle():
    while True:
        chan = random.choice(CHANNELS)
        # Simulate audio transcription
        try:
            requests.post(ASR_URL, json={"channel_id": chan, "audio_url": None, "sample_text": f"This is a test from {chan}", "lang":"en"}, timeout=5)
        except Exception:
            pass

        # Simulate frame analysis
        try:
            requests.post(CV_URL, json={"channel_id": chan, "frame_ts": time.time(), "image_url": None}, timeout=5)
        except Exception:
            pass

        # Simulate NLP analysis
        try:
            requests.post(NLP_URL, json={"channel_id": chan, "text": f"Brand launch ad on {chan}. Good product."}, timeout=5)
        except Exception:
            pass

        time.sleep(2)


if __name__ == "__main__":
    print("Orchestrator starting, will simulate events to ASR/CV/NLP")
    send_cycle()
