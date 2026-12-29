#!/usr/bin/env bash
# Ver.1.0 隔離環境での再検証（Docker・Supabase本番・有料サービス不要）
#
# 使い方:
#   bash tests/verify_v1_local.sh            # 通常（数分）
#   bash tests/verify_v1_local.sh --recovery # 復元・移行の完全再現も含む（10分以上）
#
# 前提:
#   - PostgreSQL 16 以上のクライアント/サーバー（initdb, pg_ctl, psql, pg_dump,
#     pg_restore, pg_dumpall, createdb）。PATH 上になければ
#     /usr/lib/postgresql/<版>/bin を自動で探す。
#   - Python 3.10 以上と psycopg 3（python3 -c 'import psycopg'）
#   - Node.js 22 以上
#   - ブラウザ検証: npm ci --prefix tests/reflection-052 --ignore-scripts の後に
#     tests/reflection-052/node_modules/.bin/playwright install --with-deps chromium webkit
#   - 練習メニューの Python ブラウザ検証（任意）は CI と同じ playwright==1.56.0:
#     仮想環境で python3 -m pip install playwright==1.56.0、その後
#     python3 -m playwright install chromium（OS依存ライブラリが揃っていること）。
#
# 本番DB・本番サイト・実データには一切触れない。クラスタは毎回使い捨てで、
# 終了時に削除する。実機（実iPhone/Android）とSupabase本番の設定は対象外。
set -uo pipefail
cd "$(dirname "$0")/.."

with_recovery=0
[[ ${1:-} == --recovery ]] && with_recovery=1

if ! command -v initdb >/dev/null 2>&1; then
  for dir in $(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V -r); do
    if [[ -x $dir/initdb ]]; then PATH="$dir:$PATH"; export PATH; break; fi
  done
fi

pass=()
fail=()
skip=()

run() {
  local name=$1
  shift
  printf '\n=== %s ===\n' "$name"
  if "$@"; then
    pass+=("$name")
  else
    fail+=("$name")
  fi
}

skip_stage() {
  local name=$1 reason=$2
  printf '\n=== %s: SKIP（%s）===\n' "$name" "$reason"
  skip+=("$name（$reason）")
}

# 1回ごとに新しいクラスタを作り、指定SQLを ON_ERROR_STOP=1 で流す。
# CI（.github/workflows/*.yml）の psql 手順と同じ並びを再現する。
sql_suite() {
  local name=$1 db=$2
  shift 2
  local dir ok=1 out
  dir=$(mktemp -d)
  initdb -D "$dir/data" -U postgres -A trust -E UTF8 --no-locale >/dev/null 2>&1 || { rm -rf "$dir"; echo "initdb 失敗: $name"; return 1; }
  pg_ctl -D "$dir/data" -w -o "-h '' -k $dir -p 5432" -l "$dir/server.log" start >/dev/null 2>&1 || { rm -rf "$dir"; echo "起動失敗: $name"; return 1; }
  createdb -h "$dir" -p 5432 -U postgres "$db" >/dev/null 2>&1
  for file in "$@"; do
    if ! out=$(psql -X -q -h "$dir" -p 5432 -U postgres -d "$db" -v ON_ERROR_STOP=1 -f "$file" 2>&1); then
      printf '失敗: %s（%s）\n%s\n' "$name" "$file" "$(tail -5 <<<"$out")"
      ok=0
      break
    fi
  done
  pg_ctl -D "$dir/data" -m immediate -w stop >/dev/null 2>&1
  rm -rf "$dir"
  [[ $ok == 1 ]] && echo "PASS $name"
  return $((1 - ok))
}

need() {
  command -v "$1" >/dev/null 2>&1
}

