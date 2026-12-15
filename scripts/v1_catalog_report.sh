#!/usr/bin/env bash
# 本番相当のカタログ定義を「読み取り専用」で採取し、隔離環境の参照値と
# 機械的に比較するための道具。アプリの行は取得しない。DDL・DMLは一切実行しない。
#
#   bash scripts/v1_catalog_report.sh local            # 参照値（隔離クラスタ）を作る
#   bash scripts/v1_catalog_report.sh production       # 承認済みDBから採取（要 --confirm-read-only）
#   bash scripts/v1_catalog_report.sh compare <参照> <採取>
#
# 本番へ実行するときの前提:
#   - 開発責任者の承認がある読み取り専用の接続情報を SAKURA_CATALOG_DSN に入れる
#     （コマンドライン引数やGitには絶対に書かない。ログにも出さない）
#   - --confirm-read-only を明示する。付け忘れは即中止
#   - 採取結果は既定で /tmp に書き、Git・チャット・CIへ入れない
set -uo pipefail
cd "$(dirname "$0")/.."

usage() {
  sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'
  exit 2
}

find_pg() {
  if ! command -v initdb >/dev/null 2>&1; then
    local dir
    for dir in $(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V -r); do
      [[ -x $dir/initdb ]] && { PATH="$dir:$PATH"; export PATH; break; }
    done
  fi
  command -v initdb >/dev/null 2>&1 || { echo 'PostgreSQL 16以上のツールが見つかりません' >&2; exit 2; }
}

# 第1引数は出力先、残りは psql の接続先（接続文字列1つ、または -h/-p/-U/-d の組）。
# 接続先は引用符を保ったまま渡す（URLに & などが入っても壊さない）。
catalog_psql() {
  if [[ ${1:-} == "${SAKURA_CATALOG_DSN:-}" && -n ${SAKURA_CATALOG_DSN:-} && ${CATALOG_PRODUCTION:-} == 1 ]]; then
    psql -X -At -q -v ON_ERROR_STOP=1 --single-transaction "$1" \
      -c 'SET TRANSACTION READ ONLY' \
      -c "DO \$guard\$ BEGIN IF current_setting('transaction_read_only') <> 'on' OR current_setting('default_transaction_read_only') <> 'on' THEN RAISE EXCEPTION 'Read-only session required'; END IF; END \$guard\$;" "${@:2}"
  else
    psql -X -At -q -v ON_ERROR_STOP=1 "$@"
  fi
}

fingerprints() {
  local out=$1
  shift
  catalog_psql "$@" -f scripts/v1_catalog_fingerprint.sql >"$out/fingerprint.txt" || return 1
  python3 scripts/check_v1_legacy.py >"$out/legacy-check.sql" || return 1
  catalog_psql "$@" -f "$out/legacy-check.sql" >"$out/legacy-columns.txt" || return 1
  catalog_psql "$@" -f scripts/check_beta_schema_052.sql >"$out/beta-schema.txt" || return 1
  catalog_psql "$@" -f scripts/check_beta_access_052.sql >"$out/beta-access.json" || return 1
  catalog_psql "$@" -c 'show server_version' >"$out/server-version.txt" || return 1
  test -s "$out/fingerprint.txt" && test -s "$out/legacy-columns.txt"
}

