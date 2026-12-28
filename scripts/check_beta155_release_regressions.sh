#!/usr/bin/env bash
# Exact released beta155 files only; all authenticated traffic is synthetic.
# Dependencies: Python Playwright, Node, npm ci --prefix tests/reflection-052;
# SAKURA_TEST_CHROMIUM must point to a local Chromium executable.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$(realpath "${1:?Provide beta155 static dist directory}")"
: "${SAKURA_TEST_CHROMIUM:?Set an executable Chromium path}"
[[ -x "$SAKURA_TEST_CHROMIUM" ]]
export SAKURA_TEST_CHROMIUM
export REFLECTION_BROWSER=Android
printf '%s  %s\n' f0d275a08abb0f95fa3f74f57268f86f64623790d550df352e1bc3606dc49e9d "$root/index.html" \
  47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579 "$root/sw.js" | sha256sum -c -
log="$(mktemp -d)"
failed=0
run() { local name="$1"; shift; if timeout 180 "$@" >"$log/$name.log" 2>&1; then echo "PASS $name"; else echo "FAIL $name: $log/$name.log"; failed=1; fi; }
for t in beta155_invite_browser beta127_home_actions_browser beta129_parent_family_fees_browser beta135_attendance_makeup_browser beta134_diary_sheet_browser beta132_coach_diary_review_browser ranking_share_cutover_browser beta139_historical_live_browser beta141_former_read_live_browser beta142_reviewed_exit_browser beta155_roster_locations_browser chat_push_beta125_browser beta_fee_integration_browser beta145_competition_filters_browser beta146_goal_readability_browser beta147_meet_summary_browser annual_schedule_browser coach_planner_today_browser beta136_coach_dashboard_browser beta149_injury_cards_browser beta150_reflection_status_browser beta151_planner_filters_browser beta152_planner_copy_scope_browser beta154_roster_link_browser beta131_common_ui_browser; do
 run "$t" python "tests/$t.py" "$root"
done
run scoped-chat-beta123 env SAKURA_SCOPED_CHAT_LIVE_CANDIDATE="$root" node tests/reflection-052/scoped-chat-beta123.mjs
run beta138-push-worker node tests/reflection-052/beta138-push-worker.mjs "$root/"
# Use the 15-image fixture, not the legacy three-image server.
node tests/reflection-052/note-image-loopback-15-server.mjs >"$log/note-server.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for _ in $(seq 1 50); do
 if grep -q ready "$log/note-server.log" && kill -0 "$pid" 2>/dev/null; then break; fi
 sleep .2
done
if grep -q ready "$log/note-server.log" && kill -0 "$pid" 2>/dev/null; then
 run beta153_note_gallery_browser python tests/beta153_note_gallery_browser.py "$root"
else
 echo "FAIL note fixture setup: $log/note-server.log"; failed=1
fi
echo "Logs: $log"
exit "$failed"