# GPS・Garmin連携（PR #58 / #67）はVer.1.1以降。Ver.1.0の配信物と
# マイグレーション候補に実装が混ざっていないことだけを機械的に確認する。
check_v11_scope() {
  local hits
  hits=$(grep -ril --exclude-dir=node_modules --exclude-dir=__pycache__ \
    -e garmin -e '\.gpx' -e '\.tcx' -e 'fit file' \
    index.html sw.js team-notes-052.js reflection-*.mjs preview drafts supabase scripts 2>/dev/null \
    | grep -v 'athlete-analysis-v1/weekly-load-report.md' || true)
  if [[ -n $hits ]]; then
    printf 'Ver.1.1のGPS/Garmin関連が混入しています:\n%s\n' "$hits"
    return 1
  fi
  echo 'GPS・Garmin関連の実装は配信物・候補SQLに含まれていません'
}

# --- 事前条件 ---
missing=''
for tool in initdb pg_ctl psql pg_dump pg_restore pg_dumpall createdb python3 node; do
  need "$tool" || missing+=" $tool"
done
python3 -c 'import psycopg' >/dev/null 2>&1 || missing+=' psycopg(3)'
if [[ -n $missing ]]; then
  printf '前提が不足しています:%s\n' "$missing" >&2
  exit 2
fi
initdb --version | head -1
python3 --version
node --version

