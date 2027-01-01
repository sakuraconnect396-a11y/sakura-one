#!/usr/bin/env bash
# Linux/WSL2 only. One disposable network namespace and two fresh socket-only clusters.
set -euo pipefail
cd "$(dirname "$0")/.."
test "$(id -u)" -ne 0
rest=''
if [[ -n ${3:-} ]]; then rest=$(realpath "$3"); fi
browser=()
if [[ -n ${4:-} ]]; then
  test -n "$rest"
  test -x "$4"
  mode=BROWSER_PY
  if [[ ${5:-} == --push ]]; then mode=PUSH_PY; fi
  browser=("$mode"="$(realpath -s "$4")" SAKURA_BETA_DIST="$(realpath "${SAKURA_BETA_DIST:?candidate directory}")"
    SAKURA_TEST_CHROMIUM="${SAKURA_TEST_CHROMIUM:?local Chromium}" PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-}"
    FONTCONFIG_FILE="${FONTCONFIG_FILE:-}" LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"
    PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS="${PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS:-0}")
fi
exec env -i "${browser[@]}" PYTHONDONTWRITEBYTECODE=1 TEST_POSTGREST="$rest" PATH=/usr/lib/postgresql/17/bin:/usr/bin:/bin HOME=/nonexistent \
 TEST_GOTRUE="$(realpath "${1:?path to reviewed GoTrue binary}")" \
 PG_NODE_CLIENT="$(realpath "${2:?path to Node pg module}")" \
 unshare -Urn sh -c 'ip link set lo up && unshare -U --map-user=1000 --map-group=1000 python3 -B tests/external_team_restore_315.py'
