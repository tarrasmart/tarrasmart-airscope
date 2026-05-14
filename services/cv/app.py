import os
import json
import time
from fastapi import FastAPI
from pydantic import BaseModel
import redis

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

app = FastAPI(title="Tarrasmart CV (skeleton)")


class FrameRequest(BaseModel):
    channel_id: str
    frame_ts: float | None = None
    image_url: str | None = None


@app.post("/analyze_frame")
def analyze_frame(req: FrameRequest):
    # Simulated scene & logo detection
    timestamp = time.time()
    result = {
        "type": "video_event",
        "channel_id": req.channel_id,
        "frame_ts": req.frame_ts or timestamp,
        "scenes": ["studio", "outdoor"] if (int(timestamp) % 2 == 0) else ["ad_break"],
        "logos": ["BRAND_X"] if (int(timestamp) % 5 == 0) else [],
        "ts": timestamp,
    }
    r.publish("tarrasmart:events", json.dumps(result))
    return {"status": "ok", "published": result}
