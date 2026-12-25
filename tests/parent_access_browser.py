"""Verify guardian invitation guidance without touching real accounts or data."""
import os
import sys
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from training_planner_browser import INVITE_CODE, ROOT, login
from diary_calendar_browser import DiaryCalendarAPI


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT
        base = "https://sakura-one-beta.sproutingchicory65.chatgpt.site" if "beta" in str(root) else "https://example.invalid"
        try:
            with sync_playwright() as pw:
                webkit = os.environ.get("SAKURA_TEST_WEBKIT") == "1"
                browser = pw.webkit.launch() if webkit else pw.chromium.launch(
                    executable_path=os.environ.get("SAKURA_TEST_CHROMIUM")
                )
                for state in ("unlinked", "linked", "siblings", "withdrawn", "link lookup failed", "module unavailable", "athlete", "no membership"):
                    api = DiaryCalendarAPI("parent")
                    api.role = "athlete" if state == "athlete" else "parent"
                    api.linked_sibling = state == "siblings"
                    if state == "withdrawn":
                        api.athletes["fixture-team"][0]["status"] = "withdrawn"
                    del api.athletes["fixture-other-team"]
                    page = browser.new_page(viewport={"width": 320, "height": 812}, is_mobile=True, has_touch=True, service_workers="block")
                    page.set_default_timeout(10000)
                    calls = []
                    linked = state in ("linked", "siblings", "withdrawn", "athlete")
                    submitted_codes = []

                    def guard(route):
                        nonlocal linked
                        url = urlsplit(route.request.url)
                        if f"{url.scheme}://{url.netloc}" == base and url.path == "/parent-access-v1.mjs" and state == "module unavailable":
                            route.fulfill(status=503, body="")
                        elif url.path == "/rest/v1/staff_permissions_040" and state == "no membership":
                            route.fulfill(json=[])
                        elif url.path == "/rest/v1/team_members" and state == "no membership":
                            route.fulfill(json=[])
                        elif url.path == "/rest/v1/parent_links" and not linked:
                            if state == "link lookup failed":
                                route.fulfill(status=503, json={})
                            else:
                                route.fulfill(json=[])
                        elif url.path == "/rest/v1/rpc/former_athlete_archive_v1":
                            assert route.request.method == "POST" and route.request.post_data_json.get("p_kind") == "profiles"
                            route.fulfill(json=[])
                        elif url.path == "/rest/v1/rpc/accept_invite":
                            assert route.request.method == "POST" and state in ("unlinked", "module unavailable")
                            code = route.request.post_data_json["p_code"]
                            submitted_codes.append(code)
                            if code == INVITE_CODE:
                                linked = True
                                route.fulfill(status=204)
                            else:
                                route.fulfill(status=400, json={"code": "P0001"})
                        elif url.hostname and url.hostname.endswith(".supabase.co") and url.path.startswith(("/auth/v1/", "/rest/v1/")):
                            calls.append((route.request.method, url.path))
                            api.respond(route)
                        elif f"{url.scheme}://{url.netloc}" == base:
                            f = root / (url.path.lstrip("/") or "index.html")
                            if f.is_file() and f.parent == root:
                                route.fulfill(path=f, content_type="text/javascript" if f.suffix == ".mjs" else None)
                            else: route.abort()
                        else: route.abort()

                    page.route("**/*", guard)
                    page.goto(base)
                    if state == "link lookup failed":
                        page.locator("#email20").fill("test@example.invalid")
                        page.locator("#password20").fill("fixture-password")
                        page.locator("#login20 button[type=submit]").click()
                        expect(page.locator("#status20")).to_contain_text("接続できませんでした", timeout=7000)
                        expect(page.locator("[data-parent-access-v1]")).to_have_count(0)
                    else:
                        login(page)
                        home = page.locator("#familyQuickV1")
                        if state in ("linked", "siblings"):
                            expect(home.get_by_role("button", name="お子さんの練習日誌")).to_be_visible()
                            expect(home.locator("[data-parent-access-v1]")).to_have_count(0)
                            page.get_by_role("button", name="記録", exact=True).click()
                            expect(page.locator("[data-parent-athlete]")).to_be_visible()
                            expect(page.locator("[data-parent-access-v1]")).to_have_count(0)
                            if state == "siblings":
                                picker = page.locator('[data-child-team="fixture-team"]')
                                expect(picker.locator("option")).to_have_count(2)
                                picker.select_option("sibling")
                                expect(page.locator("[data-parent-athlete]")).to_contain_text("架空のとても長い")
                        elif state in ("athlete", "no membership"):
                            expect(page.locator("#status20")).to_contain_text("ログイン・所属情報取得成功")
                            if state == "athlete":
                                expect(home.get_by_role("button", name="練習日誌")).to_be_visible()
                            else:
                                expect(page.locator("#code22")).to_be_visible()
                            expect(page.locator("[data-parent-access-v1]")).to_have_count(0)
                        else:
                            expect(home).to_contain_text("表示できるお子さんがいません")
                            expect(page.locator("[data-parent-athlete]")).to_have_count(0)
                            expect(home.get_by_role("button", name="お子さんの練習日誌")).to_have_count(0)
                            tab = page.get_by_role("button", name="記録", exact=True)
                            tab.click()
                            expect(page.locator("#member22").get_by_role("button", name="招待コードの入力へ")).to_be_visible()
                            page.get_by_role("button", name="ホーム", exact=True).click()
                            page.evaluate("document.documentElement.style.fontSize='125%'")
                            action = home.get_by_role("button", name="招待コードの入力へ")
                            expect(home.get_by_role("heading", name="表示できるお子さんがいません")).to_be_visible()
                            expect(action).to_be_visible()
                            rect = action.bounding_box()
                            assert rect and rect["height"] >= 44
                            assert rect["x"] >= 0 and rect["x"] + rect["width"] <= 320
                            action.click()
                            field = page.get_by_role("textbox", name="招待コード")
                            expect(field).to_be_focused()
                            expect(page.get_by_role("button", name="その他")).to_have_attribute("aria-pressed", "true")
                            assert not submitted_codes
                            assert not any(method == "POST" and path.endswith("/accept_invite") for method, path in calls)
                            submit = page.locator("#join22").get_by_role("button", name="参加する")
                            if state == "withdrawn":
                                assert not submitted_codes
                                page.locator("#logout20").click()
                                expect(page.locator("#account20")).to_be_hidden()
                                page.close()
                                continue
                            invalid = "00000000-0000-0000-0000-000000000000"
                            field.fill(invalid)
                            submit.click()
                            expect(page.locator("#joinStatus22")).to_contain_text("参加を確認できませんでした")
                            expect(field).to_have_value(invalid)
                            assert submitted_codes == [invalid] and not linked
                            expect(page.locator("[data-parent-athlete]")).to_have_count(0)
                            field.fill(INVITE_CODE)
                            expect(submit).to_be_enabled()
                            submit.click()
                            expect(submit).to_be_enabled()
                            expect(field).to_have_value("")
                            page.get_by_role("button", name="ホーム", exact=True).click()
                            expect(home.get_by_role("button", name="お子さんの練習日誌")).to_be_visible()
                            expect(home.locator("[data-parent-access-v1]")).to_have_count(0)
                            page.get_by_role("button", name="記録", exact=True).click()
                            expect(page.locator("[data-parent-athlete]")).to_be_visible()
                            expect(page.locator("[data-parent-access-v1]")).to_have_count(0)
                            assert submitted_codes == [invalid, INVITE_CODE]
                            assert [path for method, path in calls if method == "POST" and path.endswith("/accept_invite")] == []
                    if state != "link lookup failed":
                        if not page.locator("#logout20").is_visible():
                            page.get_by_role("button", name="その他").click()
                        page.locator("#logout20").click()
                        expect(page.locator("#account20")).to_be_hidden()
                        expect(page.locator("#member22 [data-parent-access-v1]")).to_have_count(0)
                    page.close()
                demo = browser.new_page(viewport={"width": 320, "height": 812}, service_workers="block")
                def demo_route(route):
                    u = urlsplit(route.request.url)
                    f = root / u.path.lstrip("/")
                    if route.request.method == "GET" and f"{u.scheme}://{u.netloc}" == base and f.is_file() and f.parent == root:
                        route.fulfill(path=f, content_type="text/javascript" if f.suffix == ".mjs" else None)
                    else: route.abort()
                demo.route("**/*", demo_route)
                demo.goto(base + "/demo-parent-access-v1.html")
                demo.evaluate("document.documentElement.style.fontSize='125%'")
                assert demo.evaluate("document.documentElement.scrollWidth === innerWidth")
                demo.get_by_role("button", name="招待コードの入力へ").click()
                expect(demo.get_by_role("textbox", name="招待コード")).to_be_focused()
                assert demo.evaluate("document.documentElement.scrollWidth === innerWidth")
        finally:
            server.shutdown()
    print("Guardian invitation guidance checks passed.")


if __name__ == "__main__":
    main()
