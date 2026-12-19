#!/usr/bin/env bash
set -eu
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -q -r requirements.txt
exec python -m uvicorn app:app --port "${PORT:-8000}" --no-access-log
