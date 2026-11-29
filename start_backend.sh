#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/backend"
if [ ! -d "venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv venv
fi
source venv/bin/activate
pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
echo ""
echo "Backend starting at http://127.0.0.1:8000"
echo "API docs: http://127.0.0.1:8000/docs"
echo ""
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
