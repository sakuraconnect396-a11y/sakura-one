"""Exercise the parent diary month filter and retry through the existing app."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from threading import Thread
from playwright.sync_api import expect, sync_playwright
from parent_fees_browser import attach, open_home
from training_planner_browser import ROOT, TrainingApi


def check_view(page, base):
    api = TrainingApi()
    api.role = "parent"
    api.linked_sibling = True
    api.diary_read_failure = True
    api.diary_rows = [
        dict(id="new-1", log_date="2026-12-18", detail="架空の12月の練習", distance_km=4.2, intensity=6),
        dict(id="old-1", log_date="2026-11-27", detail="架空の11月の練習", distance_km=0),
    ]
    attach(page, base, api)
    open_home(page, base)
    page.get_by_role("button", name="お子さんの記録").click()
    diary = page.locator("#member22 .family-diary-v1")
    diary.locator(":scope > summary").click()
    expect(diary.get_by_role("status").first).to_contain_text("練習日誌を読み込めませんでした。")
    retry = diary.get_by_role("button", name="日誌をもう一度読み込む")
    assert retry.bounding_box()["height"] >= 44
    retry.click()
    picker = diary.get_by_label("表示する月")
    expect(picker).to_be_visible()
    assert picker.bounding_box()["height"] >= 44
    expect(diary.get_by_text("新しい順に2件を表示（最大30件）")).to_be_visible()
    expect(diary.get_by_text("練習の強さ・天気など")).to_be_visible()
    picker.select_option("2026-11")
    expect(diary.get_by_text("1件を表示（直近30件の中から）")).to_be_visible()
    expect(diary.get_by_text("架空の11月の練習")).to_be_visible()
    expect(diary.get_by_text("実走距離 0 km")).to_be_visible()
    expect(diary.get_by_text("架空の12月の練習")).to_be_hidden()
    expect(diary.get_by_role("button", name="編集", exact=True)).to_have_count(0)
    picker.select_option("")
    expect(diary.get_by_text("架空の12月の練習")).to_be_visible()
    picker.select_option("2026-11")
    child = page.get_by_label("表示するお子さん")
    child.select_option("sibling")
    diary.locator(":scope > summary").click()
    expect(diary.get_by_text("きょうだい専用の日誌")).to_be_visible()
    expect(picker).to_be_hidden()
    expect(diary.get_by_text("架空の11月の練習")).to_have_count(0)
    child.select_option("a")
    diary.locator(":scope > summary").click()
    expect(picker).to_have_value("")
    expect(diary.get_by_text("架空の12月の練習")).to_be_visible()
    page.locator("#logout20").click()
    expect(page.get_by_text("架空の12月の練習")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def check_demo(page, base):
    def route_fixture(route):
        if route.request.url.startswith(base + "/"):
            route.continue_()
        else:
            route.abort()
            raise AssertionError("The demo made an external request")
    page.route("**/*", route_fixture)
    page.goto(base + "/demo-family-mobile-v1.html")
    page.add_style_tag(content="html {font-size:125%}")
    page.get_by_role("button", name="保護者画面").click()
    page.get_by_role("button", name="お子さんの記録").click()
    picker = page.get_by_label("表示する月")
    picker.select_option("11")
    expect(page.get_by_text("坂道でフォーム練習。")).to_be_visible()
    expect(page.get_by_text("ジョグと流し2本。")).to_be_hidden()
    page.get_by_label("日誌を見るお子さん").select_option(label="架空 そうた")
    expect(picker).to_be_hidden()
    expect(page.get_by_text("室内でフォームと補強。")).to_be_visible()
    expect(page.get_by_text("坂道でフォーム練習。")).to_be_hidden()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    with sync_playwright() as p:
        for test, width in [(check_view, 320), (check_demo, 390)]:
            binary = os.getenv("SAKURA_TEST_CHROMIUM")
            launcher = p.webkit if os.getenv("SAKURA_TEST_WEBKIT") else p.chromium
            browser = launcher.launch(**({"executable_path": binary} if binary else {}))
            try:
                page = browser.new_page(viewport={"width": width, "height": 820}, is_mobile=True,
                                        has_touch=True, service_workers="block")
                page.set_default_timeout(7500)
                test(page, base)
                print(test.__name__, "PASS")
            finally:
                browser.close()
    server.shutdown()
