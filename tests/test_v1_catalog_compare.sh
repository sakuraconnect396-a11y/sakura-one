#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/ref" "$tmp/got"
for i in $(seq 1 17); do
 printf 'category_%02d|1|%064d\n' "$i" 0
done > "$tmp/ref/fingerprint.txt"
printf '137|[]\n' > "$tmp/ref/legacy-columns.txt"
printf 'base_missing_or_unprotected\n' > "$tmp/ref/beta-schema.txt"
printf '{"status":"blocked"}\n' > "$tmp/ref/beta-access.json"
printf '17.12\n' > "$tmp/ref/server-version.txt"
reset_got() { cp "$tmp/ref/"* "$tmp/got/"; }
expect() {
 local expected=$1 actual=0
 bash scripts/v1_catalog_report.sh compare "$tmp/ref" "$tmp/got" >"$tmp/output" 2>&1 || actual=$?
 if [[ $actual != "$expected" ]]; then cat "$tmp/output"; echo "Expected $expected, got $actual" >&2; exit 1; fi
}
reset_got; expect 0
reset_got; sed -i '1s/|1|/|2|/' "$tmp/got/fingerprint.txt"; expect 1
reset_got; : > "$tmp/got/legacy-columns.txt"; expect 2
reset_got; sed -i '17d' "$tmp/got/fingerprint.txt"; expect 2
reset_got; sed -i '17s/category_17/category_01/' "$tmp/got/fingerprint.txt"; expect 2
reset_got; sed -i '1s/000$/xyz/' "$tmp/got/fingerprint.txt"; expect 2
reset_got; printf '15.9\n' > "$tmp/got/server-version.txt"; expect 2
echo 'PASS: seven offline comparison cases'
