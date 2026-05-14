# Changelog

All notable changes to this project will be documented in this file.

## [0.1.0] - 2026-05-15
### Added
- Initial open-source scaffold for Tarrasmart AirScope (demo): microservices for ASR, CV, NLP, and Dashboard.
- FastAPI-based services: `services/asr`, `services/cv`, `services/nlp`, `services/dashboard`, `services/orchestrator`.
- Redis pub/sub event bus integration and SSE stream for real-time dashboard.
- SQLite persistence for events, scheduled exports, and alert rules.
- Export worker to generate CSV exports and download endpoint.
- Alerts engine with rule persistence and optional webhook POSTs (whitelisted hosts only).
- Basic frontend dashboard at `services/dashboard/static/index.html` with charts and transcripts UI.
- CI workflows: test runner and security scans (truffleHog, bandit, OSSF Scorecard).
- Security improvements: CSV-injection mitigation, filename sanitization, webhook whitelist, `.gitignore` for data artifacts, `SECURITY.md`.
- Basic unit test for export endpoint and development requirements file.

### Fixed
- Various runtime errors and robustness issues in the dashboard service (logging, error handling).

### Notes
- Some components are simulated for demo purposes (CV and ASR may return simulated events). See `README.md` for guidance on enabling real models.
- Before publishing or using with real data, review `SECURITY.md` and `RELEASE_CHECKLIST.md`.
