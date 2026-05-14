import os
import re
import csv
import uuid
import json
import asyncio
from urllib.parse import urlparse
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import redis
import sqlite3
import requests
import threading
import time
import logging
from fastapi.responses import StreamingResponse, PlainTextResponse
from typing import Optional

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

app = FastAPI(title="Tarrasmart Dashboard (skeleton)")

# logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("dashboard")

# webhook whitelist (comma-separated hostnames). If empty, external webhooks are disabled.
WEBHOOK_WHITELIST = os.getenv('WEBHOOK_WHITELIST', '').strip()

def is_webhook_allowed(url: str) -> bool:
    if not WEBHOOK_WHITELIST:
        return False
    try:
        p = urlparse(url)
        host = p.hostname or ''
        allowed = [h.strip() for h in WEBHOOK_WHITELIST.split(',') if h.strip()]
        for a in allowed:
            if host == a or host.endswith('.' + a):
                return True
        return False
    except Exception:
        return False

# Simple SQLite persistence for events (used for exports and basic benchmarking)
DB_PATH = os.getenv("DASHBOARD_DB", "/app/dashboard.db")
_db_conn = None

def init_db():
    global _db_conn
    need_create = not os.path.exists(DB_PATH)
    _db_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    if need_create:
        cur = _db_conn.cursor()
        cur.execute("""
        CREATE TABLE events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT,
            channel_id TEXT,
            ts REAL,
            raw TEXT
        )
        """)
        # table for persisted alert rules
        cur.execute("""
        CREATE TABLE alert_rules (
            id TEXT PRIMARY KEY,
            type TEXT,
            keyword TEXT,
            window INTEGER,
            threshold INTEGER,
            webhook TEXT
        )
        """)
        # table to store last alert send times per rule
        cur.execute("""
        CREATE TABLE alert_state (
            rule_id TEXT PRIMARY KEY,
            last_ts REAL
        )
        """)
        _db_conn.commit()
        # scheduled exports
        cur.execute("""
        CREATE TABLE scheduled_exports (
            id TEXT PRIMARY KEY,
            channel_id TEXT,
            start_ts REAL,
            end_ts REAL,
            created_ts REAL,
            status TEXT,
            filename TEXT
        )
        """)
        _db_conn.commit()


def persist_event(ev_json: str):
    try:
        obj = json.loads(ev_json)
        etype = obj.get("type")
        chan = obj.get("channel_id") or obj.get("channel")
        ts = obj.get("ts") or time.time()
        cur = _db_conn.cursor()
        cur.execute("INSERT INTO events (event_type, channel_id, ts, raw) VALUES (?,?,?,?)",
                    (etype, chan, ts, ev_json))
        _db_conn.commit()
    except Exception:
        logger.exception("persist_event failed")


def redis_persist_thread():
    # separate Redis client for background subscribe
    sub = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    pubsub = sub.pubsub()
    pubsub.subscribe("tarrasmart:events")
    for message in pubsub.listen():
        try:
            if message and message.get("type") == "message":
                data = message.get("data")
                if isinstance(data, bytes):
                    data = data.decode()
                persist_event(data)
        except Exception:
            logger.exception("redis_persist_thread error handling message")


@app.on_event("startup")
def startup_tasks():
    init_db()
    t = threading.Thread(target=redis_persist_thread, daemon=True)
    t.start()


# ensure exports dir
EXPORTS_DIR = os.getenv('EXPORTS_DIR', '/app/exports')
os.makedirs(EXPORTS_DIR, exist_ok=True)
app.mount('/exports', StaticFiles(directory=EXPORTS_DIR), name='exports')


