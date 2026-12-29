#!/bin/sh
# Start Airflow for reading past days again (docs/rebuild-past-days.md), for this computer alone. Ctrl+C stops it.
set -eu
cd "$(dirname "$0")/.."
ROOT=$(pwd -P)
BIN=$ROOT/.venv-airflow/bin
PORT=${GROCERY_AIRFLOW_PORT:-8089}
ADDRESS=http://127.0.0.1:$PORT
if [ ! -x "$BIN/airflow" ]; then
  echo "no .venv-airflow here: docs/operations.md, \"Reading past days again\", says how to make it" >&2
  exit 1
fi
# 7 is curl's word for a port nobody listens on. A program that holds the port and does not answer in 5 s counts as one
# that does.
heard=0
curl -s -m 5 -o /dev/null "$ADDRESS/" || heard=$?
if [ "$heard" -ne 7 ]; then
  echo "something already answers at $ADDRESS: stop it first" >&2
  exit 1
fi
# One Airflow in this folder, whatever its port: a second would run a step of its own beside the first one's.
case "$(ps -A -ww -o args=)" in *"$BIN/airflow scheduler"*)
  echo "Airflow already runs from $ROOT: stop it first" >&2
  exit 1 ;;
esac
export AIRFLOW_HOME="$ROOT/data/airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$ROOT/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__CORE__PARALLELISM=1          # one step at a time on the whole machine
export AIRFLOW__API__HOST=127.0.0.1          # the page for this computer alone
export AIRFLOW__API__PORT="$PORT"
export AIRFLOW__API__WORKERS=1
export AIRFLOW__CORE__EXECUTION_API_SERVER_URL="$ADDRESS/execution/"
export PATH="$BIN:$PATH"
mkdir -p "$AIRFLOW_HOME"
chmod 700 "$AIRFLOW_HOME"                    # the page's password is written there, in files any account could read
airflow db migrate > "$AIRFLOW_HOME/migrate.txt" 2>&1 || { cat "$AIRFLOW_HOME/migrate.txt" >&2; exit 1; }
# Each part runs in a session of its own, so Ctrl+C reaches this script alone and `stop` ends the parts in its order.
start() {
  "$BIN/python" -c 'import os, sys; os.setsid(); os.execv(sys.argv[1], sys.argv[1:])' "$BIN/airflow" "$@" \
    > "$AIRFLOW_HOME/$1.txt" 2>&1 &
}
frozen() {   # the process given and every one under it, each stopped as it is found: none starts another meanwhile
  kill -STOP "$1" 2>/dev/null || true
  echo "$1"
  for child in $(pgrep -P "$1" || true); do frozen "$child"; done
}
api= scheduler= processor=
stop() {
  trap '' INT TERM HUP
  # The page's server first: with it gone, a step cut off below cannot report itself failed, so the next start runs it
  # again. The scheduler told to stop waits for the running step to end, so everything under it is killed at once: found
  # by the scheduler's process group, which its workers keep when the scheduler itself has died.
  if [ -n "$api" ]; then kill "$api" 2>/dev/null || true; wait "$api" 2>/dev/null || true; fi
  if [ -n "$scheduler" ]; then
    steps=$(for one in $(pgrep -g "$scheduler" || true); do [ "$one" = "$scheduler" ] || frozen "$one"; done)
    kill "$scheduler" 2>/dev/null || true
    [ -z "$steps" ] || kill -KILL $steps 2>/dev/null || true
    wait "$scheduler" 2>/dev/null || true
  fi
  if [ -n "$processor" ]; then kill "$processor" 2>/dev/null || true; wait "$processor" 2>/dev/null || true; fi
}
trap 'stop; exit 0' INT TERM HUP
trap stop EXIT
start api-server --worker-timeout 10; api=$!         # a stop waits this long, not 120 s, for a request still open
start scheduler --skip-serve-logs; scheduler=$!      # without the switch it opens a second port for its logs
start dag-processor; processor=$!
# The Mac kept awake until this script ends. Never waited for, since it waits for this script: Ctrl+C would hang. No
# planted bug holds that, since only a Mac has the command (tests_airflow/test_start.py would catch it there).
if command -v caffeinate > /dev/null; then caffeinate -i -w $$ & fi
alive() { kill -0 "$api" 2>/dev/null && kill -0 "$scheduler" 2>/dev/null && kill -0 "$processor" 2>/dev/null; }
until curl -fs -o /dev/null "$ADDRESS/api/v2/monitor/health"; do
  alive || { echo "Airflow did not start: read the .txt files in $AIRFLOW_HOME" >&2; exit 1; }
  sleep 1
done
echo "Airflow is at $ADDRESS, on this computer only."
"$BIN/python" -c 'import json, sys
for user, password in json.load(open(sys.argv[1])).items(): print(f"User {user}, password {password}. Ctrl+C stops it.")' \
  "$AIRFLOW_HOME/simple_auth_manager_passwords.json.generated"
while alive; do sleep 2; done
echo "a part of Airflow stopped by itself: read the .txt files in $AIRFLOW_HOME" >&2
exit 1
