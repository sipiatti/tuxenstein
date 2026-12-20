#!/bin/sh
# Tuxenstein indító – a projekt mappájából vagy bárhonnan: ./tuxenstein.sh [--fullscreen] [--mute]
cd "$(dirname "$0")" && exec python3 -m tuxenstein "$@"
