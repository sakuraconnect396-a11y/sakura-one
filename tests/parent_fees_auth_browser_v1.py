"""Open the real parent panel with local Auth + REST for family membership and fees.

Unrelated GETs are stubbed. Unrelated writes and every external request are blocked.
"""
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
import subprocess
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from parent_fees_real_auth_v1 import API, AUTH, BANK, CASH, CLIENT, FEE, TEAM
from training_planner_browser import ROOT
from urllib.error import HTTPError
from urllib.request import Request


FIXTURE = "https://ffffffffffffffffffff.supabase.co"
PARENT_API = {"team_members", "athletes", "parent_links", "monthly_fees"}
BRIDGE = """
import json, sys
from urllib.error import HTTPError
from urllib.request import Request, ProxyHandler, build_opener
url, method, headers, body = json.load(sys.stdin)
try:
    response = build_opener(ProxyHandler({})).open(Request(
        url, method=method, headers=headers, data=body.encode() if body is not None else None), timeout=5)
except HTTPError as error:
    response = error
with response:
    print(json.dumps([response.status, response.read().decode()]))
"""


def exchange(url, method, headers, body):
    bridge = os.environ.get("SAKURA_AUTH_BRIDGE")
    if bridge:
        res = subprocess.run(["docker", "exec", "-i", bridge, "python", "-c", BRIDGE],
                             input=json.dumps([url, method, headers, body]),
                             capture_output=True, text=True, timeout=10, check=True)
        return json.loads(res.stdout)
    try:
        response = CLIENT.open(Request(url, method=method, headers=headers,
                                       data=body.encode() if body is not None else None), timeout=5)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.read().decode()


def coach_action(command):
    headers = {"Content-Type": "application/json"}
    status, auth = exchange(AUTH + "/token?grant_type=password", "POST", headers, json.dumps({
        "email": "fees-test-1@example.invalid", "password": "synthetic-fees-password",
    }))
    assert status == 200, ("fixture coach login", status)
    headers["Authorization"] = "Bearer " + json.loads(auth)["access_token"]
    name, field = ("confirm_monthly_fees", {"p_fee_ids": [FEE]}) if command == "confirm" else (
        "cancel_fee_confirmation", {"p_fee_id": FEE})
    status, body = exchange(API + "/rpc/" + name, "POST", headers, json.dumps(dict(field, p_team_id=TEAM)))
    return status, json.loads(body)


def test_parent(page, base):
    seen = []
    blocked = []

    def route_request(route):
        req = route.request
        url = urlsplit(req.url)
        if f"{url.scheme}://{url.netloc}" == base:
            if url.path == "/index.html":
                html, count = re.subn(r"(?m)^const base='[^']+';$",
                    f"const base='{FIXTURE}';", (ROOT / "index.html").read_text(encoding="utf-8"))
                assert count == 1
                route.fulfill(content_type="text/html; charset=utf-8", body=html)
            else:
                route.continue_()
            return
        if f"{url.scheme}://{url.netloc}" != FIXTURE:
            route.abort()
            return
        path = url.path
        if req.method == "POST" and path in ("/auth/v1/token", "/auth/v1/logout"):
            target = AUTH + path.removeprefix("/auth/v1")
        elif req.method == "GET" and path.startswith("/rest/v1/"):
            resource = path.removeprefix("/rest/v1/")
            if resource not in PARENT_API:
                route.fulfill(json=[])
                return
            target = API + "/" + resource
        else:
            blocked.append((req.method, path))
            route.abort()
            return
        status, body = exchange(target + ("?" + url.query if url.query else ""), req.method,
                                {k: v for k, v in req.headers.items() if k in ("authorization", "content-type")},
                                req.post_data)
        if path == "/rest/v1/monthly_fees":
            seen.append((status, json.loads(body)))
        route.fulfill(status=status, content_type="application/json", body=body)

    page.route("**/*", route_request)
    page.clock.set_fixed_time(datetime(2026, 12, 20, 1, tzinfo=timezone.utc))
    page.goto(base + "/index.html")
    page.locator("#email20").fill("fees-test-3@example.invalid")
    page.locator("#password20").fill("synthetic-fees-password")
    page.locator("#login20 button[type=submit]").click()
    page.get_by_role("button", name="月謝の確認", exact=True).click()
    fee = page.locator("#member22 details[data-team-fee039]:visible")
    expect(fee.get_by_text("コーチの支払い確認はまだです", exact=True)).to_be_visible()
    expect(fee.get_by_text("12,000円")).to_be_visible()
    assert seen[-1] == (200, [BANK])
    refresh = fee.get_by_role("button", name="月謝の状況を更新")
    assert coach_action("confirm") == (200, 1)
    refresh.click()
    expect(fee.get_by_text("支払い確認済み", exact=True)).to_be_visible()
    assert seen[-1] == (200, [dict(BANK, payment_status="paid")])
    assert coach_action("cancel") == (200, True)
    refresh.click()
    expect(fee.get_by_text("コーチの支払い確認はまだです", exact=True)).to_be_visible()
    assert seen[-1] == (200, [BANK])
    page.get_by_label("表示するお子さん").select_option("20000000-0000-0000-0000-000000000002")
    expect(fee.get_by_text("支払い不要（免除）", exact=True)).to_be_visible()
    expect(fee.get_by_text("12,000円")).to_have_count(0)
    assert seen[-1] == (200, [CASH])
    assert not blocked, blocked
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        if os.environ.get("SAKURA_TEST_WEBKIT") == "1":
            browser = pw.webkit.launch()
        else:
            browser = pw.chromium.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM"))
        try:
            page = browser.new_page(viewport={"width": 375, "height": 812}, has_touch=True, is_mobile=True,
                                    timezone_id="Asia/Tokyo", service_workers="block")
            test_parent(page, f"http://127.0.0.1:{server.server_port}")
        finally:
            browser.close()
            server.shutdown()
    print("Mobile parent panel reflects confirmed, cancelled and waived fees from local Auth + REST")


if __name__ == "__main__":
    main()
