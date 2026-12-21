"""Open the real parent panel with local Auth + REST for family membership and fees.

Unrelated GETs are stubbed. Unrelated writes and every external request are blocked.
"""
from datetime import date, datetime, timedelta, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
import subprocess
import sys
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from parent_fees_real_auth_v1 import API, AUTH, BANK, CASH, CLIENT, FEE, TEAM
from training_planner_browser import ROOT
from sibling_fees_real_auth_v1 import A, B, expected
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


def open_panel(page, base, today, athlete=None, *, coach=False):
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
        elif coach and req.method == "POST" and path in (
                "/rest/v1/rpc/confirm_monthly_fees", "/rest/v1/rpc/cancel_fee_confirmation"):
            name = path.rsplit("/", 1)[-1]
            assert req.post_data_json == ({"p_team_id": TEAM, "p_fee_ids": [FEE]} if name == "confirm_monthly_fees"
                                          else {"p_team_id": TEAM, "p_fee_id": FEE})
            target = API + "/rpc/" + name
        elif req.method == "POST" and path == "/rest/v1/rpc/get_sibling_fee_settings_v1" and coach:
            route.fulfill(json={"enabled": False, "revision": 0, "rules": [], "pairs": []})
            return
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
            seen.append((req.url, status, json.loads(body)))
        route.fulfill(status=status, content_type="application/json", body=body)

    page.route("**/*", route_request)
    page.clock.set_fixed_time(datetime.combine(today, datetime.min.time(), timezone.utc))
    page.goto(base + "/index.html")
    page.locator("#email20").fill(f"fees-test-{1 if coach else 3}@example.invalid")
    page.locator("#password20").fill("synthetic-fees-password")
    page.locator("#login20 button[type=submit]").click()
    if coach:
        page.locator("#adminTab51").click()
        panel = page.locator("#coachSiblingFeeV1")
        panel.locator(":scope > summary").click()
        panel.get_by_text("月謝の支払い確認", exact=True).click()
        return panel
    page.get_by_role("button", name="月謝の確認", exact=True).click()
    picker = page.get_by_label("表示するお子さん")
    if athlete is not None and picker.input_value() != athlete:
        picker.select_option(athlete)
    return seen, blocked, picker


def test_parent(page, base):
    seen, blocked, picker = open_panel(page, base, date(2026, 12, 20))
    fee = page.locator("#member22 details[data-team-fee039]:visible")
    expect(fee.get_by_text("コーチの支払い確認はまだです", exact=True)).to_be_visible()
    expect(fee.get_by_text("12,000円")).to_be_visible()
    assert seen[-1][1:] == (200, [BANK])
    refresh = fee.get_by_role("button", name="月謝の状況を更新")
    with page.context.browser.new_context(viewport={"width": 375, "height": 812}, is_mobile=True,
                                          has_touch=True, service_workers="block") as coach_context:
        coach_page = coach_context.new_page()
        coach = open_panel(coach_page, base, date(2026, 12, 20), coach=True)
        coach.get_by_role("button", name="入金を確認する：架空 あおい").click()
        coach.get_by_role("button", name="受け取ったことを記録する").click()
        expect(coach.get_by_text("支払いを確認済みにしました。", exact=False)).to_be_visible()
    refresh.click()
    expect(fee.get_by_text("支払い確認済み", exact=True)).to_be_visible()
    assert seen[-1][1:] == (200, [dict(BANK, payment_status="paid")])
    with page.context.browser.new_context(viewport={"width": 375, "height": 812}, is_mobile=True,
                                          has_touch=True, service_workers="block") as coach_context:
        coach_page = coach_context.new_page()
        coach = open_panel(coach_page, base, date(2026, 12, 20), coach=True)
        coach.get_by_role("button", name="支払い確認を取り消す：架空 あおい").click()
        coach.get_by_role("button", name="未確認に戻す").click()
        expect(coach.get_by_text("支払い確認を取り消しました。", exact=False)).to_be_visible()
    refresh.click()
    expect(fee.get_by_text("コーチの支払い確認はまだです", exact=True)).to_be_visible()
    assert seen[-1][1:] == (200, [BANK])
    picker.select_option(B)
    expect(fee.get_by_text("支払い不要（免除）", exact=True)).to_be_visible()
    expect(fee.get_by_text("12,000円")).to_have_count(0)
    assert seen[-1][1:] == (200, [CASH])
    assert not blocked, blocked
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")


