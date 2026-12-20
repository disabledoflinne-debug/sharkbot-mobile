#!/usr/bin/env bash
cd "$(dirname "$0")"
if command -v node >/dev/null 2>&1; then
  node servidor.js
elif command -v python3 >/dev/null 2>&1; then
  python3 servidor.py
else
  echo "Instale o Node.js (nodejs.org) ou o Python 3 (python.org) e tente de novo."
fi
