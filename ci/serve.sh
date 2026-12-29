# Source this file in a disposable checkout. Keep the demo DB out of the working tree.
set -euo pipefail
tmp=$(mktemp -d)
server=''
cleanup() {
  if [[ -n "$server" ]]; then
    kill "$server" 2>/dev/null || true
    wait "$server" 2>/dev/null || true
  fi
  rm -rf "$tmp"
}
trap cleanup EXIT
export DB_PATH="$tmp/notes.db"
unset REDIS_URL
python3 -m venv "$tmp/env"
py="$tmp/env/bin/python"
"$py" -m pip install -q -r requirements.txt
"$py" manage.py migrate --noinput
"$py" -m daphne -b 127.0.0.1 -p 8000 board.asgi:application &
server=$!
curl -fsS --retry 15 --retry-connrefused --retry-delay 1 http://127.0.0.1:8000/notes/
kill -0 "$server"
curl -fsS -H 'Content-Type: application/json' \
  -d '{"token":"125bca61-515a-4571-b336-9c91a61369a9","body":"Leave the key at reception."}' \
  http://127.0.0.1:8000/notes/
