"""Verify guardian invitation guidance without touching real accounts or data."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from training_planner_browser import INVITE_CODE, ROOT, TrainingApi, login


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as pw:
                webkit = os.environ.get("SAKURA_TEST_WEBKIT") == "1"
                browser = pw.webkit.launch() if webkit else pw.chromium.launch(
                    executable_path=os.environ.get("SAKURA_TEST_CHROMIUM")
                )
                for state in ("unlinked", "linked", "link lookup failed", "module unavailable"):
                    api = TrainingApi()
                    api.role = "parent"
                    del api.athletes["fixture-other-team"]
                    page = browser.new_page(viewport={"width": 320, "height": 812}, service_workers="block")
                    calls = []
                    linked = state == "linked"
                    submitted_codes = []

                    def guard(route):
                        nonlocal linked
                        url = urlsplit(route.request.url)
                        if f"{url.scheme}://{url.netloc}" != base:
                            route.abort()
                        elif url.path == "/parent-access-v1.mjs" and state == "module unavailable":
                            route.fulfill(status=503, body="")
                        elif url.path == "/rest/v1/parent_links" and not linked:
                            if state == "link lookup failed":
                                route.fulfill(status=503, json={})
                            else:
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
                        elif url.path.startswith(("/auth/v1/", "/rest/v1/")):
                            calls.append((route.request.method, url.path))
                            api.respond(route)
                        else:
                            route.continue_()

                    page.route("**/*", guard)
                    page.add_init_script("""const send = window.fetch.bind(window);
                        window.fetch = (input, options) => {
                          const url = new URL(input instanceof Request ? input.url : input, location.href);
                          return send(url.hostname.endsWith('.supabase.co') ?
                            location.origin + url.pathname + url.search : input, options);
                        };""")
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
                        if state == "linked":
                            expect(home.get_by_role("button", name="お子さんの練習日誌")).to_be_visible()
                            expect(home.locator("[data-parent-access-v1]")).to_have_count(0)
                            page.get_by_role("button", name="記録", exact=True).click()
                            expect(page.locator("[data-parent-athlete]")).to_be_visible()
                            expect(page.locator("[data-parent-access-v1]")).to_have_count(0)
                        else:
                            expect(home).to_contain_text("表示できるお子さんがいません")
                            expect(page.locator("[data-parent-athlete]")).to_have_count(0)
                            expect(home.get_by_role("button", name="お子さんの練習日誌")).to_have_count(0)
                            tab = page.get_by_role("button", name="記録", exact=True)
                            tab.click()
                            expect(page.locator("#member22").get_by_role("button", name="招待コードの入力へ")).to_be_visible()
                            page.get_by_role("button", name="ホーム").click()
                            page.evaluate("document.documentElement.style.fontSize='125%'")
                            action = home.get_by_role("button", name="招待コードの入力へ")
                            if state != "module unavailable":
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
                            assert not any(method == "POST" and path.startswith("/rest/v1/") for method, path in calls)
                            submit = page.locator("#join22").get_by_role("button", name="参加する")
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
                            page.get_by_role("button", name="ホーム").click()
                            expect(home.get_by_role("button", name="お子さんの練習日誌")).to_be_visible()
                            expect(home.locator("[data-parent-access-v1]")).to_have_count(0)
                            page.get_by_role("button", name="記録", exact=True).click()
                            expect(page.locator("[data-parent-athlete]")).to_be_visible()
                            expect(page.locator("[data-parent-access-v1]")).to_have_count(0)
                            assert submitted_codes == [invalid, INVITE_CODE]
                            assert [path for method, path in calls if method == "POST"] == ["/auth/v1/token"]
                    page.close()
                demo = browser.new_page(viewport={"width": 320, "height": 812}, service_workers="block")
                demo.route("**/*", lambda route: route.continue_() if route.request.method == "GET" and
                           route.request.url.startswith(base + "/") else route.abort())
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
