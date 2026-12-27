#!/usr/bin/env bash
# Requires PG17 tools and node pg. The cluster accepts Unix socket connections only.
set -euo pipefail
cd "$(dirname "$0")/.."
dir=$(mktemp -d /tmp/sakura-joint-XXXXXXXX)
export PGHOST="$dir" PGPORT=55579 PGUSER=postgres PGDATABASE=postgres
unset PGSERVICE PGSERVICEFILE PGOPTIONS PGHOSTADDR
initdb -D "$dir/db" -U postgres -A trust --no-locale -E UTF8 >/dev/null
pg_ctl -D "$dir/db" -l "$dir/server.log" -o "-k $dir -h '' -p $PGPORT" -w start
trap 'pg_ctl -D "$dir/db" -m fast -w stop' EXIT
psql -Xq -v ON_ERROR_STOP=1 -f tests/joint_fixture_269.sql
pg_dump -s > "$dir/fixture.sql"
PGOPTIONS='-c sakura.isolated_joint_test=yes' psql -Xq -v ON_ERROR_STOP=1 -f drafts/joint_attendance_269_review.sql
node tests/joint_native_269.cjs
