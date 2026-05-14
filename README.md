[Tarrasmart AirScope](#)
=================================

Lightweight, open-source scaffold for real-time broadcast analytics — voice, video, and NLP pipelines that demonstrate how to build a low-latency, multi-channel media monitoring platform.

<p align="center">
	<a href="https://github.com/tarrasmart/tarrasmart-airscope">
		<img src="assets/tarrasmart-airscope-logo.svg" alt="Tarrasmart AirScope" width="360" />
	</a>
</p>

<!-- Screenshot preview -->
<p align="center">
	<img src="assets/screencapture.png" alt="Tarrasmart AirScope dashboard" width="800" />
</p>

[![License: MIT](https://img.shields.io/badge/License-MIT-FFB900.svg)](LICENSE) [![Release](https://img.shields.io/badge/release-v0.1.0-FFB900.svg)](#)
[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-FFB900.svg)](#) [![GHCR](https://img.shields.io/badge/GHCR-ready-FFB900.svg)](#)
[![Docker Hub](https://img.shields.io/badge/Docker%20Hub-ready-FFB900.svg)](#) [![Python](https://img.shields.io/badge/python-3.10%2B-FFB900.svg)](https://www.python.org/)
[![Docker Compose](https://img.shields.io/badge/docker--compose-ready-FFB900.svg)](https://docs.docker.com/compose/)

Embedding the logo
------------------
You can display the project logo and badge in your own README or documentation. Example Markdown and HTML usage (the `assets/` folder contains `tarrasmart-airscope-logo.svg`):

Markdown:

```markdown
[![Tarrasmart AirScope](assets/tarrasmart-airscope-logo.svg)](https://github.com/tarrasmart/tarrasmart-airscope)
```

HTML (inline, recommended for control over size):

```html
<a href="https://github.com/tarrasmart/tarrasmart-airscope">
	<img src="assets/tarrasmart-airscope-logo.svg" alt="Tarrasmart AirScope" width="360" />
</a>
```

Docker / Compose commands
-------------------------
Quick reference of useful Docker commands when developing locally. Replace `docker-compose` with `docker compose` if using Compose V2.

```bash
# Build all images (using docker-compose)
docker-compose build

# Build and start all services (detached)
docker-compose up --build -d

# View logs for all services
docker-compose logs -f

# Stop and remove containers
docker-compose down

# Rebuild a single service
docker-compose build services/asr
```



Key Capabilities (demo skeleton)
- Real-time ASR (Automatic Speech Recognition) — simulated or optional Whisper integration
- Computer vision: scene detection and logo spotting (simulated)
- NLP: sentiment analysis and keyword spotting (rule-based demo)
- Pub/Sub event bus (Redis) for decoupled services
- Live dashboard with Server-Sent Events (SSE) for real-time monitoring

Why this repo
----------------
This repository provides a minimal, runnable reference architecture you can use to prototype a production-grade broadcast monitoring stack. It is intentionally modular so you can replace any simulated component with a model of your choice (Whisper, YOLO, HuggingFace, etc.).

Repository layout
------------------
- `services/asr` — ASR service (FastAPI). Optional faster-whisper integration via `USE_WHISPER`.
- `services/cv` — Computer-vision service (FastAPI)
- `services/nlp` — NLP service (FastAPI)
- `services/dashboard` — Live dashboard (FastAPI + SSE + simple HTML client)
- `services/orchestrator` — Simple simulator that calls the three services to generate events
- `docker-compose.yml` — compose file to run the full stack locally
- `LICENSE` — MIT license for the entire repository

Quick start (recommended: Docker)
---------------------------------
1. Build and run everything with Docker Compose:

```bash
docker-compose up --build
```

2. Open the live dashboard in your browser:

http://localhost:8000
API Examples
------------
Below are quick `curl` examples to exercise the demo endpoints provided by the scaffold. Replace `localhost` with your deployed host or container service name when running in Docker Compose.

- Transcribe (ASR) — simulated text or optional Whisper path (POST):

```bash
curl -s -X POST http://localhost:8001/transcribe \
	-H "Content-Type: application/json" \
	-d '{"channel_id":"chan1","sample_text":"This is a sample transcript","lang":"en"}' | jq
```

- Analyze frame (CV) — simulated scene/logo detection (POST):

```bash
curl -s -X POST http://localhost:8002/analyze_frame \
	-H "Content-Type: application/json" \
	-d '{"channel_id":"chan1","frame_ts": 1620000000}' | jq
```

- Analyze text (NLP) — sentiment & keyword spotting (POST):

```bash
curl -s -X POST http://localhost:8003/analyze_text \
	-H "Content-Type: application/json" \
	-d '{"channel_id":"chan1","text":"I love this product, great launch ad"}' | jq
```

- SSE Live Stream — events published by services (open in browser or use `curl`):

```bash
curl http://localhost:8000/stream
```

Direct local (Python) quickstart
--------------------------------
1. Install dependencies for each service (example):

```bash
python -m pip install -r services/asr/requirements.txt
python -m pip install -r services/cv/requirements.txt
python -m pip install -r services/nlp/requirements.txt
python -m pip install -r services/dashboard/requirements.txt
```

2. Start a Redis server (used as pub/sub event bus):

```bash
redis-server
```

3. Start services (examples):

```bash
uvicorn services.dashboard.app:app --reload --port 8000
uvicorn services.asr.app:app --reload --port 8001
uvicorn services.cv.app:app --reload --port 8002
uvicorn services.nlp.app:app --reload --port 8003
```

Configuration highlights
------------------------
- `USE_WHISPER` (env): set to `true` to enable faster-whisper transcription path in `services/asr`.
- `WHISPER_MODEL` (env): model name for faster-whisper (ex: `small`, `medium`, `base`)
 - `WEBHOOK_WHITELIST` (env): comma-separated hostnames allowed for alert webhook POSTs. If unset, external webhooks are disabled (safer for demos).

Security notes
--------------
- This demo stores raw event payloads in a local SQLite DB and may write exports to an `exports/` folder. Do not run this with production PII or secrets. Review `SECURITY.md` for guidance.

License & attribution
----------------------
This project is published under the MIT License. See the repository `LICENSE` file for full text. Each service includes a `LICENSE_NOTICE` file linking to the root license.

Branding & Trademark
--------------------
This repository is a demo implementation of Tarrasmart AirScope. "Tarrasmart" and related logos are trademarks of the Tarrasmart organization. Please do not use the Tarrasmart name, logo, or trademarks in public-facing products, services, or distributions without prior written permission.

If you want to reference this project in your work, use a clear attribution such as "Tarrasmart AirScope (demo) — https://tarrasmart.com". To request permission to use the name or logo, contact the Tarrasmart team via https://tarrasmart.com/contact.

When forking or redistributing this demo, keep the `LICENSE` and `SECURITY.md` files intact and make it clear that the repository is a reference/demo implementation, not a production service.

Contributing
------------
Contributions are welcome. Please open issues or pull requests and follow standard GitHub contribution norms.

Code of Conduct
---------------
Be respectful and professional. Report unacceptable behavior to the repository maintainers.

Contacts / Maintainers
---------------------
Tarrasmart Team

Tags
----
ASR, Computer Vision, NLP, Broadcast Analytics, Real-Time, SSE, Docker




