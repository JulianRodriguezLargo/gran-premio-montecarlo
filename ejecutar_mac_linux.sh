#!/bin/sh
# Gran Premio Monte Carlo - lanzador para macOS y Linux
cd "$(dirname "$0")" || exit 1
python3 -c "import pygame" 2>/dev/null || python3 -m pip install --user pygame || python3 -m pip install --user pygame-ce
python3 main.py
