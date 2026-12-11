"""Run through real isolated Auth and diary REST from the browser.

Non-diary reads use empty fixture responses. External network is blocked.
"""
import json
import os
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit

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
    "rpc/edit_training_diary_with_venue", "team_locations", "rpc/shared_distance_ranking",
    "training_ranking_preferences",
}
EMPTY_READS = {
    "notifications", "training_menus", "training_categories", "team_events",
    "event_attendance", "athlete_locations", "competition_records",
}


def run_browser(browser, base):
    page = browser.new_page(viewport={"width": 375, "height": 812}, timezone_id="Asia/Tokyo")
    page.clock.set_fixed_time(TEST_TIME)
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
        if status >= 400:
            failure = json.loads(body) if body else {}
            failures.append((path, status, failure.get("code") or failure.get("error_code")))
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
    logout()

    login(2)
    page.locator("#recordsTab49").click()
    diary = page.locator("#member22 > details").filter(has_text="Synthetic Aの練習日誌")
    diary.locator("summary").click()
    diary.get_by_label("練習内容").fill("ブラウザから保存した架空日誌")
    diary.get_by_label("実走距離（km）").fill("6.25")
    diary.get_by_label("実際の練習拠点").select_option(label="Fixture East")
    diary.get_by_role("button", name="日誌を保存").click()
    expect(diary).to_contain_text("ブラウザから保存した架空日誌", timeout=12000)
    assert ("/rest/v1/rpc/create_training_diary_with_venue", 200) in events
    expect(diary).to_contain_text("実走距離：6.25 km")
    expect(diary).to_contain_text("練習拠点：Fixture East")
    logout()

    login(3)
    page.locator("#recordsTab49").click()
    diary.locator("summary").click()
    expect(diary).to_contain_text("ブラウザから保存した架空日誌")
    expect(diary).to_contain_text("実走距離：6.25 km")
    expect(diary).to_contain_text("練習拠点：Fixture East")
    expect(diary.get_by_role("button", name="日誌を保存")).to_have_count(0)
    expect(diary.get_by_role("button", name="編集")).to_have_count(0)
    logout()

    login(5)
    page.locator("#recordsTab49").click()
    expect(diary).to_have_count(0)
    logout()
    login(6, "#manageTab45")
    expect(page.locator("#teams20")).to_have_text("所属チームがありません。")
    expect(diary).to_have_count(0)
    assert not failures, failures
    print("Real Auth browser login, diary write, parent read-only access and role isolation passed.")


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM"))
            run_browser(browser, f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
