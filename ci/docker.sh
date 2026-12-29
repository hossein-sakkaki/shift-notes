#!/usr/bin/env bash
set -euo pipefail
export COMPOSE_PROJECT_NAME="shiftnotes_test_$$_$RANDOM"
tmp=$(mktemp -d)
cleanup() {
  if [[ $? != 0 ]]; then docker compose logs --tail 80; fi
  docker compose down --volumes
  rm -rf "$tmp"
}
trap cleanup EXIT
python3 -m venv "$tmp/env"
source "$tmp/env/bin/activate"
python -m pip install -q -r requirements-dev.txt playwright
python manage.py makemigrations --check --dry-run
python manage.py test
node --test tests/outbox.test.mjs
docker compose config -q
docker compose up --build -d
wait_for_api() {
  curl -fsS --retry 30 --retry-all-errors --retry-delay 1 http://127.0.0.1:8000/notes/ -o "$1"
}
wait_for_api "$tmp/empty.json"
python smoke.py
python -m playwright install chromium
python tests/reload.py
wait_for_api "$tmp/before.json"
docker compose restart api
wait_for_api "$tmp/after.json"
cmp "$tmp/before.json" "$tmp/after.json"
echo 'PASS: saved notes survived the API restart'
