import urllib.request
import json
import time

ASR_URL = 'http://localhost:8001/transcribe'
STREAM_URL = 'http://localhost:8000/stream'

# send a single ASR request to generate an event
payload = json.dumps({"channel_id":"chan-test","sample_text":"Hello from test","lang":"en"}).encode('utf-8')
req = urllib.request.Request(ASR_URL, data=payload, headers={'Content-Type':'application/json'})
try:
    with urllib.request.urlopen(req, timeout=5) as resp:
        print('ASR response status:', resp.status)
        print('ASR response:', resp.read().decode())
except Exception as e:
    print('ASR POST failed:', e)

print('\nListening to SSE for 8 seconds...')
start = time.time()
try:
    with urllib.request.urlopen(STREAM_URL, timeout=10) as s:
        while time.time() - start < 8:
            line = s.readline()
            if not line:
                break
            line = line.strip()
            if line.startswith(b'data:'):
                try:
                    payload = line.split(b'data: ',1)[1].decode('utf-8')
                    print('SSE DATA:', payload)
                except Exception as e:
                    print('SSE parse error', e)
except Exception as e:
    print('SSE connection failed:', e)

print('done')
