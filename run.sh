#!/bin/sh
cd "$(dirname "$0")" || exit 1

if ! .venv/bin/python -c "import textual, psutil" 2>/dev/null; then
    python3 -m venv .venv || exit 1
    .venv/bin/pip install -r requirements.txt || exit 1
fi

.venv/bin/python main.py