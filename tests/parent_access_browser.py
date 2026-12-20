"""Verify guardian invitation guidance without touching real accounts or data."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from training_planner_browser import ROOT, TrainingApi, login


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
                for state in ("unlinked", "linked", "link lookup failed"):
                    api = TrainingApi()
                    api.role = "parent"
                    del api.athletes["fixture-other-team"]
                    page = browser.new_page(viewport={"width": 320, "height": 812}, service_workers="block")
                    calls = []

                    def guard(route):
                        url = urlsplit(route.request.url)
                        if f"{url.scheme}://{url.netloc}" != base:
                            route.abort()
                        elif url.path == "/rest/v1/parent_links" and state != "linked":
                            route.fulfill(status=503, json={}) if state == "link lookup failed" else route.fulfill(json=[])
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
                        page.get_by_role("button", name="記録", exact=True).click()
                        if state == "linked":
                            expect(page.locator("[data-parent-athlete]")).to_be_visible()
                            expect(page.locator("[data-parent-access-v1]")).to_have_count(0)
                        else:
                            expect(page.get_by_text("表示できるお子さんがいません", exact=True)).to_be_visible()
                            expect(page.locator("[data-parent-athlete]")).to_have_count(0)
                            action = page.get_by_role("button", name="招待コードの入力へ")
                            assert action.bounding_box()["height"] >= 44
                            action.click()
                            expect(page.get_by_role("textbox", name="招待コード")).to_be_focused()
                            expect(page.get_by_role("button", name="その他")).to_have_attribute("aria-pressed", "true")
                            assert not any(method == "POST" and path.startswith("/rest/v1/") for method, path in calls)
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
