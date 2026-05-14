import os
import json
import time
from fastapi import FastAPI
from pydantic import BaseModel
import redis

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

app = FastAPI(title="Tarrasmart NLP (skeleton)")


class TextRequest(BaseModel):
    channel_id: str
    text: str


def simple_sentiment(text: str) -> dict:
    t = text.lower()
    score = 0
    for w in ["good", "great", "positive", "love", "excellent"]:
        if w in t:
            score += 1
    for w in ["bad", "hate", "poor", "terrible", "negative"]:
        if w in t:
            score -= 1
    if score > 0:
        label = "positive"
    elif score < 0:
        label = "negative"
    else:
        label = "neutral"
    return {"label": label, "score": score}


@app.post("/analyze_text")
def analyze_text(req: TextRequest):
    ts = time.time()
    sentiment = simple_sentiment(req.text)
    keywords = [w for w in ["brand", "sale", "launch", "ad"] if w in req.text.lower()]
    payload = {
        "type": "nlp_event",
        "channel_id": req.channel_id,
        "text": req.text,
        "sentiment": sentiment,
        "keywords": keywords,
        "ts": ts,
    }
    r.publish("tarrasmart:events", json.dumps(payload))
    return {"status": "ok", "published": payload}
