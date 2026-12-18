#!/usr/bin/env bash
# Owner-local, self-contained PostgreSQL 17 custom-format archives only.
# No bind mounts, TCP listeners, network, persistent PGDATA, or raw SQL output.
set -euo pipefail
set +x
umask 077
if [[ $# != 1 || ! -f $1 || -L $1 ]]; then
  echo 'Expected one private regular custom-format archive.' >&2; exit 2
fi
exec 3<"$1"
if ! python3 -c 'import os, stat, sys
s=os.fstat(3)
sys.exit(not (stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and not s.st_mode & 0o077 and os.pread(3,5,0)==b"PGDMP"))'; then
  echo 'Expected an owner-only PostgreSQL custom archive.' >&2; exit 2
fi
cd "$(dirname "$0")/.."
endpoint=${DOCKER_HOST:-$(docker context inspect --format "{{.Endpoints.docker.Host}}")}
[[ $endpoint == unix:///* ]] || { echo "Local Docker socket required." >&2; exit 2; }
unset DOCKER_CONTEXT
export DOCKER_HOST="$endpoint"
image=postgres:17-alpine
container=''
cleanup() {
  if [[ -n $container ]]; then docker rm -f "$container" >/dev/null 2>&1 || true; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
container=$(docker run --pull=never --rm -d --network none --log-driver none \
  --security-opt no-new-privileges --tmpfs /var/lib/postgresql/data:rw,nosuid,nodev,size=2g \
  -e POSTGRES_HOST_AUTH_METHOD=trust "$image" -c listen_addresses='' -c max_logical_replication_workers=0)
db() {
  docker exec -i -u postgres "$container" psql -XqAt -U postgres -v ON_ERROR_STOP=1 -d rehearsal "$@" 2>/dev/null
}
for _ in {1..60}; do
  if docker exec -u postgres "$container" sh -c 'test "$(cat /proc/1/comm)" = postgres && pg_isready -q -U postgres'; then break; fi
  sleep 1
done
docker exec -u postgres "$container" createdb -U postgres rehearsal >/dev/null 2>&1
# Standard roles needed for app grants. A missing platform dependency must fail.
db -c 'create role anon nologin; create role authenticated nologin; create role service_role nologin;'
# V7 reconstructed archives retain this owner. Never grant it login or elevated privileges.
db -c 'create role fixture nologin nosuperuser nobypassrls;'
if ! docker exec -i -u postgres "$container" pg_restore -U postgres -d rehearsal \
  --exit-on-error --single-transaction --no-subscriptions --no-publications <&3 >/dev/null 2>&1; then
  echo 'Restore blocked. Check platform roles, extensions, archive compatibility and available space privately.' >&2; exit 1
fi
exec 3<&-
echo "Archive restored inside disposable database in ${SECONDS}s."
check() {
  { echo "begin read only; set local statement_timeout='30s'; set local search_path=pg_catalog,public;"
    cat "$1"
    echo 'rollback;'
  } | db
}
check scripts/check_beta_schema_052.sql | python3 -c '
import json,sys
r=json.load(sys.stdin)
print("Missing prerequisites:",len(r["missingBase"]),"/ missing candidate markers:",len(r["missingCandidate"]))
sys.exit(0 if r=={"state":"candidate_markers_present","missingBase":[],"missingCandidate":[]} else 1)' || {
  echo 'Candidate schema not ready. No migrations applied.' >&2; exit 1
}
check scripts/check_beta_access_052.sql | python3 -c '
import json,sys
r=json.load(sys.stdin)
print("Access issues:",len(r["issues"]))
sys.exit(0 if r=={"state":"candidate_access_expected","issues":[]} else 1)'
if [[ $(check scripts/check_beta_attendance_v1.sql) != 0 ]]; then
  echo "Attendance dependencies or grants missing. Do not promote this archive." >&2; exit 1
fi
echo 'Schema and access gates passed. Account, file and application checks still required.'
