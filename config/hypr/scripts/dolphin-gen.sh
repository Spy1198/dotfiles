#!/usr/bin/env bash
# Kvantum theme for Dolphin and the other Qt apps; kvantum-gen.py does the work.
exec python3 "$(dirname "$(readlink -f "$0")")/kvantum-gen.py" "$@"
