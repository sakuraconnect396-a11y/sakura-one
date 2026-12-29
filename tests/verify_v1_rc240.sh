#!/usr/bin/env bash
# Run only against local static test fixtures and disposable PG17 databases.
set -euo pipefail
snapshot=$(realpath "${1:?provide the local beta240, beta241, beta242, beta248, beta249, beta260, beta261, beta265, beta268, beta269 or beta272/289/290/299/314 static snapshot}")
pgbin=$(realpath "${2:?provide PostgreSQL 17 bin directory}")
cd "$(dirname "$0")/.."
export PATH="$pgbin:$PATH" PYTHONDONTWRITEBYTECODE=1
export SAKURA_TEST_CHROMIUM="${SAKURA_TEST_CHROMIUM:-/usr/bin/chromium}"
export SAKURA_TEST_ENGINE=chromium
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export SAKURA_BETA_DIST="$work/beta240"
if [[ $# == 3 && ( $3 == --beta241 || $3 == --beta242 || $3 == --beta248 || $3 == --beta249 || $3 == --beta260 || $3 == --beta261 || $3 == --beta265 || $3 == --beta268 || $3 == --beta269 || $3 == --beta272 || $3 == --beta289 || $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ) ]]; then
  export SAKURA_BETA_DIST="$work/${3#--}"
  python3 scripts/stage_v1_rc240.py "$snapshot" "$SAKURA_BETA_DIST" "$3"
  memo_tests=(tests/coach_lesson_browser_beta253.py)
  if [[ $3 == --beta272 || $3 == --beta289 || $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ]]; then
    memo_tests=(tests/coach_memo_browser_beta270.py tests/beta271_custom_joint_calendar_browser.py tests/beta272_diary_sharing_compact_browser.py)
    if [[ $3 == --beta289 || $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ]]; then
      memo_tests+=(tests/joint_scope_289_browser.py tests/beta{278,281,286,287,289}*browser.py)
      if [[ $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ]]; then memo_tests+=(tests/beta290_diary_comment_compact_browser.py); fi
      if [[ $3 == --beta299 || $3 == --beta314 ]]; then memo_tests+=(tests/beta{291,293,294,295,296,297,298,299}*browser.py); fi
      if [[ $3 == --beta314 ]]; then memo_tests+=(tests/beta30*browser.py tests/beta31[0-4]*browser.py); fi
      bash tests/run_joint_269.sh
    fi
    node --test tests/beta268_fee_display_only.test.mjs
    python3 tests/v1_memo_pg_browser.py "$SAKURA_BETA_DIST"
  fi
  if [[ $3 == --beta265 || $3 == --beta268 || $3 == --beta269 || $3 == --beta272 || $3 == --beta289 || $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ]]; then node tests/v1_attendance_policy.cjs; fi
  if [[ $3 == --beta260 || $3 == --beta261 || $3 == --beta265 || $3 == --beta268 || $3 == --beta269 || $3 == --beta272 || $3 == --beta289 || $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ]]; then
    for engine in chromium webkit; do
      if [[ $3 == --beta261 || $3 == --beta265 || $3 == --beta268 || $3 == --beta269 || $3 == --beta272 || $3 == --beta289 || $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ]]; then
        SAKURA_TEST_ENGINE="$engine" python3 tests/beta261_week_draft_navigation_browser.py "$SAKURA_BETA_DIST"
      fi
      if [[ $3 == --beta265 || $3 == --beta268 || $3 == --beta269 || $3 == --beta272 || $3 == --beta289 || $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ]]; then
        if [[ $3 == --beta269 || $3 == --beta272 || $3 == --beta289 || $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ]]; then SAKURA_TEST_ENGINE="$engine" python3 tests/joint_family_269_browser.py "$SAKURA_BETA_DIST"; fi
        for test in tests/beta{262,263,264_coach,264_diary,265}*browser.py tests/v1_weekly_plan_browser.py tests/v1_schedule_targets_browser.py; do
          SAKURA_TEST_ENGINE="$engine" python3 "$test" "$SAKURA_BETA_DIST"
        done
      fi
      for test in tests/beta{254,256,257,259,260}*browser.py "${memo_tests[@]}"; do
        SAKURA_TEST_ENGINE="$engine" python3 "$test" "$SAKURA_BETA_DIST"
      done
    done
  fi
  if [[ $3 == --beta249 || $3 == --beta260 || $3 == --beta261 || $3 == --beta265 || $3 == --beta268 || $3 == --beta269 || $3 == --beta272 || $3 == --beta289 || $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ]]; then
    # beta249 explicitly removed the seasonal events asserted by beta245/248.
    node tests/beta249_holiday_source.test.cjs "$SAKURA_BETA_DIST"
    for test in tests/beta24{3,4,6,7,9}*browser.py; do
      python3 "$test" "$SAKURA_BETA_DIST"
    done
  elif [[ $3 == --beta248 ]]; then
    for test in tests/beta24{3,4,5,6,7,8}*browser.py; do
      python3 "$test" "$SAKURA_BETA_DIST"
    done
  fi
  if [[ $3 == --beta242 || $3 == --beta248 || $3 == --beta249 || $3 == --beta260 || $3 == --beta261 || $3 == --beta265 || $3 == --beta268 || $3 == --beta269 || $3 == --beta272 || $3 == --beta289 || $3 == --beta290 || $3 == --beta299 || $3 == --beta314 ]]; then
    python3 tests/v1_reflection_mobile.py "$SAKURA_BETA_DIST"
    for engine in chromium webkit; do
      SAKURA_TEST_ENGINE="$engine" python3 tests/beta242_reflection_view_browser.py "$SAKURA_BETA_DIST"
    done
  fi
  for engine in chromium webkit; do
    for test in tests/beta241_parent_reflection_paging_browser.py tests/parent_reflections_beta91_browser.py tests/reflection_history_beta98_browser.py; do
      SAKURA_TEST_ENGINE="$engine" python3 "$test" "$SAKURA_BETA_DIST" --app-only
    done
  done
else
  [[ $# == 2 ]] || exit 2
  python3 scripts/stage_v1_rc240.py "$snapshot" "$SAKURA_BETA_DIST"
fi
python3 scripts/check_beta_auth_release_v1.py "$SAKURA_BETA_DIST" --chromium "$SAKURA_TEST_CHROMIUM"
node --test tests/beta225_missing_fee.test.mjs
python3 tests/v1_candidate_rehearsal.py "$pgbin"
python3 tests/v1_revocation_native.py
node tests/reflection-052/chat-push-sender-edge.mjs
node tests/reflection-052/push-worker-db.mjs
history=(tests/beta145*browser.py)
if [[ ${3:-} == --beta289 || ${3:-} == --beta290 || ${3:-} == --beta299 || ${3:-} == --beta314 ]]; then history=(tests/beta285_competition_history_compact_browser.py); fi
for test in tests/beta207*browser.py tests/ranking_event_alias_192_browser.py \
  "${history[@]}" tests/beta{226,225,212,223,220,132,175,199,188,216,219,236,237,238,239,240}*browser.py \
  tests/{diary_delete_receipt,family_home_diary_partial,parent_home_holiday_partial}_candidate_browser.py \
  tests/beta231_history_edit_receipt_browser.py tests/v1_invite_readback_browser.py; do
  echo "=== $test ==="
  python3 "$test" "$SAKURA_BETA_DIST"
done

export SAKURA_TEST_ENGINE=webkit
for test in tests/v1_invite_readback_browser.py tests/beta{225,212,223,236,237,238,239,240}*browser.py; do
  echo "=== WebKit $test ==="
  python3 "$test" "$SAKURA_BETA_DIST"
done
