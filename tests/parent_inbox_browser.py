"""Synthetic authenticated and local demo coverage for parent-only notifications."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright
from parent_contact_fixture import attach, open_home
from training_planner_browser import ROOT, TrainingApi, login


class InboxApi(TrainingApi):
    def __init__(self, role):
        super().__init__()
        self.role = role
        self.fail_reads = False
        self.empty = False
        self.posts = []
        self.read = set()
        self.lose = True

    def respond(self, route):
        url = urlsplit(route.request.url)
        if url.path == "/rest/v1/notifications":
            q = parse_qs(url.query)
            assert route.request.method == "GET" and q["limit"] == ["50"]
            assert q["user_id"][0].startswith("eq.")
            assert route.request.headers["authorization"] == "Bearer fixture-token"
            if self.fail_reads:
                route.fulfill(status=503, json={"message": "fixture-only-server-error"})
            else:
                route.fulfill(json=[] if self.empty else [
                    dict(id=rid, title=title, body="架空の内容。", teams={"name": "見本クラブ"},
                         created_at="2026-12-20T15:05:00Z",
                         read_at="2026-12-20T16:00:00Z" if rid in self.read else None)
                    for rid, title in [("first", "振替申請が承認されました"), ("second", "予定が更新されました")]
                ])
        elif url.path == "/rest/v1/rpc/mark_notification_read":
            assert route.request.method == "POST" and self.role == "parent"
            rid = route.request.post_data_json["p_notification_id"]
            self.posts.append(rid)
            self.read.add(rid)
            if self.lose:
                self.lose = False
                route.fulfill(status=503, json={"message": "fixture lost acknowledgement"})
            else:
                route.fulfill(json=True)
        else:
            super().respond(route)


def check_app(browser, base, role):
    page = browser.new_page(viewport={"width": 320, "height": 772}, has_touch=True, is_mobile=True,
                            timezone_id="Pacific/Honolulu", service_workers="block")
    api = InboxApi(role)
    attach(page, base, api)
    open_home(page, base)
    page.locator("#contactTab49").click()
    detail = page.locator("#notices48")
    if role != "parent":
        expect(detail.locator("summary")).to_contain_text("お知らせ")
        expect(detail.get_by_role("button", name="更新", exact=True)).to_be_visible()
        expect(detail.locator("article")).to_have_count(0)
        page.close()
        return
    expect(detail.locator("summary")).to_contain_text("あなた宛ての通知")
    expect(detail.locator("summary")).to_contain_text("未読 2件")
    row = detail.locator("article").filter(has_text="振替申請が承認されました")
    expect(row.locator("time")).to_have_text("2026年12月21日 00:05")
    mark = row.get_by_role("button", name="既読にする：振替申請が承認されました")
    assert mark.evaluate("el=>el.getBoundingClientRect().height") >= 44
    mark.click()
    uncertain = row.get_by_role("status")
    expect(uncertain).to_contain_text("既読にできたか確認できません。")
    expect(uncertain).to_be_focused()
    expect(mark).to_be_disabled()
    assert api.posts == ["first"]
    refresh = detail.get_by_role("button", name="通知を読み直す")
    refresh.click()
    expect(row.get_by_text("既読", exact=True)).to_be_visible()
    expect(detail.locator("summary")).to_contain_text("未読 1件")
    assert api.posts == ["first"]
    unread_only = detail.get_by_role("checkbox", name="未読だけ表示")
    expect(unread_only).not_to_be_checked()
    assert unread_only.locator("..").evaluate("el=>el.getBoundingClientRect().height") >= 44
    unread_only.check()
    expect(row).to_be_hidden()
    refresh.click()
    expect(unread_only).to_be_checked()
    expect(row).to_be_hidden()
    assert api.posts == ["first"]
    page.get_by_role("button", name="既読にする：予定が更新されました").click()
    expect(unread_only).to_be_focused()
    expect(detail.get_by_text("表示中の通知に未読はありません。", exact=False)).to_be_visible()
    assert detail.locator("article:visible").count() == 0 and api.posts == ["first", "second"]
    unread_only.uncheck()
    second = detail.locator("article").filter(has_text="予定が更新されました")
    expect(second.get_by_text("既読", exact=True)).to_be_visible()
    expect(unread_only).to_be_focused()
    assert api.posts == ["first", "second"]
    unread_only.check()
    api.fail_reads = True
    refresh.click()
    expect(detail.get_by_text("通知を読み込めませんでした。", exact=False)).to_be_visible()
    expect(detail.get_by_text("fixture-only-server-error", exact=False)).to_have_count(0)
    api.fail_reads = False
    refresh.click()
    expect(unread_only).to_be_checked()
    assert detail.locator("article:visible").count() == 0
    api.empty = True
    refresh.click()
    expect(detail.get_by_text("あなた宛ての通知はまだありません。", exact=False)).to_be_visible()
    expect(detail.locator("article")).to_have_count(0)
    page.locator("#manageTab45").click()
    page.get_by_role("button", name="ログアウト", exact=True).click()
    expect(detail.locator("article")).to_have_count(0)
    api.empty = False
    login(page)
    expect(page.get_by_role("heading", name="よく使うメニュー")).to_be_visible()
    page.locator("#contactTab49").click()
    expect(unread_only).not_to_be_checked()
    expect(detail.locator("article:visible")).to_have_count(2)
    assert api.posts == ["first", "second"]
    page.close()


def check_demo(browser, base, suffix=".html"):
    page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                            is_mobile=True, service_workers="block")
    sent = []
    page.on("request", lambda r: sent.append((r.method, r.url)))
    page.goto(base + "/demo-parent-inbox-v1" + suffix)
    page.add_style_tag(content="html { font-size: 125%; }")
    page.get_by_role("button", name="チームからの連絡を開く").click()
    page.get_by_role("button", name="既読のあと通信が切れた場合を試す").click()
    page.get_by_role("button", name="既読にする：振替申請が承認されました").click()
    expect(page.get_by_text("既読にできたか確認できません。", exact=False)).to_be_visible()
    page.get_by_role("button", name="通知を読み直す").click()
    unread_only = page.get_by_role("checkbox", name="未読だけ表示")
    unread_only.check()
    expect(page.get_by_text("表示中の通知に未読はありません。", exact=False)).to_be_visible()
    assert page.locator("article:visible").count() == 0
    unread_only.uncheck()
    expect(page.locator("article:visible")).to_have_count(2)
    expect(page.get_by_role("heading", name="チームからのお知らせ")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    assert all(method == "GET" and url.startswith(base + "/") for method, url in sent)
    page.close()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            for case, args in [(check_app, ("parent",)), (check_app, ("athlete",)), (check_demo, ())]:
                with (pw.webkit.launch() if os.getenv("SAKURA_TEST_WEBKIT") == "1" else
                      pw.chromium.launch(executable_path=os.getenv("SAKURA_TEST_CHROMIUM"))) as browser:
                    case(browser, base, *args)
        finally:
            server.shutdown()
    print("PASS parent inbox dates, lost response, refresh without resent write, separate announcement, athlete unchanged, enlarged demo")