# --- 画面なしで確認できる単体テスト ---
run 'アルバム・チャット候補の単体テスト' node --test tests/album-*.test.mjs tests/chat-*.test.mjs
run 'ベータから正式版へのデータ継続判定' node --test tests/beta-promotion-manifest-v1.test.mjs
run 'node 単体テスト（振り返り・通知・チームノート等）' node --test tests/reflection-*-052.test.mjs
run '通知配信ワーカー単体' node tests/push-worker-v1.test.mjs
run '競技分析 計算テスト' node --test drafts/athlete-analysis-v1/*.test.mjs
run 'ベータ配信ステージ' python3 -B tests/test_beta_stage_052.py
run 'ベータ履歴' python3 -B tests/test_beta_history_052.py
run 'アルバム復元照合（架空ファイル）' python3 -B tests/test_album_restore_v1.py
run '練習メニュー静的検査' python3 tests/check_training_static.py
run '練習負荷・ACWR 計算' node -e "require('./tests/training_load.cjs')"
run 'Ver.1.1のGPS・Garmin機能が混入していないこと' check_v11_scope
run '配信物・アイコン・Service Worker の整合性' python3 tests/check_pwa_assets.py

# --- 隔離PostgreSQL（PGlite）でのシナリオ ---
run 'PGlite 隔離DBシナリオ' npm test --prefix tests/reflection-052
run '通知配信キューDB' node tests/reflection-052/push-worker-db.mjs
run 'チャット送信Edgeの失敗・重複・権限失効' node tests/reflection-052/chat-push-sender-edge.mjs
run '旧月謝・保護者権限の変更候補' python3 -B tests/v1_legacy_fee_guard.py
if postgres --version | grep -q 'PostgreSQL) 17[.]'; then
  run '親子権限の取消・競合・復旧' python3 -B tests/v1_revocation_native.py
else
  skip_stage '親子権限の取消・競合・復旧' '対象カタログと同じPostgreSQL 17が必要'
fi
run 'チャット通知ワーカー' node tests/reflection-052/chat-web-push-worker.mjs
run 'チャット通知ワーカーの配布用ファイル照合' cmp drafts/chat-web-push-worker-v1.mjs supabase/functions/chat-push-v1/chat-web-push-worker-v1.mjs

# --- 実PostgreSQLでの競合・権限テスト ---
run '月謝の競合・取消・復元' python3 -B tests/fee_concurrency_v1.py
run '招待コードの競合・再利用防止' python3 -B tests/invite_concurrency_v1.py
run '兄弟姉妹の同時退会と所属権限' python3 -B tests/former_athlete_exit_concurrency_v1.py
run 'チャット・アルバムと健康情報の権限失効' bash tests/run_beta_chat_album_isolated.sh
run 'カタログ比較の差分検知' bash tests/test_v1_catalog_compare.sh
run '振替申請の競合・二重登録防止' python3 -B tests/makeup_concurrency_v1.py
run '投票・チャット・ノートの権限と競合' python3 -B tests/poll_concurrency_v1.py
run '通知チケットの一回限り許可' python3 -B tests/push_concurrency_v1.py

# --- CIと同じSQLチェック（使い捨てクラスタ） ---
run '振替申請スキーマと権限' sql_suite makeup makeup_fixture \
  tests/makeup_fixture.sql drafts/makeup_requests_schema.sql drafts/makeup_request_submit.sql \
  drafts/makeup_request_decide.sql tests/makeup_checks.sql
run 'ランキング・歴代記録の保護' sql_suite ranking ranking_fixture \
  tests/ranking_fixture.sql drafts/athlete_competition_category.sql drafts/team_locations.sql \
  drafts/training_ranking_preferences.sql drafts/shared_distance_ranking.sql tests/ranking_checks.sql \
  drafts/protect_historical_competition_rankings.sql tests/historical_ranking_checks.sql
run '保護者同意の撤回とアルバム閲覧・投稿の前提' sql_suite album_consent album_consent \
  tests/fixtures/album_consent_v1.sql tests/recovery_v1_album_consent.sql
run '日誌マイグレーション連鎖' sql_suite diary diary_fixture \
  tests/diary_fixture.sql \
  supabase/migrations/202612110001_training_customization.sql \
  supabase/migrations/202612110002_training_metric_values.sql \
  supabase/migrations/202612110003_save_training_diary.sql \
  supabase/migrations/202612110004_training_metric_totals.sql \
  supabase/migrations/202612110005_training_metric_series.sql \
  supabase/migrations/202612110006_edit_training_diary.sql \
  supabase/migrations/202612110007_diary_retry.sql \
  supabase/migrations/202612110008_metric_event_scope.sql \
  supabase/migrations/202612110009_metric_scope_enforcement.sql \
  drafts/training_diary_scores.sql tests/diary_checks.sql \
  drafts/training_log_corrections.sql tests/correction_checks.sql

# --- iPhone Safari(WebKit) / Android Chrome(Chromium) ---
if [[ ! -d tests/reflection-052/node_modules ]]; then
  skip_stage 'ブラウザ（iPhone/Android）' 'npm ci --prefix tests/reflection-052 未実行'
else
  browser_tests=(
    invite-identity invite-revoke membership-race makeup-coach poll-pending
    note-pending chat-pending parent-fees offline-root album-retry auth-cleanup
    notification-entry diary-labels browser scoped-chat contact-demo
  )
  run 'ブラウザ: iPhone WebKit / Android Chromium' bash -c '
    rc=0
    for t in '"${browser_tests[*]}"'; do
      if ! node tests/reflection-052/$t.mjs; then echo "失敗: $t"; rc=1; fi
    done
    exit $rc'
fi

# --- 練習メニューの実ブラウザ検証（Python Playwright がある場合） ---
if python3 -c 'import playwright' >/dev/null 2>&1; then
  run '練習メニュー: 招待・下書き・競合・権限・オフライン' python3 tests/training_planner_browser.py
else
  skip_stage '練習メニューの実ブラウザ検証' 'Python Playwright 1.56.0 未導入（冒頭を参照）'
fi

# --- 復元・移行の完全再現 ---
if [[ $with_recovery == 1 ]]; then
  export SAKURA_RECOVERY_BACKEND=${SAKURA_RECOVERY_BACKEND:-local}
  run '復元: 架空スキーマ（0.35→0.40）' bash tests/run_release_recovery_040.sh synthetic
  run '復元: 旧版カタログ照合（0.35→0.52・8区分の差分検知）' bash tests/run_release_recovery_040.sh catalog
else
  skip_stage '復元・移行の完全再現' '--recovery を付けると実行'
fi

printf '\n===== 結果 =====\n'
printf '合格 %d件\n' "${#pass[@]}"
for name in "${pass[@]}"; do printf '  PASS %s\n' "$name"; done
if ((${#skip[@]})); then
  printf '未実行 %d件\n' "${#skip[@]}"
  for name in "${skip[@]}"; do printf '  SKIP %s\n' "$name"; done
fi
if ((${#fail[@]})); then
  printf '不合格 %d件\n' "${#fail[@]}"
  for name in "${fail[@]}"; do printf '  FAIL %s\n' "$name"; done
  exit 1
fi
printf '不合格 0件\n'
