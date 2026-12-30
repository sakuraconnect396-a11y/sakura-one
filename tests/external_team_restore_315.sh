#!/usr/bin/env bash
# Linux/WSL2 only. One disposable network namespace and two fresh socket-only clusters.
set -euo pipefail
cd "$(dirname "$0")/.."
test "$(id -u)" -ne 0
rest=''
if [[ -n ${3:-} ]]; then rest=$(realpath "$3"); fi
exec env -i TEST_POSTGREST="$rest" PATH=/usr/lib/postgresql/17/bin:/usr/bin:/bin HOME=/nonexistent \
 TEST_GOTRUE="$(realpath "${1:?path to reviewed GoTrue binary}")" \
 PG_NODE_CLIENT="$(realpath "${2:?path to Node pg module}")" \
 unshare -Urn sh -c 'ip link set lo up && unshare -U --map-user=1000 --map-group=1000 python3 -B tests/external_team_restore_315.py'
