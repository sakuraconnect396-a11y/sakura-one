"""Run through real isolated Auth and diary REST from the browser.

Non-diary reads use empty fixture responses. External network is blocked.
"""
import json
import os
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright
# Multi-request views use a loopback Docker bridge for each REST request.
expect.set_options(timeout=15000)
from training_planner_browser import ROOT, TEST_TIME

BRIDGE_CODE = """
import json, sys
from urllib.request import Request, ProxyHandler, build_opener
from urllib.error import HTTPError
spec = json.load(sys.stdin)
request = Request(spec['url'], headers=spec['headers'], method=spec['method'],
                  data=None if spec['body'] is None else spec['body'].encode())
try:
    response = build_opener(ProxyHandler({})).open(request, timeout=5)
except HTTPError as error:
    response = error
with response:
    print(json.dumps([response.status, response.read().decode()]))
"""
REST_PATHS = {
    "team_members", "athletes", "training_logs", "training_metric_definitions",
    "rpc/former_athlete_archive_v1", "rpc/former_athlete_exit_preview_v1",
    "rpc/get_training_metric_totals", "rpc/get_training_metric_series",
    "rpc/create_training_diary_once_with_scores", "rpc/create_training_diary_with_venue",
    "rpc/edit_training_diary_with_venue", "rpc/create_training_diary_with_environment",
    "rpc/edit_training_diary_with_environment", "team_locations", "rpc/shared_distance_ranking",
    "training_ranking_preferences", "parent_links", "monthly_fees", "competition_records",
    "rpc/read_health_040", "rpc/can_write_injury_note_040", "health_access_history_040", "rpc/staff_workspace_040", "rpc/staff_dashboard_040", "rpc/staff_threads_040",
    "staff_permissions_040", "staff_training_groups_040", "staff_feedback_040", "feedback_receipts_040",
    "club_trial_links_042", "club_trial_applications_042", "rpc/set_club_trial_link_042", "rpc/submit_club_trial_042",
    "rpc/club_analytics_043",
    "club_inventory_044", "club_inventory_movements_044", "rpc/record_club_inventory_044",
    "staff_operations_045",
    "rpc/team_annual_report_046",
    "rpc/school_activity_report_047",
    "rpc/competitive_team_report_048",
    "trip_plans_049",
    "organization_modules_041", "club_cash_entries_041", "club_expense_rules_041",
    "rpc/club_finance_rows_041", "rpc/register_club_fixed_expenses_041",
    "training_team_settings", "wellness_entries", "wellness_age_settings", "wellness_preferences", "wellness_staff",
    "rpc/save_morning_check_039", "rpc/save_training_session_039", "rpc/my_wellness_assignments_039",
    "athlete_goals", "meet_standards", "standard_reviews", "development_milestones", "injury_entries", "saved_paces",
    "practice_week_090", "practice_absence_090", "event_attendance", "team_events", "rpc/read_attendance_history_v1", "athlete_locations",
    "rpc/coach_regular_practice_counts_v1",
    "rpc/register_event_athletes",
    "team_notes_052", "rpc/team_note_audience_ready_v1", "rpc/team_poll_list_052", "rpc/team_messages_list_052", "rpc/list_legacy_team_chat_v1",
    "rpc/list_chat_dispatch_v1", "rpc/get_chat_dispatch_receipt_v1", "rpc/preview_chat_dispatch_v1", "rpc/list_chat_targets_v1",
    "rpc/preview_chat_group_v1", "rpc/reply_chat_group_v1", "rpc/withdraw_chat_group_reply_v1",
    "rpc/send_chat_dispatch_v1", "rpc/reply_chat_dispatch_v1", "athlete_schedule_entries", "rpc/create_invite", "rpc/accept_invite",
}
EMPTY_READS = {
    "notifications", "training_menus", "training_targets", "training_categories",
    "athlete_locations",
}


EXIT_RPC = {
    "prepare": "rpc/fixture_prepare_exit_v1",
    "confirm": "rpc/fixture_confirm_exit_v1",
}
EXIT_TEAM = "00000000-0000-0000-0000-000000000098"


REGISTRATION_RPC = "/rest/v1/rpc/register_event_athletes"
REGISTRATION_TITLE = "隔離ブラウザーの参加対象登録"


def absence_fixture_dates(now=None):
    """Future Friday/Monday for the unmodified DB's real JST date policy.

    Other fixture dates intentionally remain frozen at TEST_TIME. Leave a
    seven-day margin over actual DB time and avoid the fixed holiday/event
    fixtures ending in early January; never weaken date authorization.
    """
    today = (now or datetime.now(timezone.utc)).astimezone(ZoneInfo("Asia/Tokyo")).date()
    earliest = max(today + timedelta(days=7), date(2027, 1, 8))
    friday = earliest + timedelta(days=(4 - earliest.weekday()) % 7)
    return friday, friday + timedelta(days=3)


def move_fixture_calendar_today(page, calendar, day):
    page.clock.set_fixed_time(datetime.combine(day, TEST_TIME.time(), tzinfo=timezone.utc))
    calendar.locator("[data-today-schedule-jump-v1]").click()
    expect(calendar.locator(f'[data-log-date="{day.isoformat()}"]')).to_be_visible()


