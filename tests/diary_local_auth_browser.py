"""Run through real isolated Auth and diary REST from the browser.

Non-diary reads use empty fixture responses. External network is blocked.
"""
import base64
import json
import os
import re
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import unquote, urlsplit

from playwright.sync_api import expect, sync_playwright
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
    "event_attendance", "team_events", "athlete_locations", "athlete_schedule_entries", "rpc/create_invite", "rpc/accept_invite",
}
EMPTY_READS = {
    "notifications", "training_menus", "training_categories",
    "athlete_locations",
}


def run_browser(browser, base):
    page = browser.new_page(viewport={"width": 375, "height": 812}, has_touch=True, is_mobile=True, timezone_id="Asia/Tokyo")
    page.clock.set_fixed_time(TEST_TIME)
    page.on("pageerror", lambda error: print(error, flush=True))
    events = []
    failures = []

    def route_request(route):
        request = route.request
        url = urlsplit(request.url)
        if f"{url.scheme}://{url.netloc}" == base:
            route.continue_()
            return
        if url.hostname != "svpuclllwqcyqyvfsrse.supabase.co":
            route.abort()
            return
        path = url.path
        if path in {"/auth/v1/token", "/auth/v1/logout"}:
            uri = "http://127.0.0.1:9999/" + path.removeprefix("/auth/v1/")
        elif path.removeprefix("/rest/v1/") in REST_PATHS:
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
        if status >= 400 and not (path.endswith("/accept_invite") and status == 400):
            failure = json.loads(body) if body else {}
            failures.append((path, status, failure.get("code") or failure.get("error_code"), failure.get("message")))
            print(failures[-1], flush=True)
        route.fulfill(status=status, body=body, content_type="application/json")

    page.route("**/*", route_request)
    page.goto(base + "/")
    page.set_default_timeout(9000)

    def login(role, tab="#homeTab45"):
        page.locator("#email20").fill(f"diary-role-{role}@example.invalid")
        page.locator("#password20").fill("diary-fixture-password")
        page.locator("#login20 button[type=submit]").click()
        expect(page.locator(tab)).to_have_attribute("aria-pressed", "true", timeout=12000)

    def logout():
        page.locator("#logout20").click()
        expect(page.locator("#login20")).to_be_visible()
        expect(page.locator("#member22")).to_be_empty()

    login(1)
    expect(page.locator("#adminTab51")).to_be_visible()
    page.locator("#adminTab51").click()
    expect(page.locator("#list21")).to_contain_text("Synthetic A")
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
        card = page.locator("#list21 > .item").filter(has_text=name)
        card.get_by_role("button", name="保護者用招待コード").click()
        code = card.get_by_label("保護者用招待コード（7日間・1回限り）")
        expect(code).to_be_visible()
        codes.append(code.input_value())
    assert len(set(codes)) == 3
    page.locator("#scheduleTab49").click()
    calendar = page.locator("#seasonSchedule037")
    calendar.locator(":scope > summary").click()
    expect(calendar.get_by_role("button", name="年間スケジュール")).to_be_visible()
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
    form.get_by_label("出場種目").fill("1500m")
    form.get_by_label("目標記録").fill("4:30")
    form.get_by_role("button", name="予定を保存").tap()
    expect(calendar.get_by_text("目標記録：4:30")).to_be_visible()
    calendar.get_by_role("button", name="2026-12-15 1件").tap()
    expect(calendar.get_by_text("3拠点のチーム大会", exact=True)).to_be_visible()
    calendar.get_by_text("遠征・合宿の案内", exact=True).tap()
    calendar.get_by_label("集合場所").fill("架空の集合場所")
    calendar.get_by_role("button", name="遠征・合宿の案内を保存").tap()
    expect(calendar.get_by_text("案内を下書き保存しました。")).to_be_visible()
    calendar.get_by_label("出欠登録済みの選手・保護者に公開").check()
    calendar.get_by_role("button", name="遠征・合宿の案内を保存").tap()
    expect(calendar.get_by_text("案内を公開しました。")).to_be_visible()

    page.locator("#recordsTab49").click()
    development = page.locator("#development038")
    development.locator("summary").tap()
    standards_form = development.locator("form").filter(has=page.get_by_role("button", name="標準記録を登録"))
    try:
        standards_form.get_by_label("年度", exact=True).fill("2026")
    except Exception:
        print(development.inner_text(), events[-20:], flush=True)
        raise
    standards_form.get_by_label("大会名", exact=True).fill("開発版大会")
    standards_form.get_by_label("種目（大会記録と同じ表記）").fill("100m")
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
    roster = development.locator("details").filter(has=page.get_by_text("健康データの担当者・年齢区分", exact=True))
    roster.locator("summary").tap()
    roster.get_by_label("確認済み年齢区分").select_option("minor")
    roster.get_by_role("button", name="年齢区分を保存").tap()
    expect(roster.get_by_text("保存しました。", exact=True)).to_be_visible()
    roster.get_by_label("担当者のアカウントID").fill("10000000-0000-0000-0000-000000000001")
    roster.get_by_role("button", name="担当者を登録").tap()
    expect(roster.get_by_text("担当者を登録しました。")).to_be_visible()
    dashboard = page.locator("#staffDashboard040")
    dashboard.locator(":scope > summary").tap()
    expect(dashboard.get_by_text("2026-12-13（あと2日）", exact=False)).to_be_visible()
    expect(dashboard.get_by_text("朝の入力：未共有・未入力").first).to_be_visible()
    settings_staff = dashboard.locator("details").filter(has=page.get_by_text("スタッフ権限・練習グループ設定", exact=True))
    settings_staff.locator("summary").tap()
    settings_staff.get_by_label("担当者のアカウントID").fill("10000000-0000-0000-0000-000000000006")
    settings_staff.get_by_label("スタッフ役職").select_option("trainer")
    settings_staff.get_by_label("ダッシュボードの閲覧").check()
    settings_staff.get_by_label("指導・相談の閲覧").check()
    settings_staff.get_by_role("button", name="スタッフ権限を保存").tap()
    expect(settings_staff.get_by_text("スタッフ権限を保存しました。")).to_be_visible()
    settings_staff.get_by_label("グループ設定の選手").select_option(label="Synthetic A")
    settings_staff.get_by_label("練習グループ", exact=True).fill("Fixture A group")
    settings_staff.get_by_role("button", name="グループを保存").tap()
    expect(settings_staff.get_by_text("グループを保存しました。", exact=False)).to_be_visible()
    dashboard.get_by_role("button", name="ダッシュボードを更新").tap()
    dashboard.get_by_label("練習グループ", exact=True).select_option(label="Fixture A group")
    expect(dashboard.locator(".staff-cards040 article")).to_have_count(1)
    for width in (375, 768, 1280):
        page.set_viewport_size({"width": width, "height": 812})
        assert dashboard.locator(".staff-cards040").evaluate("(el) => el.scrollWidth <= el.clientWidth")
    page.set_viewport_size({"width": 375, "height": 812})

    logout()

    login(2)
    page.locator("#recordsTab49").click()
    diary = page.locator("#member22 details").filter(has_text="Synthetic Aの練習日誌")
    diary.locator(":scope > summary").click()
    diary.get_by_label("練習内容").fill("ブラウザから保存した架空日誌")
    creator = diary.locator("form").filter(has=page.get_by_role("button", name="日誌を保存"))
    gps = creator.locator("details").filter(has_text="GPSウォッチの記録を取り込む")
    gps.locator("summary").click()
    diary_date = creator.get_by_label("練習日", exact=True)
    default_diary_date = diary_date.input_value()
    assert default_diary_date != "2026-12-12"
    first_watch_file = {
        "name": "fixture-private-route.gpx", "mimeType": "application/gpx+xml",
        "buffer": b'<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk>'
                  b'<name>fixture-private-track-title</name><trkseg>'
                  b'<trkpt lat="0" lon="0"><time>2026-12-11T23:30:00Z</time></trkpt>'
                  b'<trkpt lat="0" lon="0.0562076"><time>2026-12-12T00:00:00Z</time></trkpt>'
                  b'</trkseg></trk></gpx>',
    }
    private_watch_markers = (
        first_watch_file["name"], "fixture-private-track-title", "0.0562076",
        "2026-12-11T23:30:00Z", base64.b64encode(first_watch_file["buffer"]).decode(),
    )
    gps_requests = []

    def observe_gpx_request(request):
        # Retain only outcomes and explicit writes for this synthetic fixture.
        transmitted = unquote(request.url) + "\n" + (request.post_data or "")
        gps_requests.append(any(marker in transmitted for marker in private_watch_markers))

    page.on("request", observe_gpx_request)
    gps.get_by_label("GPX・TCX・FITファイル", exact=True).set_input_files(first_watch_file)
    expect(gps).to_contain_text("6.25 km")
    gps.get_by_role("button", name="日誌の入力欄に反映").click()
    expect(creator.get_by_label("練習日", exact=True)).to_have_value("2026-12-12")
    expect(creator.get_by_label("練習時間（分）")).to_have_value("30")
    expect(creator.get_by_label("実走距離（km）")).to_have_value("6.25")
    creator.get_by_label("練習の時間帯").select_option("early")
    creator.get_by_role("group", name="練習強度（任意）").get_by_role("button", name="5", exact=True).tap()
    diary.get_by_label("実際の練習拠点").select_option(label="Fixture East")
    expect(diary.get_by_role("img", name="SAKURA ONE")).to_be_visible()
    weather = diary.get_by_role("group", name="天気")
    assert weather.evaluate("(el) => el.scrollWidth <= el.clientWidth")
    diary.get_by_role("button", name="晴れ", exact=True).tap()
    diary.get_by_label("走路の種類").select_option("track")
    diary.get_by_label("気温（℃）").fill("-2.5")
    diary.get_by_label("湿度（％）").fill("0")
    diary.get_by_label("風速（m/s）").fill("3.2")
    diary.get_by_label("風向き").select_option("NW")
    with page.expect_response(
        lambda response: urlsplit(response.url).path == "/rest/v1/rpc/save_training_session_039"
    ) as gpx_save:
        diary.get_by_role("button", name="日誌を保存").click()
    expect(diary).to_contain_text("ブラウザから保存した架空日誌", timeout=12000)
    assert gpx_save.value.ok
    payload = gpx_save.value.request.post_data_json
    assert set(payload) == {
        "p_edit", "p_session_kind", "p_duration", "p_team_id", "p_athlete_id",
        "p_log_date", "p_detail", "p_metrics", "p_environment", "p_location_id",
        "p_scores", "p_request_id",
    }
    assert payload["p_log_date"] == "2026-12-12"
    assert payload["p_duration"] == 30
    assert payload["p_scores"]["distance_km"] == 6.25
    assert re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-8[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                        payload["p_request_id"])
    page.remove_listener("request", observe_gpx_request)
    assert gps_requests and not any(gps_requests), "GPX source data left the browser"
    assert not page.evaluate(
        "(markers) => [localStorage, sessionStorage].some(storage => Object.entries(storage)"
        ".some(([key,value]) => markers.some(marker => (key + value).includes(marker))))",
        list(private_watch_markers),
    ), "GPX source data was retained in web storage"
    assert ("/rest/v1/rpc/save_training_session_039", 200) in events
    expect(diary).to_contain_text("実走距離：6.25 km")
    expect(diary_date).to_have_value(default_diary_date)
    next_watch_file = {
        **first_watch_file, "name": "next-day.gpx",
        "buffer": first_watch_file["buffer"].replace(b"2026-12-11", b"2026-12-12").replace(
            b"2026-12-12T00:00", b"2026-12-13T00:00"
        ),
    }
    gps.get_by_label("GPX・TCX・FITファイル", exact=True).set_input_files(next_watch_file)
    expect(gps).to_contain_text("練習日 2026-12-13")
    gps.get_by_role("button", name="日誌の入力欄に反映").click()
    expect(diary_date).to_have_value("2026-12-13")
    gps.get_by_role("button", name="取り込みを取り消す").click()
    expect(diary_date).to_have_value(default_diary_date)
    gps.get_by_label("GPX・TCX・FITファイル", exact=True).set_input_files({
        **first_watch_file, "name": "same-file-with-a-different-name.gpx"
    })
    expect(gps).to_contain_text("このファイルは登録済みです。")
    expect(gps.get_by_role("button", name="日誌の入力欄に反映")).to_be_disabled()
    expect(creator.get_by_label("実走距離（km）")).to_have_value("")
    gps.get_by_label("GPX・TCX・FITファイル", exact=True).set_input_files({
        "name": "same-workout-different-format.tcx", "mimeType": "application/xml",
        "buffer": b'<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2"><Activities>'
                  b'<Activity Sport="Running"><Id>2026-12-11T23:30:00Z</Id>'
                  b'<Lap StartTime="2026-12-11T23:30:00Z"><TotalTimeSeconds>1800</TotalTimeSeconds>'
                  b'<DistanceMeters>6240</DistanceMeters></Lap></Activity></Activities></TrainingCenterDatabase>',
    })
    expect(gps).to_contain_text("同じ日の似た記録があります。")
    expect(gps.get_by_role("button", name="別の練習として入力欄に反映")).to_be_enabled()
    expect(creator.get_by_label("実走距離（km）")).to_have_value("")


    expect(diary).to_contain_text("練習拠点：Fixture East")
    expect(diary).to_contain_text("晴れ ／ トラック ／ 気温 -2.5 ℃ ／ 湿度 0 ％ ／ 風速 3.2 m/s ／ 北西")
    saved_entry = diary.get_by_text("ブラウザから保存した架空日誌", exact=True).locator("..")
    saved_entry.get_by_role("button", name="編集", exact=True).click()
    editor = diary.locator("form").filter(has=page.get_by_role("button", name="変更を保存"))
    expect(editor.get_by_role("button", name="晴れ", exact=True)).to_have_attribute("aria-pressed", "true")
    editor.get_by_role("button", name="雨", exact=True).tap()
    editor.get_by_label("風速（m/s）").fill("")
    editor.get_by_role("button", name="変更を保存").click()
    expect(diary).to_contain_text("雨 ／ トラック ／ 気温 -2.5 ℃ ／ 湿度 0 ％ ／ 北西")
    assert ("/rest/v1/rpc/save_training_session_039", 200) in events
    for location, distance in (("Fixture West", "4.75"), ("Fixture Central", "3.50")):
        creator.get_by_label("練習日", exact=True).fill("2026-12-12")
        creator.get_by_label("練習の時間帯").select_option("afternoon" if location.endswith("West") else "evening")
        creator.get_by_label("練習時間（分）").fill("20")
        creator.get_by_role("group", name="練習強度（任意）").get_by_role("button", name="5", exact=True).tap()
        diary.get_by_label("練習内容").fill(location + " diary")
        if location.endswith("West"):
            gps.get_by_label("GPX・TCX・FITファイル", exact=True).set_input_files({
                "name": "fictional.tcx", "mimeType": "application/xml",
                "buffer": b'<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2"><Activities>'
                          b'<Activity Sport="Running"><Id>2026-12-12T05:00:00Z</Id>'
                          b'<Lap StartTime="2026-12-12T05:00:00Z"><TotalTimeSeconds>1200</TotalTimeSeconds>'
                          b'<DistanceMeters>4750</DistanceMeters></Lap></Activity></Activities></TrainingCenterDatabase>',
            })
            expect(gps).to_contain_text("4.75 km")
            gps.get_by_role("button", name="日誌の入力欄に反映").click()
            expect(creator.get_by_label("実走距離（km）")).to_have_value("4.75")
        else:
            fit_fixture = json.loads((ROOT / "tests/fixtures/watch_fit_051.json").read_text())
            gps.get_by_label("GPX・TCX・FITファイル", exact=True).set_input_files({
                "name": "fictional-fit.zip", "mimeType": "application/zip",
                "buffer": base64.b64decode(fit_fixture["zipFixtureCentral"]),
            })
            expect(gps).to_contain_text("3.5 km")
            gps.get_by_role("button", name="日誌の入力欄に反映").click()
            expect(creator.get_by_label("実走距離（km）")).to_have_value("3.5")
        diary.get_by_label("実際の練習拠点").select_option(label=location)
        diary.get_by_role("button", name="日誌を保存").click()
        expect(diary).to_contain_text(location + " diary")
        expect(diary_date).to_have_value("2026-12-12")
        expect(diary).to_contain_text("練習拠点：" + location)
        if location.endswith("Central"):
            gps.get_by_label("GPX・TCX・FITファイル", exact=True).set_input_files({
                "name": "same-file-alone.fit", "mimeType": "application/vnd.ant.fit",
                "buffer": base64.b64decode(fit_fixture["fixtureCentral"]),
            })
            expect(gps).to_contain_text("このファイルは登録済みです")
    page.locator("#scheduleTab49").click()
    calendar.locator(":scope > summary").click()
    calendar.get_by_label("予定の絞り込み").select_option("affiliation")
    calendar.get_by_role("button", name="2026-12-15 1件").tap()
    expect(calendar.get_by_text("3拠点のチーム大会", exact=True)).to_be_visible()
    calendar.get_by_label("予定の絞り込み").select_option("all")
    calendar.get_by_role("button", name="予定を追加").tap()
    form.get_by_label("予定名").fill("本人だけの学校行事")
    form.get_by_label("予定の種類").select_option("school")
    form.get_by_label("開始日", exact=True).fill("2026-12-14")
    form.get_by_role("button", name="予定を保存").tap()
    card = calendar.locator("article").filter(has_text="本人だけの学校行事")
    expect(card).to_be_visible()
    card.get_by_role("button", name="編集").tap()
    form.get_by_label("備考").fill("更新した備考")
    form.get_by_role("button", name="予定を保存").tap()
    expect(card).to_contain_text("更新した備考")
    page.locator("#recordsTab49").click()
    development.locator("summary").tap()
    pace = development.locator("form").filter(has=page.get_by_role("button", name="計算", exact=True))
    pace.get_by_label("種目・設定名").fill("練習ペース")
    pace.get_by_label("総距離（m）").fill("1500")
    pace.get_by_label("目標タイム（秒、または分:秒 / 時:分:秒）").fill("4:30")
    pace.get_by_role("button", name="計算", exact=True).tap()
    expect(development.get_by_role("row").last).to_contain_text("1,500m54.00秒4:30.00")
    development.get_by_role("button", name="通過タイムを保存").tap()
    expect(development.get_by_role("button", name="練習ペース", exact=True)).to_be_visible()

    goal = development.locator("form").filter(has=page.get_by_role("button", name="目標を登録"))
    goal.get_by_label("種目（大会記録と同じ表記）").fill("100m")
    goal.get_by_label("目標・標準の数値").fill("16")
    goal.get_by_label("達成期限").fill("2026-12-31")
    goal.get_by_role("button", name="目標を登録").tap()
    expect(development.get_by_text("期限内達成", exact=False)).to_be_visible()
    expect(development.get_by_text("標準突破（出場資格は別途確認）", exact=False).first).to_be_visible()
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

    expect(development.get_by_text("走行距離（km）：14.5", exact=False)).to_be_visible()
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
    page.locator("#recordsTab49").click()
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
    expect(diary).to_contain_text("実走距離：6.25 km")
    expect(diary).to_contain_text("練習拠点：Fixture East")
    expect(diary).to_contain_text("雨 ／ トラック ／ 気温 -2.5 ℃ ／ 湿度 0 ％ ／ 北西")
    expect(diary).to_contain_text("Fixture West diary")
    expect(diary).to_contain_text("Fixture Central diary")
    expect(diary.get_by_role("button", name="日誌を保存")).to_have_count(0)
    expect(diary.get_by_role("button", name="編集")).to_have_count(0)

    siblings = page.locator("#member22").get_by_label("表示する選手", exact=True)
    expect(siblings.locator("option")).to_have_text(["Synthetic A", "Synthetic B", "Synthetic C"])
    for index, name in enumerate(("Synthetic A", "Synthetic B", "Synthetic C"), 1):
        siblings.select_option(label=name)
        fees = page.locator("#member22 details").filter(has=page.get_by_text(name + "の月謝", exact=True))
        expect(fees).to_be_hidden()
        for title, expected in (("大会記録", name + " meet"),):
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
        attendance = page.locator("#member22 details").filter(has=page.get_by_text(name + "：練習・大会の出欠", exact=True))
        attendance.locator("summary").click()
        expect(attendance).to_contain_text(name + " practice")
        places = ("Fixture East", "Fixture West", "Fixture Central") if index == 1 else ("Fixture East",)
        expect(attendance.locator("form")).to_have_count(len(places))
        for location in places:
            response = attendance.locator("form").filter(has_text=location)
            response.locator("select").first.select_option("undecided")
            response.get_by_role("button", name="出欠を保存").click()
            expect(response).to_contain_text("保存しました。")
        page.locator("#recordsTab49").click()
    page.locator("#scheduleTab49").click()
    calendar.locator(":scope > summary").click()
    calendar.get_by_label("予定の絞り込み").select_option("personal")
    calendar.get_by_role("button", name="2026-12-14 1件").tap()
    expect(card).to_contain_text("更新した備考")
    expect(card.get_by_role("button", name="編集")).to_have_count(0)
    calendar.get_by_label("選手の表示").select_option(label="Synthetic B")
    expect(card).to_have_count(0)
    calendar.get_by_label("選手の表示").select_option(label="全員")
    expect(card).to_be_visible()
    page.locator("#recordsTab49").click()
    development.locator("summary").tap()
    child = development.get_by_label("育成記録の選手")
    expect(development.get_by_text("ブラウザ検証の架空の部位", exact=False)).to_be_visible()
    expect(development.get_by_role("button", name="経過を記録")).to_have_count(0)
    morning.locator("summary").tap()
    expect(morning.get_by_text("体調：4", exact=False)).to_be_visible()
    expect(morning.get_by_text("睡眠時間：7.5", exact=False)).to_have_count(0)
    child.select_option(label="Synthetic B")
    expect(development.get_by_text("ブラウザ検証の架空の部位", exact=False)).to_have_count(0)
    expect(development.get_by_role("button", name="練習ペース", exact=True)).to_have_count(0)
    logout()

    login(2)
    page.locator("#scheduleTab49").click()
    calendar.locator(":scope > summary").click()
    calendar.get_by_label("予定の絞り込み").select_option("personal")
    calendar.get_by_role("button", name="2026-12-14 1件").tap()
    page.once("dialog", lambda dialog: dialog.accept())
    card.get_by_role("button", name="削除").tap()
    expect(calendar.get_by_role("button", name="2026-12-14 0件")).to_be_visible()
    expect(card).to_have_count(0)
    logout()

    # Distance-free FIT goes through the real session RPC, then a new Auth
    # session reads it back. No synthetic REST responses in this path.
    login(2)
    page.locator("#recordsTab49").click()
    diary.locator(":scope > summary").click()
    timer_gps = diary.locator("details").filter(has_text="GPSウォッチの記録を取り込む")
    timer_gps.locator(":scope > summary").click()
    timer_picker = timer_gps.get_by_label("GPX・TCX・FITファイル", exact=True)
    timer_fixture = json.loads((ROOT / "tests/fixtures/watch_fit_051.json").read_text())
    timer_file = {
        "name": "fictional-timer.fit",
        "mimeType": "application/vnd.ant.fit",
        "buffer": base64.b64decode(timer_fixture["noDistance"]),
    }
    timer_picker.set_input_files(timer_file)
    expect(timer_gps).to_contain_text("距離は手入力")
    timer_gps.get_by_role("button", name="日誌の入力欄に反映", exact=True).click()
    expect(creator.get_by_label("練習時間（分）")).to_have_value("15")
    expect(creator.get_by_label("実走距離（km）")).to_have_value("")
    diary.get_by_label("練習内容").fill("架空FITの時間のみ")
    with page.expect_response(
        lambda response: urlsplit(response.url).path == "/rest/v1/rpc/save_training_session_039"
    ) as timer_save:
        diary.get_by_role("button", name="日誌を保存", exact=True).click()
    assert timer_save.value.ok, timer_save.value.status
    expect(diary.get_by_text("架空FITの時間のみ", exact=True)).to_be_visible()
    logout()

    login(2)
    page.locator("#recordsTab49").click()
    diary.locator(":scope > summary").click()
    timer_entry = diary.get_by_text("架空FITの時間のみ", exact=True)
    expect(timer_entry).to_have_count(1)
    expect(timer_entry.locator("..")).to_contain_text("練習時間 15分")
    expect(timer_entry.locator("..")).not_to_contain_text("実走距離")
    timer_gps.locator(":scope > summary").click()
    timer_picker.set_input_files({**timer_file, "name": "renamed-timer.fit"})
    expect(timer_gps).to_contain_text("このファイルは登録済みです")
    expect(timer_gps.get_by_role("button", name="日誌の入力欄に反映", exact=True)).to_be_disabled()
    expect(timer_entry).to_have_count(1)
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
    assert not failures, failures
    print("Real Auth browser: calendar, sibling invitations, diary, competition, fees and attendance passed.")


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM"))
            run_browser(browser, f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
