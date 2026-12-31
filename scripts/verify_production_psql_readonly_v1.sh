#!/usr/bin/env bash
set -euo pipefail

readonly ca='/mnt/c/Users/和也/AppData/Local/SAKURA-ONE/private/prod-ca-2021.crt'
readonly host='aws-1-ap-northeast-1.pooler.supabase.com'
readonly db_user='postgres.svpuclllwqcyqyvfsrse'

if ! command -v psql >/dev/null 2>&1; then
  echo 'psql is not installed or is not on PATH.' >&2
  exit 2
fi
if [[ ! -r "$ca" ]]; then
  echo 'The Supabase CA certificate is not readable at the configured path.' >&2
  exit 2
fi

exec env -i "PATH=$PATH" "HOME=${HOME:-/tmp}" \
  PGHOST="$host" \
  PGPORT=5432 \
  PGUSER="$db_user" \
  PGDATABASE=postgres \
  PGPASSFILE=/dev/null \
  PGSSLMODE=verify-full \
  PGSSLROOTCERT="$ca" \
  PGCONNECT_TIMEOUT=15 \
  PGOPTIONS='-c default_transaction_read_only=on' \
  psql -X -W -v ON_ERROR_STOP=1 -P pager=off \
    -c "BEGIN READ ONLY; SELECT current_user, current_database(), current_setting('server_version_num')::int / 10000 AS pg_major, current_setting('transaction_read_only') AS read_only, (SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()) AS tls; ROLLBACK;" \
    -c '\\conninfo'