def run_browser(browser, base, *, exit_only=False, registration_only=False):
    absence_friday, absence_monday = absence_fixture_dates()
    page = browser.new_page(viewport={"width": 375, "height": 812}, has_touch=True, is_mobile=True, timezone_id="Asia/Tokyo", service_workers="block")
    if not exit_only:
        page.clock.set_fixed_time(TEST_TIME)
    page.on("pageerror", lambda error: print(error, flush=True))
    events = []
    failures = []
    membership_responses = []
    exit_attempts = []
    registration_attempts = []
    roster_attempts = []
    competition_attempts = []
    competition_checks = []

    def route_request(route):
        request = route.request
        url = urlsplit(request.url)
        if f"{url.scheme}://{url.netloc}" == base:
            if url.path in {"/", "/index.html"}:
                html = (ROOT / "index.html").read_text(encoding="utf-8")
                html, count = re.subn(r"(?m)^const base='[^']+';$",
                                      "const base='https://ffffffffffffffffffff.supabase.co';", html)
                assert count == 1
                # The loopback rehearsal guard requires the explicitly synthetic
                # key in addition to intercepted API origin. Never reuse the
                # regular deployment's publishable key in this fixture.
                html, count = re.subn(r"(?m)^const key='[^']+';$",
                                     "const key='local.diary.fixture';", html)
                assert count == 1
                route.fulfill(content_type="text/html; charset=utf-8", body=html)
            else:
                route.continue_()
            return
        if url.hostname != "ffffffffffffffffffff.supabase.co":
            route.abort()
            return
        path = url.path
        if path in {"/auth/v1/token", "/auth/v1/logout"}:
            uri = "http://127.0.0.1:9999/" + path.removeprefix("/auth/v1/")
        elif path.removeprefix("/rest/v1/") in REST_PATHS or (
            exit_only and request.method == "POST" and path.removeprefix("/rest/v1/") in EXIT_RPC.values()
        ):
            uri = "http://127.0.0.1:3000/" + path.removeprefix("/rest/v1/")
        elif path.removeprefix("/rest/v1/") in EMPTY_READS and request.method == "GET":
            route.fulfill(json=[])
            return
        else:
            failures.append(path)
            route.abort()
            return
        headers = {key: value for key, value in request.headers.items()
                   if key in ("authorization", "content-type", "prefer")}
        spec = {
            "url": uri + ("?" + url.query if url.query else ""),
            "headers": headers, "method": request.method, "body": request.post_data,
        }
        response = subprocess.run(
            ["docker", "exec", "-i", os.environ["SAKURA_AUTH_BRIDGE"], "python", "-c", BRIDGE_CODE],
            input=json.dumps(spec), text=True, capture_output=True, check=True, timeout=10,
        )
        status, body = json.loads(response.stdout)
        events.append((path, status))
        if path == "/rest/v1/team_members" and status == 200:
            membership_responses.append(json.loads(body))
        duplicate_fixture = (registration_only and path == "/rest/v1/competition_records"
                             and request.method == "POST" and status == 409
                             and json.loads(body).get("code") == "23505")
        if status >= 400 and not duplicate_fixture and not (path.endswith("/accept_invite") and status == 400):
            failure = json.loads(body) if body else {}
            failures.append((path, status, failure.get("code") or failure.get("error_code"), failure.get("message")))
            print(failures[-1], flush=True)
        if exit_only and path == "/rest/v1/" + EXIT_RPC["confirm"]:
            exit_attempts.append((request.post_data_json, status, json.loads(body)))
            if len(exit_attempts) == 1 and status == 200:
                # DB has committed; simulate losing the first response on the way back.
                route.abort()
                return
        if registration_only and path == "/rest/v1/athletes" and request.method == "POST":
            roster_attempts.append((request.post_data_json, status, json.loads(body)))
            if len(roster_attempts) == 1 and status == 201:
                route.abort()
                return
        if registration_only and path == "/rest/v1/competition_records":
            if request.method == "POST":
                competition_attempts.append((request.post_data_json, status, json.loads(body)))
                if status == 201:
                    # PostgREST has committed; drop only the acknowledgement.
                    route.abort()
                    return
            elif request.method == "GET":
                query = parse_qs(url.query)
                if "id" in query and query.get("select") == ["id"]:
                    competition_checks.append((query, status, json.loads(body)))
        if registration_only and path == REGISTRATION_RPC:
            registration_attempts.append((request.post_data_json, status, json.loads(body)))
            if len(registration_attempts) == 1 and status == 200:
                # The real isolated database committed before the response was lost.
                route.abort()
                return
        route.fulfill(status=status, body=body, content_type="application/json")

    page.route("**/*", route_request)
    page.goto(base + "/")
    page.set_default_timeout(9000)

    def login(role, tab="#homeTab45", *, target=page):
        target.locator("#email20").fill(f"diary-role-{role}@example.invalid")
        target.locator("#password20").fill("diary-fixture-password")
        target.locator("#login20 button[type=submit]").click()
        expect(target.locator(tab)).to_have_attribute("aria-pressed", "true", timeout=12000)

    def logout():
        page.locator("#logout20").click()
        expect(page.locator("#login20")).to_be_visible()
        expect(page.locator("#member22")).to_be_empty()

    def verify_attendance_race(parent_form):
        # Independent cookies/storage and a real athlete Auth session. The
        # parent form has a previously confirmed DB timestamp from this page.
        athlete_page = browser.new_page(
            viewport={"width": 375, "height": 812}, has_touch=True, is_mobile=True,
            timezone_id="Asia/Tokyo", service_workers="block",
        )
        try:
            athlete_page.clock.set_fixed_time(TEST_TIME)
            athlete_page.route("**/*", route_request)
            athlete_page.goto(base + "/")
            athlete_page.set_default_timeout(9000)
            login(2, target=athlete_page)
            athlete_page.locator("#scheduleTab49").click()
            section = athlete_page.locator("#member22 details").filter(
                has=athlete_page.get_by_text("Synthetic A：練習メニュー・出欠", exact=True))
            section.locator("summary").click()
            section.get_by_role("button",name="今後",exact=True).click()
            form = section.locator("form").filter(has_text="Fixture East")
            choice = form.get_by_label("出欠", exact=True)
            expect(choice).to_have_value("undecided")
            choice.select_option("absent")
            form.get_by_label("欠席理由", exact=True).select_option("学校行事")
            form.get_by_label("欠席理由の補足").fill("架空の選手本人の回答")
            form.get_by_role("button", name="出欠を保存").click()
            expect(form).to_contain_text("保存しました。")

            parent_choice = parent_form.get_by_label("出欠", exact=True)
            parent_choice.select_option("attending")
            parent_save = parent_form.get_by_role("button", name="出欠を保存")
            parent_save.click()
            expect(parent_form).to_contain_text("上書きせず、最新の回答を読み直してください。")
            expect(parent_choice).to_have_value("attending")
            expect(parent_save).to_be_disabled()
            parent_form.get_by_role("button", name="最新の回答を読み直す").click()
            expect(parent_choice).to_have_value("absent")
            expect(parent_form.get_by_label("欠席理由の補足")).to_have_value("架空の選手本人の回答")
            parent_form.get_by_role("button", name="送信前の入力に戻す").click()
            expect(parent_choice).to_have_value("attending")
            expect(parent_form).to_contain_text("まだ保存されていません")

            # After reviewing the fresh answer, the parent can intentionally
            # change it back. Preserve the existing fixture's total of five.
            parent_choice.select_option("undecided")
            parent_save.click()
            expect(parent_form).to_contain_text("保存しました。")
        finally:
            athlete_page.context.close()

    if registration_only:
        login(1)
        page.locator("#scheduleTab49").click()
        card = page.locator("#eventsList46 > div > details").filter(
            has=page.locator("summary").filter(has_text=REGISTRATION_TITLE))
        card.locator(":scope > summary").tap()
        original = "Synthetic A ／ 欠席 ／ 元の架空の欠席理由"
        expect(card.get_by_text(original, exact=True)).to_be_visible()
        expect(card.get_by_role("checkbox", name="Synthetic A", exact=True)).to_have_count(0)
        card.get_by_role("checkbox", name="Synthetic B", exact=True).check()
        submit = card.get_by_role("button", name="選択した選手を参加予定に追加")
        submit.tap()
        verify = card.get_by_role("button", name="登録状況を確認する")
        expect(verify).to_be_visible()
        expect(submit).to_be_disabled()
        expect(card.get_by_text("Synthetic B ／ 参加予定", exact=True)).to_have_count(0)
        verify.tap()
        expect(card.get_by_text("選択した 1名の登録を確認しました。", exact=True)).to_be_visible()
        expect(card.get_by_text("Synthetic B ／ 参加予定", exact=True)).to_be_visible()
        expect(card.get_by_text(original, exact=True)).to_be_visible()
        assert len(registration_attempts) == 1, registration_attempts
        payload, status, result = registration_attempts[0]
        assert payload["p_event_id"] == "70000000-0000-0000-0000-000000000074"
        assert len(payload["p_athlete_ids"]) == 1 and (status, result) == (200, 1)
        logout()
        login(1)
        page.locator("#scheduleTab49").click()
        card.locator(":scope > summary").tap()
        expect(card.get_by_text("Synthetic B ／ 参加予定", exact=True)).to_be_visible()
        expect(card.get_by_text(original, exact=True)).to_be_visible()
        expect(card.get_by_role("checkbox", name="Synthetic B", exact=True)).to_have_count(0)
        assert len(registration_attempts) == 1 and not failures, (registration_attempts, failures)
        print("Real Auth browser: lost attendance registration response, read-only confirmation, existing absence and relogin passed.")
        page.locator("#adminTab51").tap()
        form = page.locator("#form21")
        name = "隔離ブラウザーの架空新規選手"
        form.locator("#name21").fill(name)
        form.get_by_role("button", name="選手を登録").tap()
        verify_athlete = page.locator("#verifyAthlete21")
        expect(verify_athlete).to_be_visible()
        expect(form.locator("#name21")).to_be_disabled()
        verify_athlete.tap()
        expect(page.locator("#writeStatus21")).to_have_text("選手を登録しました。")
        expect(page.locator("#list21").get_by_text(name, exact=False)).to_have_count(1)
        assert len(roster_attempts) == 1 and not failures, (roster_attempts, failures)
        sent, status, rows = roster_attempts[0]
        assert status == 201 and rows == [{"id": sent["id"]}]
        print("Real Auth browser: coach created one athlete, lost acknowledgement, read the exact ID and did not resend.")
        def register_competition(section, title, save_label, approval_label, expected_value):
            form = section.locator("form").filter(has=page.get_by_role("heading", name=re.compile("競技記録を登録|自己ベストを入力")))
            form.get_by_label("大会名", exact=True).fill(title)
            form.get_by_label(re.compile(r"^種目")).fill("マラソン")
            form.get_by_label(re.compile("^記録$|^自己ベスト（記録）$")).fill(expected_value)
            before_posts = len(competition_attempts)
            before_checks = len(competition_checks)
            form.get_by_role("button", name=save_label, exact=True).click()
            check = form.get_by_role("button", name="登録状況を確認する", exact=True)
            expect(check).to_be_enabled()
            expect(form.get_by_label("大会名", exact=True)).to_be_disabled()
            check.click()
            expect(section.get_by_text(re.compile(title + r".*" + approval_label))).to_have_count(1)
            assert len(competition_attempts) == before_posts + 1, competition_attempts
            sent, code, result = competition_attempts[-1]
            assert code == 201 and result == [{"id": sent["id"]}], competition_attempts[-1]
            expected_query = {
                "id": ["eq." + sent["id"]], "team_id": ["eq." + sent["team_id"]],
                "athlete_id": ["eq." + sent["athlete_id"]], "select": ["id"],
            }
            assert competition_checks[before_checks:] == [
                (expected_query, 200, []), (expected_query, 200, result),
            ], competition_checks[before_checks:]
            assert not failures, failures

        page.locator("#recordsTab49").click()
        expect(page.locator("#recordsTab49")).to_have_attribute("aria-pressed", "true")
        coach_section = page.locator("#competition56")
        expect(coach_section).to_be_visible()
        if not coach_section.evaluate("el => el.open"):
            coach_section.locator(":scope > summary").click()
        expect(coach_section).to_have_attribute("open", "")
        # The wrapping label's accessible name can include the select's
        # options. Identify the specific control by its stable ID, then verify
        # the exact known synthetic athlete and visible label separately.
        expect(page.locator("#team21")).to_have_value("00000000-0000-0000-0000-000000000001")
        picker = coach_section.locator("#competitionAthlete56")
        athlete_id = "20000000-0000-0000-0000-000000000001"
        try:
            expect(picker.locator(f'option[value="{athlete_id}"]')).to_have_text("Synthetic A", timeout=20000)
            expect(picker).to_be_enabled()
        except AssertionError:
            # Fixtures only: preserve diagnostic state from the failed load.
            print("Competition picker synthetic diagnostics:", coach_section.inner_text(),
                  picker.locator("option").all_text_contents(), events[-30:], failures, flush=True)
            raise
        picker.select_option(athlete_id)
        expect(picker).to_have_value(athlete_id)
        expect(picker.locator("option:checked")).to_have_text("Synthetic A")
        register_competition(coach_section, "隔離コーチの架空マラソン", "登録して承認", "承認済", "2:35:08.125")
        logout()
        login(2)
        page.locator("#recordsTab49").click()
        own_section = page.locator("#member22 details").filter(
            has=page.get_by_text("Synthetic Aの競技記録", exact=True))
        own_section.locator("summary").click()
        page.locator("#development038 > summary").click()
        register_competition(page.locator("#development038 .pb92"), "隔離選手の架空マラソン", "自己ベストを申請", "承認待ち", "2:36:09.125")
        form = own_section.locator("form").filter(has=page.get_by_role("heading", name="競技記録を登録"))
        form.get_by_label("大会名", exact=True).fill("隔離選手の架空マラソン")
        form.get_by_label(re.compile(r"^種目")).fill("マラソン")
        form.get_by_label("記録", exact=True).fill("2:36:09.125")
        before_duplicate_checks = len(competition_checks)
        form.get_by_role("button", name="記録を登録", exact=True).click()
        expect(form.get_by_text(re.compile("重複の可能性があります"))).to_be_visible()
        form.get_by_role("button", name="登録状況を確認する", exact=True).click()
        expect(form.get_by_text(re.compile("重複防止のため新しく登録されませんでした"))).to_be_visible()
        expect(form.get_by_label("大会名", exact=True)).to_have_value("隔離選手の架空マラソン")
        expect(form.get_by_label("大会名", exact=True)).to_be_enabled()
        expect(form.get_by_role("button", name="同じ内容で登録する", exact=True)).to_have_count(0)
        sent, code, error = competition_attempts[-1]
        assert code == 409 and error["code"] == "23505" and "competition_unique_record" in error["message"], error
        original = competition_attempts[1][0]
        assert sent["id"] != original["id"] and {
            key: value for key, value in sent.items() if key != "id"
        } == {key: value for key, value in original.items() if key != "id"}
        duplicate_query = {"id": ["eq." + sent["id"]], "team_id": ["eq." + sent["team_id"]],
                           "athlete_id": ["eq." + sent["athlete_id"]], "select": ["id"]}
        assert competition_checks[before_duplicate_checks:] == [(duplicate_query, 200, [])] * 2
        print("Real Auth/PostgREST competition duplicate: database 23505 preserved existing row, unlocked draft and sent one POST.")

        logout()
        login(3)
        page.locator("#recordsTab49").click()
        parent_section = page.locator("#member22 details").filter(
            has=page.get_by_text("Synthetic Aの競技記録", exact=True))
        parent_section.locator("summary").click()
        expect(parent_section.get_by_text(re.compile("隔離選手の架空マラソン.*承認待ち"))).to_have_count(1)
        expect(parent_section.locator("form")).to_have_count(0)
        assert len(competition_attempts) == 3 and not failures, (competition_attempts, failures)
        print("Real Auth/PostgREST competition browser: coach and athlete lost committed responses, recovered exact IDs without duplicate posts, parent stayed read-only.")
        return

    page.evaluate("document.documentElement.dataset.exitImpactRehearsal='enabled'")
    if exit_only:
        page.evaluate("""(routes) => {
            document.documentElement.dataset.exitWriteRehearsal = 'enabled';
            window.sakuraExitWriteFixtureV1 = Object.freeze({
                call(action, data, request) {
                    if (!Object.hasOwn(routes, action)) throw Error('Unknown fixture operation');
                    return request('/rest/v1/' + routes[action], {method: 'POST', body: JSON.stringify(data)});
                }
            });
        }""", EXIT_RPC)
        login(1)
        page.locator("#adminTab51").tap()
        page.locator("#team21").select_option(EXIT_TEAM)
        card = page.locator("#list21 .item").filter(has=page.get_by_text(re.compile(r"^Synthetic Exit Athlete ／")))
        impact = card.locator("[data-exit-impact]")
        impact.locator("summary").tap()
        impact.get_by_role("button", name="卒業の場合を確認").tap()
        expect(impact.get_by_role("status")).to_contain_text("卒業の場合の事前確認です")
        expect(impact.get_by_text("解除対象の保護者リンク：1件")).to_be_visible()
        expect(impact.get_by_text("別の在籍・休会中の選手とのリンクを残す保護者：1件")).to_be_visible()
        expect(impact.get_by_text("無効化対象の未使用招待：1件")).to_be_visible()
        expect(impact.locator("li")).to_have_count(4)
        expect(card.get_by_text(re.compile(r"^Synthetic Exit Athlete ／.+ ／ 在籍$"))).to_be_visible()
        impact.get_by_role("button", name="卒業を確定（架空データ）").tap()
        expect(impact.get_by_role("status")).to_contain_text("同じ確認で再試行できます")
        impact.get_by_role("button", name="同じ確認で再試行（架空データ）").tap()
        expect(page.locator("#message21")).to_have_text("卒業を確定しました（架空データ）。")
        expect(card.get_by_text(re.compile(r"^Synthetic Exit Athlete ／.+ ／ 卒業$"))).to_be_visible()
        expect(card.locator("[data-exit-impact]")).to_have_count(0)
        expect(page.locator("#list21").get_by_text(re.compile(r"^Synthetic Exit Sibling ／.+ ／ 休会"))).to_be_visible()
        assert events.count(("/rest/v1/" + EXIT_RPC["prepare"], 200)) == 1
        assert len(exit_attempts) == 2
        first, retry = exit_attempts
        assert first[0] == retry[0] and set(first[0]) == {"p_ticket"}
        assert first[1:] == (200, {
            "status": "graduated", "already_applied": False,
            "guardian_links_removed": 1, "pending_invites_revoked": 1,
        })
        assert retry[1:] == (200, {"status": "graduated", "already_applied": True})
        logout()
        assert not failures, failures
        print("Real Auth/REST exit browser: impact, dropped committed response, exact retry and roster reload passed.")
        return
    login(1)
    expect(page.locator("#adminTab51")).to_be_visible()
    page.clock.set_fixed_time(TEST_TIME.replace(day=13))
    page.locator("#homeTab45").click()
    home = page.locator("#homeMenus45")
    expect(home.get_by_role("heading", name=re.compile(r"Additional practice ／ Fixture Central"))).to_contain_text(
        "2026-12-12〜2026-12-13")
    expect(home.get_by_role("heading", name=re.compile(r"Additional practice ／ Fixture West"))).to_have_count(0)
    page.clock.set_fixed_time(TEST_TIME)
    page.locator("#adminTab51").click()
    east=page.locator("#locationRows58 .item").filter(has_text="Fixture East")
    east.get_by_label("火曜").check()
    east.get_by_label("金曜").check()
    east.get_by_role("button",name="練習曜日を保存").click()
    expect(east).to_contain_text("保存しました。Fixture East ／ 火曜・金曜")
    expect(page.locator("#list21")).to_contain_text("Synthetic A")
    roster = page.locator("#list21")
    impact = roster.locator(".item").filter(has=page.get_by_text(re.compile(r"^Synthetic A ／"))).locator("[data-exit-impact]")
    impact.locator("summary").tap()
    for exit_kind in ("卒業", "退会"):
        impact.get_by_role("button", name=f"{exit_kind}の場合を確認").tap()
        expect(impact.get_by_role("status")).to_contain_text(f"{exit_kind}の場合の事前確認です")
        expect(impact.get_by_text(re.compile(r"^解除対象の保護者リンク：\d+件$"))).to_be_visible()
        expect(impact.locator("li")).to_have_count(4)
    page.locator("#homeTab45").click()
    expect(impact.locator("li")).to_have_count(0)
    page.locator("#adminTab51").click()
    expect(impact).not_to_have_attribute("open", "")
    assert events.count(("/rest/v1/rpc/former_athlete_exit_preview_v1", 200)) == 2
    finance = page.locator("#clubFinance041")
    finance.locator("summary").tap()
    finance.get_by_role("button", name="経営・収支管理をオン").tap()
    expect(finance.get_by_role("button", name="年間CSVを出力")).to_be_enabled()
    finance.get_by_text("入出金の登録・取消", exact=True).tap()
    cash = finance.locator("details").filter(has=page.get_by_text("入出金の登録・取消", exact=True))
    cash.get_by_label("名目").fill("架空の入金")
    cash.get_by_label("金額（円）").fill("2000")
    cash.get_by_role("button", name="入出金を保存").tap()
    expect(finance.get_by_text("その他の入金：￥2,000", exact=True)).to_be_visible()
    for width in (375, 412, 1280):
        page.set_viewport_size({"width": width, "height": 812})
        assert finance.evaluate("(el) => el.scrollWidth <= el.clientWidth")
    page.set_viewport_size({"width": 375, "height": 812})

    trial = page.locator("#clubTrial042")
    trial.locator(":scope > summary").tap()
    trial.get_by_role("button", name="体験申込URLを発行・更新").tap()
    expect(trial.get_by_label("共有する体験申込URL")).to_have_value(re.compile(r"#trial=[0-9a-f-]{36}$"))
    applicant = browser.new_page(viewport={"width": 412, "height": 850}, has_touch=True, is_mobile=True)
    applicant.route("**/*", route_request)
    applicant.goto(trial.get_by_label("共有する体験申込URL").input_value())
    applicant.get_by_label("連絡担当者のお名前").fill("架空の申込者")
    applicant.get_by_label("連絡先メール").fill("trial@example.invalid")
    applicant.locator("#trialForm042").get_by_role("checkbox").check()
    applicant.get_by_role("button", name="申し込む", exact=True).tap()
    expect(applicant.get_by_text("体験申込を受け付けました。")).to_be_visible()
    applicant.close()
    trial.locator(":scope > summary").tap()
    trial.locator(":scope > summary").tap()
    expect(trial.get_by_text("架空の申込者", exact=True)).to_be_visible()
    expect(trial.get_by_text("未回答：申込 1件、入会 0件（0%）", exact=True)).to_be_visible()
    trial.get_by_role("button", name="受付を停止").tap()
    expect(trial.get_by_label("共有する体験申込URL")).to_have_count(0)
    trial.get_by_text("ウェア・物販・備品の在庫", exact=True).tap()
    trial.get_by_label("品目名").fill("架空のウェア")
    trial.get_by_label("サイズ・仕様（任意）").fill("M")
    trial.get_by_role("button", name="品目を登録").tap()
    card = trial.locator("article").filter(has_text="架空のウェア")
    card.get_by_label("増減数（減らす場合はマイナス）").fill("5")
    card.get_by_role("button", name="在庫を更新").tap()
    expect(card.get_by_text("ウェア・在庫 5点")).to_be_visible()
    card.get_by_text("入出庫履歴", exact=True).tap()
    expect(card.get_by_role("listitem")).to_contain_text("入荷 5")


    staff_ops = page.locator("#staffOperations045")
    staff_ops.locator(":scope > summary").tap()
    staff_ops.get_by_label("スタッフ名").fill("架空スタッフ")
    staff_ops.get_by_label("勤務時間（分）").fill("90")
    staff_ops.get_by_label("報酬（円、任意）").fill("2000")
    staff_ops.get_by_role("button", name="スタッフ運営記録を保存").tap()
    expect(staff_ops.get_by_text("勤務 90分 ／ 報酬 2,000円", exact=True)).to_be_visible()
    staff_ops.get_by_role("button", name="運営記録を取消").tap()
    expect(staff_ops.get_by_text("スタッフ勤務（取消済み）", exact=False)).to_be_visible()

    reports = page.locator("#teamReports046")
    reports.locator(":scope > summary").tap()
    reports.get_by_role("button", name="年度報告書を集計").tap()
    reports.get_by_role("button", name="報告書を印刷・PDF保存").tap()
    printable = page.get_by_role("dialog", name="印刷用の年度報告書")
    expect(printable.get_by_role("heading", name="年間収支")).to_be_visible()
    expect(printable.get_by_text("￥2,000", exact=True).first).to_be_visible()
    printable.get_by_role("button", name="閉じる").tap()

    codes = []
    for name in ("Synthetic A", "Synthetic B", "Synthetic C"):
        card = page.locator("#list21 > section > div > .item").filter(has_text=name)
        card.get_by_role("button", name="保護者用招待コード").click()
        code = card.get_by_label("保護者用招待コード（7日間・1回限り）")
        expect(code).to_be_visible()
        codes.append(code.input_value())
    assert len(set(codes)) == 3
    page.locator("#scheduleTab49").click()
    calendar = page.locator("#seasonSchedule037")
    expect(calendar).to_have_attribute("open","")
    expect(calendar.get_by_role("button", name="年間スケジュール")).to_be_visible()
    calendar.get_by_role("button", name="練習なしを一括登録").tap()
    holiday=calendar.locator(".schedule-editor037")
    holiday.get_by_label("休みの名称").select_option("年末年始休み")
    holiday.locator('[name=start]').fill("2026-12-29")
    holiday.locator('[name=end]').fill("2027-01-03")
    holiday.get_by_role("button",name="休みをカレンダーに掲載").tap()
    expect(calendar.locator(".break100")).to_contain_text("年末年始休み")
    expect(calendar.locator("[data-break]")).to_have_count(3)
    calendar.get_by_role("button",name="翌月",exact=True).tap()
    expect(calendar.locator('[data-log-date="2027-01-03"]')).to_contain_text("休み")
    expect(calendar.locator("[data-break]")).to_have_count(3)
    calendar.get_by_role("button",name="前月",exact=True).tap()
    calendar.get_by_role("button", name="年間スケジュール").tap()
    expect(calendar.get_by_role("button", name="4月", exact=True)).to_be_visible()
    calendar.get_by_role("button", name="12月", exact=True).tap()
    calendar.get_by_role("button", name="予定を追加").tap()
    form = calendar.locator("form")
    form.get_by_label("予定名").fill("3拠点のチーム大会")
    form.get_by_label("予定の種類").select_option("competition")
    form.get_by_label("開始日", exact=True).fill("2026-12-13")
    form.get_by_label("終了日（任意）").fill("2026-12-15")
    form.get_by_label("登録済み拠点").select_option(label="Fixture Central")
    form.get_by_label("800m", exact=True).check()
    form.get_by_label("1500m", exact=True).check()
    form.get_by_label("目標記録").fill("4:30")
    form.get_by_role("button", name="予定を保存").tap()
    # Competition is deliberately separate from the daily diary calendar.
    meet = calendar.locator("details[data-meet-event]").filter(has_text="3拠点のチーム大会")
    expect(meet).to_have_count(1)
    if not meet.evaluate("el=>el.open"):
        meet.locator(":scope > summary").tap()
    expect(meet.get_by_text("目標記録：4:30")).to_be_visible()
    expect(meet.get_by_text("出場種目：800m、1500m")).to_be_visible()
    expect(meet.get_by_text("3拠点のチーム大会", exact=True)).to_be_visible()
    calendar.get_by_text("遠征・合宿の案内", exact=True).tap()
    calendar.get_by_label("集合場所").fill("架空の集合場所")
    calendar.get_by_role("button", name="遠征・合宿の案内を保存").tap()
    expect(calendar.get_by_text("案内を下書き保存しました。")).to_be_visible()
    calendar.get_by_label("出欠登録済みの選手・保護者に公開").check()
    calendar.get_by_role("button", name="遠征・合宿の案内を保存").tap()
    expect(calendar.get_by_text("案内を公開しました。")).to_be_visible()

    development = page.locator("#development038")
    page.locator("#homeTab45").click()
    page.locator("#familyQuickV1").get_by_role("button",name="自己ベストを入力",exact=True).tap()
    expect(development).to_have_attribute("open","")
    expect(development.locator(".pb92").get_by_role("button",name="自己ベストを登録して承認")).to_be_visible()
    development.get_by_role("button",name="育成・大会",exact=True).tap()
    standards_form = development.locator("form").filter(has=page.get_by_role("button", name="標準記録を登録"))
    try:
        standards_form.get_by_label("年度", exact=True).fill("2026")
    except Exception:
        print(development.inner_text(), events[-20:], flush=True)
        raise
    standards_form.get_by_label("大会名", exact=True).fill("開発版大会")
    standards_form.get_by_label("種目（競技記録と同じ表記）").fill("100m")
    standards_form.get_by_label("目標・標準の数値").fill("16")
    standards_form.get_by_label("有効開始日").fill("2026-12-01")
    standards_form.get_by_label("有効終了日").fill("2026-12-31")
    standards_form.get_by_role("button", name="標準記録を登録").tap()
    expect(development.get_by_text("2026年度 開発版大会 ／ 100m")).to_be_visible()
    settings = development.locator("details").filter(has=page.get_by_text("チーム区分・機能設定", exact=True))
    settings.locator("summary").tap()
    settings.get_by_label("チーム区分").select_option("middle_school")
    settings.get_by_role("button", name="チーム設定を保存").tap()
    expect(settings.get_by_text("保存しました。設定は表示に反映されます。")).to_be_visible()
    page.locator("#adminTab51").tap()
    reports.locator(":scope > summary").tap()
    reports.get_by_role("button", name="年度報告書を集計").tap()
    expect(reports.get_by_role("heading", name="学校の予定活動時間・休養日")).to_be_visible()
    page.locator("#recordsTab49").tap()
    expect(settings.get_by_label("チーム区分")).to_be_visible()
    settings.get_by_label("チーム区分").select_option("company")
    settings.get_by_label("月謝の画面を表示").uncheck()
    settings.get_by_role("button", name="チーム設定を保存").tap()
    expect(settings.get_by_text("保存しました。設定は表示に反映されます。")).to_be_visible()
    page.locator("#adminTab51").tap()
    reports.locator(":scope > summary").tap()
    reports.get_by_role("button", name="年度報告書を集計").tap()
    expect(reports.get_by_role("heading", name="現役選手の歴代チーム最高記録（管理画面のみ）")).to_be_visible()
    reports.get_by_role("button", name="報告書を印刷・PDF保存").tap()
    expect(printable.get_by_role("heading", name="年度の競技実績")).to_be_visible()
    expect(printable.get_by_role("heading", name="現役選手の歴代チーム最高記録（管理画面のみ）")).to_have_count(0)
    expect(printable.get_by_role("heading", name="年間収支")).to_have_count(0)
    printable.get_by_role("button", name="閉じる").tap()
    page.locator("#recordsTab49").tap()
    development.get_by_role("button",name="怪我・体調",exact=True).tap()
    roster = development.locator("details").filter(has=page.get_by_text("健康データの担当者・年齢区分", exact=True))
    roster.locator("summary").tap()
    roster.get_by_label("確認済み年齢区分").select_option("minor")
    roster.get_by_role("button", name="年齢区分を保存").tap()
    expect(roster.get_by_text("保存しました。", exact=True)).to_be_visible()
    roster.get_by_label("担当者のアカウントID").fill("10000000-0000-0000-0000-000000000001")
    roster.get_by_role("button", name="担当者を登録").tap()
    expect(roster.get_by_text("担当者を登録しました。")).to_be_visible()
    page.locator("#adminTab51").click()
    dashboard = page.locator("#staffDashboard040")
    dashboard.locator(":scope > summary").tap()
    expect(dashboard.get_by_text("2026-12-13（あと2日）", exact=False)).to_be_visible()
    expect(dashboard.get_by_text("朝の入力：未共有・未入力").first).to_be_visible()
    settings_staff = dashboard.locator("details").filter(has=page.get_by_text("スタッフ権限設定", exact=True))
    settings_staff.locator("summary").tap()
    settings_staff.get_by_label("担当者のアカウントID").fill("10000000-0000-0000-0000-000000000006")
    settings_staff.get_by_label("スタッフ役職").select_option("trainer")
    settings_staff.get_by_label("ダッシュボードの閲覧").check()
    settings_staff.get_by_label("指導・相談の閲覧").check()
    settings_staff.get_by_role("button", name="スタッフ権限を保存").tap()
    expect(settings_staff.get_by_text("スタッフ権限を保存しました。")).to_be_visible()
    expect(dashboard.get_by_label("練習グループ", exact=True)).to_have_count(0)
    expect(dashboard.get_by_label("学年", exact=True)).to_have_count(0)
    dashboard.get_by_label("800m",exact=True).check()
    dashboard.get_by_label("1500m",exact=True).check()
    expect(dashboard.locator(".raceChoices040 :checked")).to_have_count(2)
    dashboard.get_by_role("button",name="種目をすべて解除").tap()
    for width in (375, 768, 1280):
        page.set_viewport_size({"width": width, "height": 812})
        assert dashboard.locator(".staff-cards040").evaluate("(el) => el.scrollWidth <= el.clientWidth")
    page.set_viewport_size({"width": 375, "height": 812})

    logout()

    login(2)
    assert any(row["teams"] is None for row in membership_responses[-1])
    expect(page.locator("#teams20 > p")).to_have_count(1)
    expect(page.locator("#teams20")).not_to_contain_text("チーム名取得不可")
    page.locator("#scheduleTab49").click()
    expect(calendar).to_have_attribute("open","")
    expect(calendar.locator(".break100")).to_contain_text("年末年始休み")
    expect(calendar.get_by_role("button",name="練習なしを一括登録")).to_have_count(0)
    calendar.locator(".week90 summary").click()
    calendar.get_by_label("通い方（必須）").select_option("weekly")
    calendar.get_by_role("button",name="曜日を保存").click()
    expect(calendar).to_contain_text("通う曜日を選択してください")
    calendar.get_by_label("金曜",exact=True).check()
    calendar.get_by_role("button",name="曜日を保存").click()
    expect(calendar).to_contain_text("曜日を保存しました")
    # Real DB RLS compares against the actual Japanese date, not Playwright's
    # fixed December 11 clock. Exercise the same real policy on a future date.
    move_fixture_calendar_today(page, calendar, absence_friday)
    calendar.locator(".upcoming97 summary").tap()
    calendar.locator(".upcoming97").get_by_role("button",name=absence_friday.strftime("%m/%d"),exact=False).first.tap()
    calendar.get_by_role("button",name="欠席を連絡する").click()
    expect(calendar).to_contain_text("欠席理由を入力してください")
    calendar.get_by_label("欠席理由（必須）").fill("架空の帰省")
    calendar.get_by_role("button",name="欠席を連絡する").click()
    expect(calendar).to_contain_text("欠席連絡済み：架空の帰省")
    move_fixture_calendar_today(page, calendar, TEST_TIME.date())
    calendar.get_by_role("button",name="2026-12-12 ").tap()
    if calendar.locator(".actions99").count():
        calendar.locator(".actions99").get_by_text("練習日誌を書く").tap()
    diary=calendar.locator("[data-entry]")
    expect(diary.get_by_label("練習日",exact=True)).to_have_value("2026-12-12")
    diary.get_by_label("練習内容").fill("ブラウザから保存した架空日誌")
    diary.get_by_label("実走距離（km）").fill("6.25")
    creator = diary.locator("form").filter(has=page.get_by_role("button", name="日誌を保存"))
    creator.get_by_label("練習日", exact=True).fill("2026-12-12")
    creator.get_by_label("練習の時間帯").select_option("early")
    creator.get_by_label("練習時間（分）").fill("30")
    creator.get_by_role("group", name="練習強度（任意）").get_by_role("button", name="5", exact=True).tap()
    creator.get_by_role("group", name="練習前疲労度（任意）").get_by_role("button", name="6", exact=True).tap()
    diary.get_by_label("実際の練習拠点").select_option(label="Fixture East")
    expect(diary.get_by_role("button",name="日誌を保存")).to_be_enabled()
    weather = diary.get_by_role("group", name="天気")
    assert weather.evaluate("(el) => el.scrollWidth <= el.clientWidth")
    diary.get_by_role("button", name="晴れ", exact=True).tap()
    advanced = creator.locator(".diary-environment-detail273")
    if advanced.count() and not advanced.evaluate("el => el.open"):
        advanced.locator("summary").click()
    diary.get_by_label("走路の種類").select_option("track")
    diary.get_by_label("気温（℃）").fill("-2.5")
    diary.get_by_label("湿度（％）").fill("0")
    diary.get_by_label("風速（m/s）").fill("3.2")
    diary.get_by_label("風向き").select_option("NW")
    diary.get_by_role("button", name="日誌を保存").click()
    expect(diary).to_contain_text("保存しました。",timeout=12000)
    log_cards=calendar.locator(".logs92 article")
    expect(log_cards.filter(has_text="ブラウザから保存した架空日誌")).to_be_visible()
    diary.get_by_label("練習の時間帯").select_option("evening")
    diary.get_by_label("練習内容").fill("誤入力の架空日誌")
    diary.get_by_role("button",name="日誌を保存").click()
    wrong=log_cards.filter(has_text="誤入力の架空日誌")
    expect(wrong).to_be_visible()
    page.once("dialog",lambda d:d.dismiss())
    wrong.get_by_role("button",name="日誌を削除").click()
    expect(wrong).to_be_visible()
    page.once("dialog",lambda d:d.accept())
    wrong.get_by_role("button",name="日誌を削除").click()
    expect(wrong).to_have_count(0)
    expect(log_cards.filter(has_text="ブラウザから保存した架空日誌")).to_be_visible()
    page.locator("#recordsTab49").click()
    diary=page.locator("#member22 details").filter(has_text="Synthetic Aの練習日誌")
    creator=diary.locator("form").filter(has=page.get_by_role("button",name="日誌を保存"))
    expect(diary).to_contain_text("ブラウザから保存した架空日誌", timeout=12000)
    assert ("/rest/v1/rpc/save_training_session_039", 200) in events
    expect(diary).to_contain_text("実走距離 6.25 km")
    expect(diary).to_contain_text("練習前疲労度：6/10")
    expect(diary.locator(".family-diary-stats-v1").get_by_text("Fixture East", exact=True).first).to_be_visible()
    expect(diary).to_contain_text("晴れ ／ トラック ／ 気温 -2.5 ℃ ／ 湿度 0 ％ ／ 風速 3.2 m/s ／ 北西")
    saved_entry = diary.get_by_text("ブラウザから保存した架空日誌", exact=True).locator("..")
    saved_entry.get_by_role("button", name="編集", exact=True).click()
    editor = diary.locator("form").filter(has=page.get_by_role("button", name="変更を保存"))
    expect(editor.get_by_role("button",name="日誌を削除")).to_be_visible()
    expect(editor.get_by_role("button", name="晴れ", exact=True)).to_have_attribute("aria-pressed", "true")
    fatigue = editor.get_by_role("group", name="練習前疲労度（任意）")
    expect(fatigue.get_by_role("button", name="6", exact=True)).to_have_attribute("aria-pressed", "true")
    fatigue.get_by_role("button", name="8", exact=True).tap()
    editor.get_by_role("button", name="雨", exact=True).tap()
    editor.get_by_label("風速（m/s）").fill("")
    editor.get_by_role("button", name="変更を保存").click()
    expect(diary).to_contain_text("練習前疲労度：8/10")
    expect(diary).to_contain_text("雨 ／ トラック ／ 気温 -2.5 ℃ ／ 湿度 0 ％ ／ 北西")
    assert ("/rest/v1/rpc/save_training_session_039", 200) in events
    for location, distance in (("Fixture West", "4.75"), ("Fixture Central", "3.50")):
        creator.get_by_label("練習日", exact=True).fill("2026-12-12")
        creator.get_by_label("練習の時間帯").select_option("afternoon" if location.endswith("West") else "evening")
        creator.get_by_label("練習時間（分）").fill("20")
        creator.get_by_role("group", name="練習強度（任意）").get_by_role("button", name="5", exact=True).tap()
        creator.get_by_label("練習種別（任意）").select_option("ジョグ" if location.endswith("West") else "合宿")
        diary.get_by_label("練習内容").fill(location + " diary")
        diary.get_by_label("実走距離（km）").fill(distance)
        diary.get_by_label("実際の練習拠点").select_option(label=location)
        diary.get_by_role("button", name="日誌を保存").click()
        expect(diary).to_contain_text(location + " diary")
        expect(diary.locator(".family-diary-stats-v1").get_by_text(location, exact=True).first).to_be_visible()
    page.locator("#scheduleTab49").click()
    expect(calendar).to_have_attribute("open","")
    expect(calendar.locator(".logs92 article")).to_have_count(3)
    expect(calendar.get_by_label("選手の表示")).to_have_count(0)
    calendar.get_by_label("予定の絞り込み").select_option("affiliation")
    meet = calendar.locator("details[data-meet-event]").filter(has_text="3拠点のチーム大会")
    expect(meet).to_have_count(1)
    if not meet.evaluate("el=>el.open"):
        meet.locator(":scope > summary").tap()
    expect(meet.get_by_text("3拠点のチーム大会", exact=True)).to_be_visible()
    expect(meet.get_by_text("目標記録：4:30")).to_be_visible()
    calendar.get_by_label("予定の絞り込み").select_option("all")
    calendar.get_by_role("button", name="予定を追加").tap()
    form.get_by_label("予定名").fill("本人だけの学校行事")
    form.get_by_label("予定の種類").select_option("school")
    form.get_by_label("開始日", exact=True).fill("2026-12-14")
    form.get_by_role("button", name="予定を保存").tap()
    card = calendar.locator("article").filter(has_text="本人だけの学校行事")
    expect(card).to_be_visible(timeout=15000)
    card.get_by_role("button", name="編集").tap()
    form.get_by_label("備考").fill("更新した備考")
    form.get_by_role("button", name="予定を保存").tap()
    expect(card).to_contain_text("更新した備考", timeout=15000)
    page.locator("#homeTab45").click()
    page.locator("#familyQuickV1").get_by_role("button",name="自己ベストを入力",exact=True).tap()
    expect(development).to_have_attribute("open","")
    pb=development.locator("#developmentBody038 > div > section:first-child")
    expect(pb.get_by_role("button",name="自己ベストを申請")).to_be_visible()
    expect(pb.get_by_label("自己ベスト（記録）")).to_be_in_viewport()
    pb.get_by_label("自己ベスト（記録）").fill("4:10.95")
    expect(pb.get_by_label("自己ベスト（記録）")).to_have_value("4:10.95")
    development.get_by_role("button",name="育成・大会",exact=True).tap()
    pace = development.locator("form").filter(has=page.get_by_role("button", name="計算", exact=True))
    pace.get_by_label("種目・設定名").fill("練習ペース")
    pace.get_by_label("総距離（m）").fill("1500")
    pace.get_by_label("目標タイム（秒、または分:秒 / 時:分:秒）").fill("4:30")
    pace.get_by_role("button", name="計算", exact=True).tap()
    expect(development.get_by_role("row").last).to_contain_text("1,500m54.00秒4:30.00")
    expect(development.get_by_role("row").filter(has_text="400m").first).to_contain_text("1:12.00")
    pace.get_by_label("区間距離（m）").fill("1000")
    pace.get_by_role("button", name="計算", exact=True).tap()
    expect(development.get_by_role("row").filter(has_text="1,000m").first).to_contain_text("3:00.00")
    pace.get_by_label("区間距離（m）").fill("400")
    pace.get_by_role("button", name="計算", exact=True).tap()
    development.get_by_role("button", name="通過タイムを保存").tap()
    expect(development.get_by_role("button", name="練習ペース", exact=True)).to_be_visible()

    expect(development.get_by_text("怪我・故障の記録",exact=True)).to_be_hidden()
    goal = development.locator("form").filter(has=page.get_by_role("button", name="目標を登録"))
    goal.get_by_label("種目（競技記録と同じ表記）").fill("100m")
    goal.get_by_label("目標・標準の数値").fill("16")
    goal.get_by_label("達成期限").fill("2026-12-31")
    goal.get_by_role("button", name="目標を登録").tap()
    expect(development.get_by_text("期限内達成", exact=False)).to_be_visible()
    expect(development.get_by_text("標準突破（出場資格は別途確認）", exact=False).first).to_be_visible()
    development.get_by_role("button",name="怪我・体調",exact=True).tap()
    expect(development.get_by_text("大会標準記録",exact=True)).to_be_hidden()
    injury = development.locator("form").filter(has=page.get_by_role("button", name="経過を記録"))
    injury.get_by_label("発生日").fill("2026-12-11")
    injury.get_by_label("部位").fill("ブラウザ検証の架空の部位")
    injury.get_by_label("痛み（1〜10）").fill("3")
    injury.get_by_label("回復状況").select_option("rehab")
    injury.get_by_role("button", name="経過を記録").tap()
    expect(development.get_by_text("ブラウザ検証の架空の部位", exact=False)).to_be_visible()
    privacy = development.locator("details").filter(has=page.get_by_text("過去の日誌・怪我の共有と閲覧履歴", exact=True))
    privacy.locator("summary").tap()
    privacy.get_by_label("怪我・練習制限", exact=True).select_option("guardian")
    page.once("dialog", lambda dialog: dialog.accept())
    privacy.get_by_role("button", name="共有範囲を保存").tap()
    expect(privacy.get_by_text("共有範囲を保存しました。")).to_be_visible()

    expect(development.get_by_text("走行距離（km）：14.5", exact=False)).to_have_count(1)
    morning = development.locator("details").filter(has=page.get_by_text("朝のコンディションチェック", exact=True))
    morning.locator("summary").tap()
    morning.get_by_role("button", name="体調 4/5").tap()
    morning.get_by_label("睡眠時間（時間）").fill("7.5")
    expect(morning.get_by_label("体重（kg）")).to_have_count(0)
    morning.get_by_text("項目ごとの共有範囲", exact=True).tap()
    morning.get_by_label("体調の共有範囲").select_option("guardian")
    morning.get_by_role("checkbox", name="入力した健康情報の保存と、選択した相手への共有に同意する").check()
    morning.get_by_role("button", name="朝のチェックを保存").tap()
    expect(morning.get_by_text("保存しました。", exact=True)).to_be_visible()
    development.get_by_role("button",name="育成・大会",exact=True).tap()
    analysis = development.locator("details").filter(has=page.get_by_text("練習負荷とコンディション分析", exact=True))
    analysis.locator("summary").tap()
    analysis.get_by_label("集計基準日").fill("2026-12-12")
    analysis.get_by_label("負荷の集計期間").select_option("day")
    expect(analysis.get_by_text("sRPE：350（1日）", exact=False)).to_be_visible()
    expect(analysis.get_by_text("28日分の確定記録が不足", exact=False)).to_be_visible()
    inquiry = development.locator("details").filter(has=page.get_by_text("相談・確認依頼", exact=True))
    inquiry.locator("summary").tap()
    inquiry.get_by_label("相談・確認内容").fill("架空の確認依頼")
    inquiry.get_by_role("button", name="相談・返信を送信").tap()
    expect(inquiry.get_by_text("架空の確認依頼", exact=True)).to_be_visible()

    logout()

    login(1)
    # Coaches have a single dashboard under 管理; delegated staff retain it under 記録.
    page.locator("#recordsTab49").click()
    expect(dashboard).to_be_hidden()
    page.locator("#adminTab51").click()
    dashboard.locator(":scope > summary").tap()
    threads = dashboard.locator("details").filter(has=page.get_by_text("担当選手の指導・相談", exact=True))
    threads.locator("summary").tap()
    consultation = threads.locator("details").filter(has=page.get_by_text("相談・確認依頼", exact=True))
    consultation.locator("summary").tap()
    expect(consultation.get_by_text("架空の確認依頼", exact=True)).to_be_visible()
    consultation.get_by_role("button", name="既読にする").tap()
    expect(consultation.get_by_text("既読 1件", exact=True)).to_be_visible()
    morning_diary_thread = threads.locator("article").filter(has_text="2026-12-12 朝練").locator("details")
    morning_diary_thread.locator("summary").tap()
    morning_diary_thread.get_by_label("コメント・返信", exact=True).fill("架空の日誌アドバイス")
    morning_diary_thread.get_by_role("button", name="コメントを送信").tap()
    expect(morning_diary_thread.get_by_text("架空の日誌アドバイス", exact=True)).to_be_visible()
    logout()

    login(3, "#manageTab45")
    page.locator("#manageTab45").click()
    for code in codes:
        page.locator("#code22").fill(code)
        page.locator("#join22 button").click()
        expect(page.locator("#join22 button")).to_be_enabled()
        expect(page.locator("#joinStatus22")).to_have_text("チームに参加しました。")
    page.locator("#code22").fill(codes[0])
    page.locator("#join22 button").click()
    expect(page.locator("#joinStatus22")).to_contain_text("参加を確認できませんでした")
    assert ("/rest/v1/rpc/accept_invite", 400) in events
    page.locator("#recordsTab49").click()
    diary.locator(":scope > summary").click()
    expect(diary).to_contain_text("ブラウザから保存した架空日誌")
    expect(diary).to_contain_text("実走距離 6.25 km")
    expect(diary.locator(".family-diary-stats-v1").get_by_text("Fixture East", exact=True).first).to_be_visible()
    expect(diary).to_contain_text("雨 ／ トラック ／ 気温 -2.5 ℃ ／ 湿度 0 ％ ／ 北西")
    expect(diary).to_contain_text("Fixture West diary")
    expect(diary).to_contain_text("Fixture Central diary")
    expect(diary.get_by_role("button", name="日誌を保存")).to_have_count(0)
    expect(diary.get_by_role("button", name="編集")).to_have_count(0)

    siblings = page.locator("#member22").get_by_label("表示するお子さん")
    expect(siblings.locator("option")).to_have_text(["Synthetic A", "Synthetic B", "Synthetic C"])
    for index, name in enumerate(("Synthetic A", "Synthetic B", "Synthetic C"), 1):
        siblings.select_option(label=name)
        fees = page.locator("#member22 details").filter(has=page.get_by_text(name + "の月謝", exact=True))
        expect(fees).to_be_hidden()
        for title, expected in (("競技記録", name + " meet"),):
            section = page.locator("#member22 details").filter(has=page.get_by_text(name + "の" + title, exact=True))
            section.locator("summary").first.click()
            expect(section).to_contain_text(expected)
            expect(section.locator("form")).to_have_count(0)
        if index > 1:
            sibling_diary = page.locator("#member22 details").filter(has=page.get_by_text(name + "の練習日誌", exact=True))
            sibling_diary.locator("summary").first.click()
            expect(sibling_diary).to_contain_text(name + " diary")
            if index == 2:
                expect(sibling_diary).to_contain_text("旧記録の天気：小雨")
        page.locator("#scheduleTab49").click()
        if index == 1:
            expect(calendar).to_have_attribute("open","")
            expect(calendar.locator(".break100")).to_contain_text("年末年始休み")
            calendar.get_by_role("button",name="2026-12-12 ").tap()
            # General-release/loopback calendar deliberately fails closed for a
            # parent until its deployment DB consent is verified; exact beta
            # consent and revocation are covered by diary_calendar_browser.py.
            expect(calendar.locator(".logs92 article")).to_have_count(0)
            expect(calendar.locator('[data-log-date="2026-12-12"] .bars98 i')).to_have_count(0)
            expect(calendar.locator(".diary-calendar-month-v1 [data-diary-calendar-entry]")).to_have_count(0)
            expect(calendar.get_by_role("button",name="日誌を削除")).to_have_count(0)
            expect(calendar.locator(".logs92")).not_to_contain_text("ブラウザから保存した架空日誌")
            move_fixture_calendar_today(page, calendar, absence_friday)
            calendar.locator(f'[data-log-date="{absence_friday.isoformat()}"]').tap()
            expect(calendar).to_contain_text("欠席連絡済み：架空の帰省")
            calendar.get_by_role("button",name="欠席を取り消す").click()
            expect(calendar).to_contain_text("欠席を取り消しました")
            calendar.locator(".week90 summary").click()
            calendar.get_by_label("通い方（必須）").select_option("free")
            calendar.get_by_label("金曜",exact=True).check()
            calendar.get_by_label("月曜",exact=True).check()
            calendar.get_by_role("button",name="曜日を保存").click()
            expect(calendar).to_contain_text("フリー・月・金")
            move_fixture_calendar_today(page, calendar, absence_monday)
            calendar.locator(f'[data-log-date="{absence_monday.isoformat()}"]').tap()
            calendar.get_by_label("欠席理由（必須）").fill("保護者の架空連絡")
            calendar.get_by_role("button",name="欠席を連絡する").click()
            expect(calendar).to_contain_text("欠席連絡済み：保護者の架空連絡")
            move_fixture_calendar_today(page, calendar, TEST_TIME.date())
        else:
            expect(calendar.locator(".week90 summary")).to_contain_text(name)
            move_fixture_calendar_today(page, calendar, absence_monday)
            expect(calendar).not_to_contain_text("保護者の架空連絡")
            move_fixture_calendar_today(page, calendar, TEST_TIME.date())
        attendance = page.locator("#member22 details").filter(has=page.get_by_text(name + "：練習メニュー・出欠", exact=True))
        attendance.locator("summary").click()
        attendance.get_by_role("button",name="今後",exact=True).click()
        expect(attendance).to_contain_text(name + " practice")
        places = ("Fixture East", "Fixture West", "Fixture Central") if index == 1 else ("Fixture East",)
        expect(attendance.locator("form")).to_have_count(len(places))
        for location in places:
            response = attendance.locator("form").filter(has_text=location)
            response.locator("select").first.select_option("undecided")
            response.get_by_role("button", name="出欠を保存").click()
            expect(response).to_contain_text("保存しました。")
            if index == 1 and location == "Fixture East":
                verify_attendance_race(response)
        if index == 1:
            # On the last day the multiday event remains visible; the two
            # single-day responses are no longer editable through this screen.
            attendance.locator("summary").click()
            page.clock.set_fixed_time(TEST_TIME.replace(day=13))
            attendance.locator("summary").click()
            expect(attendance.locator("form")).to_have_count(1)
            ongoing = attendance.locator("form").filter(has_text="Fixture Central")
            expect(ongoing).to_contain_text("2026-12-12〜2026-12-13")
            expect(ongoing.get_by_role("button", name="出欠を保存")).to_be_enabled()
            page.clock.set_fixed_time(TEST_TIME)
        page.locator("#recordsTab49").click()
    page.locator("#scheduleTab49").click()
    expect(calendar).to_have_attribute("open","")
    expect(calendar.get_by_label("選手の表示").locator("option:checked")).to_have_text("Synthetic C")
    calendar.get_by_label("選手の表示").select_option(label="Synthetic A")
    expect(siblings.locator("option:checked")).to_have_text("Synthetic A")
    calendar.get_by_label("予定の絞り込み").select_option("personal")
    calendar.get_by_role("button", name="2026-12-14 1件").tap()
    expect(card).to_contain_text("更新した備考")
    expect(card.get_by_role("button", name="編集")).to_have_count(0)
    calendar.get_by_label("選手の表示").select_option(label="Synthetic B")
    expect(card).to_have_count(0)
    calendar.get_by_label("選手の表示").select_option(label="全員")
    expect(card).to_be_visible()
    page.locator("#homeTab45").click()
    page.locator("#familyQuickV1").get_by_role("button",name="お子さんの自己ベストを確認",exact=True).tap()
    expect(development).to_have_attribute("open","")
    child = development.get_by_label("育成記録の選手")
    expect(child).to_be_visible()
    development.get_by_role("button",name="怪我・体調",exact=True).tap()
    expect(development.locator(".pb92 form")).to_have_count(0)
    expect(development.get_by_text("ブラウザ検証の架空の部位", exact=False)).to_be_visible()
    expect(development.get_by_role("button", name="経過を記録")).to_have_count(0)
    morning.locator("summary").tap()
    expect(morning.get_by_text("体調：4", exact=False)).to_be_visible()
    expect(morning.get_by_text("睡眠時間：7.5", exact=False)).to_have_count(0)
    child.select_option(label="Synthetic B")
    expect(development.get_by_text("ブラウザ検証の架空の部位", exact=False)).to_have_count(0)
    expect(development.get_by_role("button", name="練習ペース", exact=True)).to_have_count(0)
    logout()

    login(1)
    page.locator("#scheduleTab49").click()
    page.clock.set_fixed_time(TEST_TIME.replace(day=15))
    page.locator("#eventsRefresh46").click()
    history_month = page.get_by_label("出欠管理の対象月")
    history_month.fill("2026-12")
    practice = page.locator("#eventsList46 > div > details").filter(
        has=page.locator("summary").filter(has_text="Synthetic A practice"))
    practice.locator(":scope > summary").click()
    expect(practice).to_contain_text("終了済み：出欠履歴のみ表示")
    practice.get_by_text("変更履歴", exact=True).click()
    expect(practice).to_contain_text("保護者（ID ")
    expect(practice.locator("ol li")).to_have_count(3)
    expect(practice.locator("ol li").nth(0)).to_contain_text("欠席 → 未定")
    expect(practice.locator("ol li").nth(1)).to_contain_text("選手本人 ／ 未定 → 欠席 ／ 学校行事：架空の選手本人の回答")
    expect(practice.locator("ol li").nth(2)).to_contain_text("参加予定 → 未定")
    expect(practice).not_to_contain_text("未定 → 参加予定")
    expect(practice.get_by_role("button", name="予定を中止")).to_have_count(0)
    logout()
    if not exit_only:
        page.clock.set_fixed_time(TEST_TIME)

    login(2)
    page.locator("#scheduleTab49").click()
    expect(calendar).to_have_attribute("open","")
    calendar.get_by_label("予定の絞り込み").select_option("personal")
    calendar.get_by_role("button", name="2026-12-14 1件").tap()
    page.once("dialog", lambda dialog: dialog.accept())
    card.get_by_role("button", name="削除").tap()
    expect(calendar.get_by_role("button", name="2026-12-14 0件")).to_be_visible()
    expect(card).to_have_count(0)
    logout()

    login(5)
    page.locator("#recordsTab49").click()
    expect(diary).to_have_count(0)
    logout()
    login(6, "#manageTab45")
    expect(page.locator("#teams20")).to_have_text("所属チームがありません。")
    expect(diary).to_have_count(0)
    page.locator("#recordsTab49").click()
    dashboard.locator(":scope > summary").tap()
    expect(dashboard.get_by_text("2026-12-13（あと2日）", exact=False)).to_be_visible()
    expect(dashboard.get_by_text("朝の入力：未共有・未入力").first).to_be_visible()
    logout()
    # The retained role row is present in real PostgREST, but its team is hidden.
    login(7, "#manageTab45")
    expect(page.locator("#teams20")).to_have_text("所属チームがありません。")
    assert membership_responses[-1] == [{"role": "athlete", "teams": None}]
    logout()
    # The private archive is discoverable without a visible team, but disabled by
    # default, even when the test Auth gateway recognizes the account.
    former = page.locator("#formerArchiveRehearsalV1")
    panel = page.locator("#formerArchivePanelV1")
    login(7, "#manageTab45")
    expect(former).to_be_hidden()
    logout()
    assert not any(path.endswith("/former_athlete_archive_v1") for path, _ in events)
    page.evaluate("document.documentElement.dataset.formerArchiveRehearsal='enabled'")
    login(7, "#manageTab45")
    expect(page.locator("#teams20")).to_have_text("所属チームがありません。")
    former.locator("summary").click()
    former.get_by_role("button", name="Synthetic Former Team（卒業）").click()
    expect(former.get_by_text("卒業前の架空日誌", exact=True)).to_be_visible()
    page.evaluate("""() => {
        const create = URL.createObjectURL, revoke = URL.revokeObjectURL;
        window.fixtureCSV = {};
        URL.createObjectURL = blob => {
            const url = create(blob);
            window.fixtureCSV = {url, blob, revoked: false};
            return url;
        };
        URL.revokeObjectURL = url => {
            if (window.fixtureCSV.url === url) window.fixtureCSV.revoked = true;
            revoke(url);
        };
    }""")
    former.get_by_role("button", name="練習日誌のCSVを準備", exact=True).click()
    expect(former.get_by_text("1件のCSVを準備しました。", exact=True)).to_be_visible()
    csv_link = former.get_by_role("link", name="CSVを端末に保存", exact=True)
    csv_url = csv_link.get_attribute("href")
    assert csv_url and csv_url.startswith("blob:")
    csv_data = page.evaluate("() => window.fixtureCSV.blob.text()")
    assert '卒業前の架空日誌' in csv_data and '5.25' in csv_data
    assert 'Synthetic Former Team' not in csv_data

    former.get_by_role("button", name="自己ベスト候補").click()
    expect(former.get_by_text("4:42.40 ／ 公式", exact=True)).to_be_visible()
    page.locator("#homeTab45").click()
    expect(former).to_be_hidden()
    expect(panel).to_be_empty()
    assert page.evaluate("() => window.fixtureCSV.revoked")
    page.locator("#manageTab45").click()
    former.locator("summary").click()
    expect(former.get_by_role("button", name="Synthetic Former Team（卒業）")).to_be_visible()
    logout()
    expect(panel).to_be_empty()
    for role in (1, 3):
        login(role)
        page.locator("#manageTab45").click()
        former.locator("summary").click()
        expect(former.get_by_text("表示できる過去の所属はありません。")).to_be_visible()
        expect(former.get_by_role("button", name="Synthetic Former Team（卒業）")).to_have_count(0)
        logout()
    page.evaluate("delete document.documentElement.dataset.formerArchiveRehearsal")
    print("Real Auth browser: hidden historical memberships, private archive, PB and cleanup passed.")
    # Only a disposable loopback fixture with every API request intercepted by
    # the isolated Auth/REST bridge enables the scoped chat candidate.
    page.evaluate("document.documentElement.dataset.scopedChatRehearsal='enabled'")
    login(1)
    page.locator("#contactTab49").click()
    scoped = page.locator("#scopedChatV1")
    archive = page.locator("#teamChat052")
    archive.locator(":scope > summary").click()
    expect(archive.get_by_text("切替前の架空の旧チャット", exact=True)).to_be_visible()
    expect(archive.get_by_text("旧チャットは履歴のみ表示します。", exact=False)).to_be_visible()
    expect(archive.get_by_role("button", name="チーム全体に送信")).not_to_be_visible()
    expect(archive.get_by_text("メッセージを編集", exact=True)).to_have_count(0)
    expect(archive.get_by_role("button", name="メッセージを取り下げ")).to_be_visible()
    scoped.get_by_label("送信先の種類").select_option("broadcast")
    scoped.get_by_label("連絡文").fill("隔離ブラウザーの架空の一斉連絡")
    scoped.get_by_role("button", name="宛先を確認する").click()
    expect(scoped.get_by_text("宛先：全体一斉連絡", exact=False)).to_be_visible()
    scoped.get_by_role("button", name="確認した宛先へ送信").click()
    expect(scoped.get_by_text("送信しました。", exact=True)).to_be_visible()
    scoped.get_by_label("送信先の種類").select_option("athlete_all")
    scoped.get_by_label("この連絡にグループ返信を許可する").check()
    scoped.get_by_label("連絡文").fill("隔離ブラウザーの選手グループ")
    scoped.get_by_role("button", name="宛先を確認する").click()
    expect(scoped.get_by_text("宛先：選手全体", exact=False)).to_be_visible()
    scoped.get_by_role("button", name="確認した宛先へ送信").click()
    expect(scoped.get_by_text("隔離ブラウザーの選手グループ", exact=True)).to_be_visible()
    logout()
    login(3)
    page.locator("#contactTab49").click()
    expect(scoped.get_by_text("隔離ブラウザーの架空の一斉連絡", exact=True)).to_be_visible()
    expect(scoped.get_by_label("送信先の種類")).to_have_count(0)
    expect(scoped.get_by_text("隔離ブラウザーの選手グループ", exact=True)).to_have_count(0)
    scoped.get_by_text("送信元コーチに個別返信", exact=True).click()
    scoped.get_by_label("コーチへの個別返信").fill("隔離ブラウザーの架空の個別返信")
    scoped.get_by_role("button", name="コーチだけに返信する").click()
    expect(scoped.get_by_text("コーチだけに返信しました。", exact=True)).to_be_visible()
    logout()
    login(2)
    page.locator("#contactTab49").click()
    expect(scoped.get_by_text("隔離ブラウザーの架空の一斉連絡", exact=True)).to_be_visible()
    expect(scoped.get_by_text("隔離ブラウザーの架空の個別返信", exact=True)).to_have_count(0)
    discussion=scoped.locator("article").filter(has_text="隔離ブラウザーの選手グループ")
    discussion.get_by_text("このグループに返信", exact=True).click()
    discussion.get_by_label("グループへの返信").fill("隔離ブラウザーから選手グループに返信")
    discussion.get_by_role("button", name="グループ返信の宛先を確認").click()
    expect(discussion.get_by_text("このグループだけに返信します", exact=False)).to_be_visible()
    discussion.get_by_role("button", name="確認したグループへ返信").click()
    expect(discussion.get_by_text("グループに返信しました。", exact=True)).to_be_visible()
    logout()
    login(1)
    page.locator("#contactTab49").click()
    expect(scoped.get_by_text("隔離ブラウザーの架空の個別返信", exact=True)).to_be_visible()
    expect(scoped.get_by_text("の保護者（ID ", exact=False)).to_be_visible()
    expect(scoped.get_by_text("隔離ブラウザーから選手グループに返信", exact=True)).to_be_visible()
    page.once("dialog", lambda dialog: dialog.accept())
    scoped.get_by_role("button", name="グループの投稿を取り下げる").click()
    expect(scoped.get_by_text("コーチが投稿を取り下げました。", exact=True)).to_be_visible()
    expect(scoped.get_by_text("隔離ブラウザーから選手グループに返信", exact=True)).to_have_count(0)
    assert not failures, failures
    print("Real Auth browser: calendar, sibling invitations, diary, competition, fees, attendance and scoped chat passed.")


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM"))
            run_browser(browser, f"http://127.0.0.1:{server.server_port}",
                        exit_only=os.environ.get("SAKURA_EXIT_BROWSER_ONLY") == "1",
                        registration_only=os.environ.get("SAKURA_REGISTRATION_BROWSER_ONLY") == "1")
        finally:
            server.shutdown()
