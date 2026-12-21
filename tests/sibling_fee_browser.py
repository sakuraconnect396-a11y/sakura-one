"""Exercise the fictional settings and preview without storing or sending anything."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import expect, sync_playwright


def check(browser, base):
    page = browser.new_page(viewport={"width": 320, "height": 760}, is_mobile=True, has_touch=True)
    seen, errors = [], []
    page.on("request", lambda req: seen.append((req.method, req.url)))
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(base + "/demo-sibling-fees-v1.html")
    page.evaluate("document.documentElement.style.fontSize='125%'")
    toggle = page.get_by_role("checkbox", name="このチームで兄弟割を使う")
    first = page.get_by_label("1人目のコース")
    second = page.get_by_label("2人目のコース")
    team = page.get_by_label("チーム", exact=True)
    expect(toggle).not_to_be_checked()
    expect(page.get_by_label("フリー × フリー", exact=True)).to_be_disabled()

    def total(value):
        expect(page.locator(".total dd")).to_have_text(value)
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")

    total("40,000円")
    toggle.check()
    total("36,000円")
    second.select_option("weekly")
    total("29,000円")
    first.select_option("weekly")
    total("22,000円")
    value = page.get_by_label("週1 × 週1", exact=True)
    value.fill("2500")
    total("21,500円")
    value.fill("30000")
    expect(page.get_by_text("割引額が2人分の月謝を超えています。")).to_be_visible()
    value.fill("")
    expect(page.get_by_text("割引額は0円以上の整数で入力してください。")).to_be_visible()
    value.fill("2500")
    team.select_option("sample-b")
    expect(toggle).not_to_be_checked()
    total("24,000円")
    toggle.check()
    total("24,000円")
    team.select_option("sample-a")
    expect(toggle).to_be_checked()
    total("21,500円")
    page.reload()
    expect(toggle).not_to_be_checked()
    assert page.evaluate("!localStorage.length && !sessionStorage.length")
    assert seen and all(method == "GET" and url.startswith(base+"/") for method,url in seen)
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1",0), partial(SimpleHTTPRequestHandler,directory=root)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            browser = pw.webkit.launch() if os.environ.get("SAKURA_TEST_WEBKIT") == "1" else pw.chromium.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM"))
            try:
                check(browser,os.environ.get("SAKURA_SIBLING_PREVIEW") or f"http://127.0.0.1:{server.server_port}")
            finally:
                browser.close()
        finally:
            server.shutdown()
    print("PASS: small-screen sibling fee preview, team switching, invalid amounts, no writes")
