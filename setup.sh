#!/bin/bash
set -eu
cd -- "$(dirname "$0")"
for bin in ffmpeg ffprobe zenity; do command -v "$bin" >/dev/null || { echo "Install $bin first"; exit 1; }; done
/usr/bin/python3 -EsB -c 'import sys,PIL; assert sys.version_info>=(3,11)' || { echo "Install Python 3.11+ and python3-pil for /usr/bin/python3"; exit 1; }
if [[ ! -x .venv/bin/python ]];then python3 -m venv .venv;fi
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
.venv/bin/python -B -c 'import cv2,numpy;print("Ready. Run ./go desk")'
