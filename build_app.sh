#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "[1/3] Checking Python..."
python3 --version

echo "[2/3] Installing/Updating PyInstaller..."
python3 -m pip install --upgrade pip pyinstaller

echo "[3/3] Building cleaner-planner executable..."
python3 -m PyInstaller --noconfirm --clean --name cleaner-planner --onefile --windowed app.py

echo
echo "Done. Your app is here:"
echo "  dist/cleaner-planner"