def exports_worker_loop():
    while True:
        try:
            cur = _db_conn.cursor()
            rows = cur.execute("SELECT id,channel_id,start_ts,end_ts,status,filename FROM scheduled_exports WHERE status = 'pending'").fetchall()
            for rrow in rows:
                eid, channel_id, start_ts, end_ts, status, filename = rrow
                # generate CSV
                q = "SELECT event_type, channel_id, ts, raw FROM events WHERE ts >= ? AND ts <= ?"
                params = (start_ts or 0, end_ts or time.time())
                rows2 = cur.execute(q, params).fetchall()
                # sanitize eid to safe filename, fallback to uuid
                safe_eid = re.sub(r'[^A-Za-z0-9._-]', '_', str(eid))
                if not safe_eid:
                    safe_eid = str(uuid.uuid4())
                out_path = os.path.join(EXPORTS_DIR, f"export-{safe_eid}.csv")
                # write with csv module and protect against CSV injection
                with open(out_path, 'w', encoding='utf-8', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(['event_type', 'channel_id', 'ts', 'raw'])
                    for r in rows2:
                        raw = r[3] if r[3] is not None else ''
                        # convert bytes or non-str
                        if not isinstance(raw, str):
                            raw = str(raw)
                        # remove problematic control chars
                        raw = raw.replace('\x00', '')
                        # prevent CSV/Excel formula injection
                        if raw and raw[0] in ('=', '+', '-', '@'):
                            raw = "'" + raw
                        writer.writerow([r[0], r[1], r[2], raw])
                cur.execute("UPDATE scheduled_exports SET status='done', filename=? WHERE id=?", (os.path.basename(out_path), eid))
                _db_conn.commit()
        except Exception:
            logger.exception("exports_worker_loop error")
        time.sleep(5)


@app.on_event('startup')
def start_exports_worker():
    t = threading.Thread(target=exports_worker_loop, daemon=True)
    t.start()


@app.get("/", response_class=HTMLResponse)
def index():
    here = os.path.dirname(__file__)
    index_path = os.path.join(here, "static", "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


async def event_generator():
    pubsub = r.pubsub()
    pubsub.subscribe("tarrasmart:events")
    try:
        while True:
            message = pubsub.get_message(ignore_subscribe_messages=True, timeout=1)
            if message and message.get("data"):
                data = message["data"]
                if isinstance(data, bytes):
                    data = data.decode()
                yield f"data: {data}\n\n"
            await asyncio.sleep(0.1)
    finally:
        pubsub.close()


@app.get("/stream")
async def stream():
    return StreamingResponse(event_generator(), media_type="text/event-stream")


# Export endpoint: CSV of events for a channel and optional time range
@app.get("/export")
def export_csv(channel: Optional[str] = None, start: Optional[float] = None, end: Optional[float] = None):
    cur = _db_conn.cursor()
    q = "SELECT event_type, channel_id, ts, raw FROM events"
    conds = []
    params = []
    if channel:
        conds.append("channel_id = ?")
        params.append(channel)
    if start:
        conds.append("ts >= ?")
        params.append(start)
    if end:
        conds.append("ts <= ?")
        params.append(end)
    if conds:
        q += " WHERE " + " AND ".join(conds)
    q += " ORDER BY ts ASC"
    rows = cur.execute(q, params).fetchall()

    def iter_csv_stream():
        # use a safe row formatter and escape CSV-injection
        def row_writer(row):
            # simple safe quoting for streaming output
            return ','.join([
                '"' + str(row[0]).replace('"', "'") + '"',
                '"' + str(row[1]).replace('"', "'") + '"',
                str(row[2]),
                '"' + str(row[3]).replace('"', "'") + '"'
            ]) + '\n'

        yield 'event_type,channel_id,ts,raw\n'
        for r in rows:
            raw = r[3] if r[3] is not None else ''
            if not isinstance(raw, str):
                raw = str(raw)
            raw = raw.replace('\x00', '')
            if raw and raw[0] in ('=', '+', '-', '@'):
                raw = "'" + raw
            yield row_writer((r[0], r[1], r[2], raw))

    return StreamingResponse(iter_csv_stream(), media_type="text/csv")


# Simple alerts rule engine (in-memory rules + periodic checker)
ALERT_RULES = []

@app.post('/alerts/rules')
def add_rule(rule: dict):
    # rule example: {"id":"r1","type":"keyword","keyword":"brand","window":60,"threshold":3,"webhook":"https://..."}
    cur = _db_conn.cursor()
    # sanitize id
    rid = rule.get('id')
    if rid:
        rid = re.sub(r'[^A-Za-z0-9._-]', '_', str(rid))
    else:
        rid = str(uuid.uuid4())
    cur.execute("INSERT OR REPLACE INTO alert_rules (id,type,keyword,window,threshold,webhook) VALUES (?,?,?,?,?,?)",
                (rid, rule.get('type'), rule.get('keyword'), rule.get('window'), rule.get('threshold'), rule.get('webhook')))
    _db_conn.commit()
    # return current rules
    rows = cur.execute("SELECT id,type,keyword,window,threshold,webhook FROM alert_rules").fetchall()
    rules = [dict(id=r[0], type=r[1], keyword=r[2], window=r[3], threshold=r[4], webhook=r[5]) for r in rows]
    return {"status":"ok","rules":rules}


@app.get('/alerts/rules')
def list_rules():
    cur = _db_conn.cursor()
    rows = cur.execute("SELECT id,type,keyword,window,threshold,webhook FROM alert_rules").fetchall()
    rules = [dict(id=r[0], type=r[1], keyword=r[2], window=r[3], threshold=r[4], webhook=r[5]) for r in rows]
    return {"rules":rules}


@app.delete('/alerts/rules/{rule_id}')
def delete_rule(rule_id: str):
    cur = _db_conn.cursor()
    cur.execute("DELETE FROM alert_rules WHERE id = ?", (rule_id,))
    cur.execute("DELETE FROM alert_state WHERE rule_id = ?", (rule_id,))
    _db_conn.commit()
    return {"status":"deleted","id":rule_id}


def alert_checker_loop():
    while True:
        try:
            cur = _db_conn.cursor()
            now = time.time()
            rows = cur.execute("SELECT id,type,keyword,window,threshold,webhook FROM alert_rules").fetchall()
            for rrow in rows:
                rule = dict(id=rrow[0], type=rrow[1], keyword=rrow[2], window=rrow[3], threshold=rrow[4], webhook=rrow[5])
                if rule.get('type') == 'keyword' and rule.get('keyword'):
                    kw = rule.get('keyword')
                    window = rule.get('window') or 60
                    threshold = rule.get('threshold') or 3
                    since = now - window
                    q = "SELECT count(1) FROM events WHERE ts >= ? AND raw LIKE ?"
                    cnt = cur.execute(q, (since, f"%{kw}%")).fetchone()[0]
                    if cnt >= threshold:
                        # check last sent
                        last = cur.execute("SELECT last_ts FROM alert_state WHERE rule_id = ?", (rule.get('id'),)).fetchone()
                        last_ts = last[0] if last else None
                        if not last_ts or (now - last_ts) > (window/2):
                            alert = {"type":"alert","rule_id":rule.get('id'),"keyword":kw,"count":cnt,"ts":now}
                            r.publish("tarrasmart:events", json.dumps(alert))
                            # record last sent
                            cur.execute("INSERT OR REPLACE INTO alert_state (rule_id,last_ts) VALUES (?,?)", (rule.get('id'), now))
                            _db_conn.commit()
                            # optionally POST to webhook if allowed by whitelist
                            webhook = rule.get('webhook')
                            if webhook:
                                try:
                                    if is_webhook_allowed(webhook):
                                        requests.post(webhook, json=alert, timeout=5)
                                    else:
                                        logger.warning("webhook not allowed by whitelist: %s", webhook)
                                except Exception:
                                    logger.exception("failed to POST webhook %s", webhook)
        except Exception:
            logger.exception("alert_checker_loop error")
        time.sleep(5)


@app.get('/aggregate/sov')
def aggregate_sov(window: Optional[int] = 3600):
    # return counts per channel over the last `window` seconds
    cur = _db_conn.cursor()
    now = time.time()
    since = now - window
    rows = cur.execute("SELECT channel_id, count(1) FROM events WHERE ts >= ? GROUP BY channel_id ORDER BY count(1) DESC", (since,)).fetchall()
    res = [{"channel": r[0] or 'unknown', "count": r[1]} for r in rows]
    return {"window": window, "since": since, "counts": res}


@app.get('/channels')
def list_channels():
    # return distinct channels and basic sentiment summary (avg score, count)
    cur = _db_conn.cursor()
    rows = cur.execute("SELECT channel_id, raw FROM events WHERE channel_id IS NOT NULL").fetchall()
    channels = {}
    for chan, raw in rows:
        if chan is None:
            continue
        if chan not in channels:
            channels[chan] = { 'sent_sum': 0.0, 'sent_count': 0 }
        try:
            obj = json.loads(raw)
            sent = obj.get('sentiment')
            if isinstance(sent, dict) and 'score' in sent:
                channels[chan]['sent_sum'] += float(sent.get('score') or 0)
                channels[chan]['sent_count'] += 1
        except Exception:
            continue

    out = []
    for chan, meta in channels.items():
        avg = None
        if meta['sent_count'] > 0:
            avg = meta['sent_sum'] / meta['sent_count']
        out.append({'channel': chan, 'avg_sentiment': avg, 'count': meta['sent_count']})
    # also include channels with zero sentiment rows (distinct channel ids overall)
    other = cur.execute("SELECT DISTINCT channel_id FROM events WHERE channel_id IS NOT NULL").fetchall()
    for (chan,) in other:
        if not any(x['channel'] == chan for x in out):
            out.append({'channel': chan, 'avg_sentiment': None, 'count': 0})

    return {'channels': out}


@app.post('/export/schedule')
def schedule_export(job: dict):
    # job: {id, channel_id, start_ts, end_ts}
    cur = _db_conn.cursor()
    raw_eid = job.get('id')
    if raw_eid:
        eid = re.sub(r'[^A-Za-z0-9._-]', '_', str(raw_eid))
    else:
        eid = f"e{int(time.time())}"
    start_ts = job.get('start_ts')
    end_ts = job.get('end_ts')
    cur.execute("INSERT OR REPLACE INTO scheduled_exports (id,channel_id,start_ts,end_ts,created_ts,status,filename) VALUES (?,?,?,?,?,?,?)",
                (eid, job.get('channel_id'), start_ts, end_ts, time.time(), 'pending', None))
    _db_conn.commit()
    return {'status':'scheduled','id':eid}


@app.get('/export/list')
def list_exports():
    cur = _db_conn.cursor()
    rows = cur.execute("SELECT id,channel_id,start_ts,end_ts,created_ts,status,filename FROM scheduled_exports ORDER BY created_ts DESC").fetchall()
    res = []
    for r in rows:
        res.append({'id':r[0],'channel_id':r[1],'start_ts':r[2],'end_ts':r[3],'created_ts':r[4],'status':r[5],'filename':r[6]})
    return {'exports':res}


@app.get('/export/download/{eid}')
def download_export(eid: str):
    cur = _db_conn.cursor()
    row = cur.execute("SELECT filename FROM scheduled_exports WHERE id = ?", (eid,)).fetchone()
    if not row or not row[0]:
        return PlainTextResponse('not_ready', status_code=404)
    return PlainTextResponse(f"/exports/{row[0]}")


@app.on_event('startup')
def start_alert_checker():
    t = threading.Thread(target=alert_checker_loop, daemon=True)
    t.start()