case "${1:-}" in
  local)
    find_pg
    out=${2:-$(mktemp -d /tmp/v1-catalog-reference-XXXXXX)}
    mkdir -p "$out"
    dir=$(mktemp -d)
    initdb -D "$dir/data" -U postgres -A trust -E UTF8 --no-locale >/dev/null || { rm -rf "$dir"; exit 1; }
    pg_ctl -D "$dir/data" -w -o "-h '' -k $dir -p 5432" -l "$dir/server.log" start >/dev/null || { rm -rf "$dir"; exit 1; }
    createdb -h "$dir" -p 5432 -U postgres reference
    ok=1
    for file in tests/fixtures/legacy_catalog_platform.sql \
                tests/fixtures/legacy_catalog_schema.sql \
                tests/fixtures/legacy_table_grants_v1.sql; do
      psql -X -q -h "$dir" -p 5432 -U postgres -d reference -v ON_ERROR_STOP=1 -f "$file" >/dev/null || { echo "失敗: $file" >&2; ok=0; break; }
    done
    if [[ $ok == 1 ]]; then
      fingerprints "$out" -h "$dir" -p 5432 -U postgres -d reference || ok=0
    fi
    pg_ctl -D "$dir/data" -m immediate -w stop >/dev/null 2>&1
    rm -rf "$dir"
    if [[ $ok == 1 ]]; then
      printf '参照値を %s に保存しました\n' "$out"
    else
      printf '参照値の作成に失敗しました\n' >&2
      exit 1
    fi
    ;;
  production)
    shift
    confirm=''
    out=''
    while (($#)); do
      case $1 in
        --confirm-read-only) confirm=1 ;;
        --out) [[ $# -ge 2 && -n $2 ]] || usage; out=$2; shift ;;
        *) echo "不明な引数: $1" >&2; exit 2 ;;
      esac
      shift
    done
    [[ -n $confirm ]] || { echo '中止: --confirm-read-only がありません。本番への実行は明示確認が必須です' >&2; exit 2; }
    [[ -n ${SAKURA_CATALOG_DSN:-} ]] || { echo '中止: SAKURA_CATALOG_DSN が未設定です' >&2; exit 2; }
    command -v psql >/dev/null 2>&1 || { echo 'psql が見つかりません' >&2; exit 2; }
    umask 077
    if [[ -z $out ]]; then
      out=$(mktemp -d /tmp/v1-catalog-production-XXXXXX) || exit 1
    else
      mkdir -m 700 -- "$out" || { echo "中止: 出力先は未作成の専用ディレクトリを指定してください" >&2; exit 2; }
    fi
    export PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=300000 -c lock_timeout=15000"
    # 二重の安全弁: 接続後に読み取り専用であることを確認してから採取する。
    readonly_check=$(psql -X -At -q -v ON_ERROR_STOP=1 "$SAKURA_CATALOG_DSN" --single-transaction \
      -c 'show default_transaction_read_only' -c 'show transaction_read_only' | tr '\n' ' ')
    if [[ $readonly_check != "on on " ]]; then
      echo '中止: 読み取り専用セッションを確認できませんでした' >&2
      exit 1
    fi
    version_num=$(psql -X -At -q -v ON_ERROR_STOP=1 "$SAKURA_CATALOG_DSN" -c 'show server_version_num') || exit 2
    [[ $version_num =~ ^[0-9]+$ ]] && (( version_num >= 160000 )) || { echo '中止: PostgreSQL 16以上が必要です' >&2; exit 2; }
    # 書き込み系の文は読み取り専用トランザクションが拒否する。
    echo '読み取り専用セッションを確認しました。定義情報のみ採取します。'
    export CATALOG_PRODUCTION=1
    if ! fingerprints "$out" "$SAKURA_CATALOG_DSN"; then
      echo '採取に失敗しました。本番は変更していません。' >&2
      exit 1
    fi
    printf '採取結果を %s に保存しました。Git・チャット・CIへ入れないでください。\n' "$out"
    ;;
  compare)
    ref=${2:-}
    got=${3:-}
    [[ -d $ref && -d $got ]] || usage
    for dir in "$ref" "$got"; do
      for name in fingerprint.txt legacy-columns.txt beta-schema.txt beta-access.json server-version.txt; do
        [[ -s "$dir/$name" ]] || { echo "中止: 必須出力不足 $name" >&2; exit 2; }
      done
      awk -F '|' 'NF!=3 || $2 !~ /^[0-9]+$/ || length($3)!=64 || $3 ~ /[^0-9a-f]/ || seen[$1]++ {bad=1} END {exit (bad || NR!=17)}' "$dir/fingerprint.txt" || { echo '中止: fingerprint形式または区分数が不正' >&2; exit 2; }
      version=$(cat "$dir/server-version.txt")
      [[ $version =~ ^([0-9]+) ]] && (( BASH_REMATCH[1] >= 16 )) || { echo '中止: PostgreSQL版が不正' >&2; exit 2; }
    done
    failed=0
    compare_file() {
      local name=$1
      if diff -q "$ref/$name" "$got/$name" >/dev/null 2>&1; then
        printf '一致 %s\n' "$name"
      else
        printf '不一致 %s\n' "$name"
        diff -u "$ref/$name" "$got/$name" | head -40
        failed=1
      fi
    }
    compare_file fingerprint.txt
    compare_file legacy-columns.txt
    compare_file beta-schema.txt
    compare_file beta-access.json
    printf 'PostgreSQL版 参照=%s 採取=%s\n' "$(cat "$ref/server-version.txt" 2>/dev/null)" "$(cat "$got/server-version.txt" 2>/dev/null)"
    if [[ $failed == 1 ]]; then
      printf '判定: 保留（差分あり。権限を自動で変更しない）\n'
      exit 1
    fi
    printf '判定: 一致（定義・権限・関数・RLSの17区分が隔離参照値と一致）\n'
    ;;
  *) usage ;;
esac