def test_migrated_parent(page, base, phase, first, second):
    revoked = phase == "sibling-after-revocation"
    seen, blocked, picker = open_panel(page, base, first, None if revoked else A)
    fee = page.locator("#member22 details[data-team-fee039]:visible")

    def check(athlete, full, charged, method, due, old):
        card = fee.locator(f'[data-fee-month="{first.isoformat()}"]')
        expect(card.locator(".fee-amount-v1")).to_have_text(f"{charged:,}円")
        expect(card.get_by_text("割引前の月謝", exact=True)).to_be_visible()
        expect(card.get_by_text(f"{full:,}円", exact=True)).to_be_visible()
        expect(card.get_by_text("兄弟割", exact=True)).to_be_visible()
        expect(card.get_by_text("−1,500円", exact=True)).to_be_visible()
        expect(card.get_by_text("銀行振込" if method == "bank" else "現金手渡し", exact=True)).to_be_visible()
        if due:
            expect(card.locator("time")).to_have_attribute("datetime", due.isoformat())
        else:
            expect(card.get_by_text("期限なし", exact=True)).to_be_visible()

        upcoming = fee.locator('[data-fee-group="upcoming"]')
        if not upcoming.evaluate("(node) => node.open"):
            upcoming.locator("summary").click()
        next_card = upcoming.locator(f'[data-fee-month="{second.isoformat()}"]')
        expect(next_card.locator(".fee-amount-v1")).to_have_text(f"{full:,}円")
        expect(next_card.get_by_text("兄弟割", exact=True)).to_have_count(0)
        old_card = fee.locator('[data-fee-month="2026-12-01"]')
        expect(old_card).to_have_count(1)
        expect(old_card.get_by_text("兄弟割", exact=True)).to_have_count(0)
        if old == CASH:
            expect(old_card.get_by_text("支払い不要（免除）", exact=True)).to_have_count(1)

        url, status, rows = seen[-1]
        assert "athlete_id=eq." + athlete in url and "team_id=eq." + TEAM in url, url
        wanted = [
            expected(second, full, 0, method, second-timedelta(days=1) if due else None),
            expected(first, full, 1500, method, due),
            dict(old, base_amount=10000 if old == CASH else 12500,
                 discount_amount=10000 if old == CASH else 500,
                 sibling_discount_amount=0),
        ]
        assert status == 200 and rows == sorted(wanted, key=lambda row: row["billing_month"], reverse=True), (status, rows)

    if not revoked:
        check(A, 20000, 18500, "bank", first-timedelta(days=1), BANK)
        picker.select_option(B)
    check(B, 12000, 10500, "cash", None, CASH)
    expect(fee.get_by_text("18,500円", exact=True)).to_have_count(0)
    if revoked:
        expect(picker).to_have_count(0)
        assert all("athlete_id=eq." + B in url for url, _, _ in seen), seen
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
            base = f"http://127.0.0.1:{server.server_port}"
            if len(sys.argv) == 1:
                test_parent(page, base)
            else:
                phase, first, second = sys.argv[1:]
                assert phase in ("sibling-before-revocation", "sibling-after-revocation")
                test_migrated_parent(page, base, phase, date.fromisoformat(first), date.fromisoformat(second))
        finally:
            browser.close()
            server.shutdown()
    if len(sys.argv) == 1:
        print("Mobile coach and parent panels reflect confirmed, cancelled and waived fees from local Auth + REST")
    else:
        engine = "WebKit" if os.environ.get("SAKURA_TEST_WEBKIT") == "1" else "Chromium"
        print(f"{engine} mobile parent panel uses authenticated sibling fee breakdown: {sys.argv[1]}")


if __name__ == "__main__":
    main()
