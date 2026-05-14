#!/usr/bin/env bash
set -euo pipefail

echo "Running local security checks..."

# Install python dev deps if missing
pip install --upgrade pip || true
pip install -r requirements-dev.txt || true

echo "1) Running pytest"
pytest -q || true

echo "2) Running bandit"
bandit -r services -q || true

echo "3) Checking installed package licenses (pip-licenses)"
python - <<'PY'
import sys, subprocess
try:
    import piplicenses
except Exception:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'pip-licenses'])
subprocess.check_call([sys.executable, '-m', 'piplicenses', '--format', 'json'])
PY

echo "4) Run truffleHog or git-secrets manually if installed"
echo "Done. Review outputs for any issues."
