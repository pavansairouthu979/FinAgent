#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -f .venv/bin/python ]; then python3.12 -m venv .venv; fi
. .venv/bin/activate
if [ ! -e .venv/ready ] || [ requirements.txt -nt .venv/ready ]; then
 python -m pip install -r requirements.txt
 touch .venv/ready
fi
if [ ! -e frontend/dist/index.html ]; then
 (cd frontend && npm ci --legacy-peer-deps && npm run build)
fi
python setup_demo.py
exec python run_local.py
