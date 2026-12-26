#!/usr/bin/env bash
# Optional mobile Linux WebKit supplement; not actual iOS Safari or OS push.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$(realpath "${1:?Provide beta155 static dist directory}")"
printf '%s  %s\n' f0d275a08abb0f95fa3f74f57268f86f64623790d550df352e1bc3606dc49e9d "$root/index.html" \
  47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579 "$root/sw.js" | sha256sum -c -
python tests/beta155_webkit_smoke.py "$root"
python tests/beta155_webkit_daily.py "$root"
log="$(mktemp)"
node tests/reflection-052/note-image-loopback-15-server.mjs >"$log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for _ in $(seq 1 50); do
 if grep -q ready "$log" && kill -0 "$pid" 2>/dev/null; then break; fi
 sleep .2
done
grep -q ready "$log" && kill -0 "$pid" 2>/dev/null
python tests/beta155_webkit_note_gallery.py "$root"
