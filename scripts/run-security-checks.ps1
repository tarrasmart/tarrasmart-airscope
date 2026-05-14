Write-Host "Running local security checks..."

python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt

Write-Host "1) Running pytest"
pytest -q

Write-Host "2) Running bandit"
bandit -r services -q

Write-Host "3) Checking installed package licenses (pip-licenses)"
python - <<'PY'
import sys, subprocess
try:
    import piplicenses
except Exception:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'pip-licenses'])
subprocess.check_call([sys.executable, '-m', 'piplicenses', '--format', 'json'])
PY

Write-Host "4) Run truffleHog or git-secrets manually if installed"
Write-Host "Done. Review outputs for any issues."
