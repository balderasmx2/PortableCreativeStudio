#!/bin/bash
set -eu
cd -- "$(dirname "$0")"
/usr/bin/python3 -EsB -m unittest discover
for tool in lens motion stop; do
 (cd modules/$tool; ../../.venv/bin/python -B -m unittest discover)
done
.venv/bin/python -B -m unittest transfer_checks conform_checks adaptive_checks warp_checks
