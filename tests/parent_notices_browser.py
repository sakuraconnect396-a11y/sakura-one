"""Check guardian announcements through the login screen and fictional preview."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from threading import Thread
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import expect, sync_playwright
from parent_contact_fixture import attach, open_home
from training_planner_browser import ROOT, TrainingApi


class NoticesApi(TrainingApi):
    def __init__(self, role="parent"):
        super().__init__()
        self.role = role
        self.fail = True
        self.held = []
        self.hold = False
        self.paginate = False
        self.poll_reads = 0

    def respond(self, route):
        url = urlsplit(route.request.url)
        if url.path == "/rest/v1/notifications" and self.role == "parent":
            assert route.request.method == "GET"
            route.fulfill(json=[
                dict(id=f"notice-{i:02}", user_id="fixture-user", title=f"架空の個別通知 {i}", body="集合時間のお知らせです。",
                     read_at="2026-12-19T15:20:00Z", created_at="2026-12-19T15:20:00Z")
                for i in range(49,-1,-1)
            ])
        elif url.path == "/rest/v1/team_notes_052":
            q = parse_qs(url.query)
            if q.get("select")==["audience"]:return route.fulfill(status=400,json={"code":"42703"})
            assert route.request.method == "GET"
            assert q["team_id"] == ["eq.fixture-team"] and q["archived"] == ["eq.false"]
            assert route.request.headers["authorization"] == "Bearer fixture-token"
            if self.fail:
                self.fail = False
                route.fulfill(status=503, json={})
            elif self.hold:
                self.held.append(route)
            else:
                row = dict(id="fixture",team_id="fixture-team",archived=False, pinned=True, title="集合場所が変わります",
                           updated_at="2026-12-19T15:20:00Z", revision=1,
                           body="正門前で集合。" + "LongUnbrokenText" * 24)
                if self.paginate and "or" in q:
                    assert "id.lt.fixture-01" in q["or"][0]
                    route.fulfill(json=[dict(row, id="fixture-00", title="51件目のお知らせ", pinned=True)])
                elif self.paginate:
                    route.fulfill(json=[dict(row, id=f"fixture-{i:02}", title="51件目のお知らせ" if i==0 else f"お知らせ {i + 1}") for i in range(50,-1,-1)])
                else:
                    route.fulfill(json=[row])
        elif url.path == "/rest/v1/rpc/team_poll_list_052":
            self.poll_reads += 1
            route.fulfill(json=[])
        else:
            super().respond(route)


def verify_no_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def verify_guardian(page, base):
    api = NoticesApi()
    attach(page, base, api)
    open_home(page, base)
    page.locator("#familyQuickV1 button").filter(has_text="チームからの連絡").click()
    notes = page.locator("#teamNotes052")
    title = notes.get_by_role("heading", name="チームからのお知らせ")
    expect(title).to_be_visible()
    jump = page.get_by_role("button", name="チームのお知らせへ", exact=True)
    assert jump.bounding_box()["height"] >= 44
    expect(page.locator("#noticeList48 article")).to_have_count(50)
    expect(title).not_to_be_in_viewport()
    jump.click()
    expect(title).to_be_focused()
    expect(title).to_be_in_viewport()
    expect(notes.get_by_role("status").first).to_contain_text("お知らせを読み込めませんでした。")
    retry = notes.get_by_role("button", name="お知らせをもう一度読み込む")
    assert retry.bounding_box()["height"] >= 44
    retry.click()
    expect(notes.get_by_role("heading", name="集合場所が変わります")).to_be_visible()
    expect(notes.get_by_text("上に固定されたお知らせ")).to_be_visible()
    expect(notes.locator("time")).to_have_text("2026年12月20日")
    refresh = notes.get_by_role("button", name="お知らせを更新する")
    expect(refresh).to_be_focused()
    expect(notes.get_by_text("お知らせを更新しました。")).to_be_visible()
    disclosure = notes.get_by_label("本文を読む：集合場所が変わります", exact=True)
    assert disclosure.bounding_box()["height"] >= 44
    full = notes.locator("article details > p")
    expect(full).to_be_hidden()
    expect(notes.get_by_text("正門前で集合。", exact=False).first).to_be_visible()
    disclosure.focus()
    disclosure.press("Enter")
    close = notes.get_by_label("本文を閉じる：集合場所が変わります", exact=True)
    expect(close).to_be_focused()
    expect(full).to_have_text("正門前で集合。" + "LongUnbrokenText" * 24)
    expect(full).to_be_visible()
    verify_no_overflow(page)
    close.click()
    expect(full).to_be_hidden()
    assert api.poll_reads == 1
    api.paginate = True
    refresh.click()
    more = notes.get_by_role("button", name="さらにお知らせを見る")
    more.focus()
    more.press("Enter")
    expect(notes.get_by_role("heading", name="51件目のお知らせ")).to_be_focused()
    assert notes.locator("article").count() == 51
    expect(notes.get_by_text("新しいノートを書く")).to_have_count(0)
    verify_no_overflow(page)
    api.hold = True
    with page.expect_request("**/team_notes_052?*"):
        refresh.click()
    expect(notes.get_by_text("集合場所が変わります")).to_have_count(0)
    assert len(api.held) == 1
    page.locator("#homeTab45").click()
    expect(jump).to_be_hidden()
    api.held[0].fulfill(json=[dict(id="old", title="古いお知らせ", body="見えてはいけない")])
    expect(notes.get_by_text("古いお知らせ")).to_have_count(0)


def verify_athlete(page, base):
    api = NoticesApi(role="athlete")
    attach(page, base, api)
    open_home(page, base)
    page.locator("#familyQuickV1 button").filter(has_text="チームからの連絡").click()
    notes = page.locator("#teamNotes052")
    expect(notes.get_by_role("heading", name="チームノート")).to_be_visible()
    expect(page.get_by_role("button", name="チームのお知らせへ", exact=True)).to_have_count(0)
    expect(notes.get_by_text("チームノートを取得できません。", exact=False)).to_be_visible()
    notes.get_by_role("button", name="ノートを更新").click()
    expect(notes.get_by_role("heading", name="集合場所が変わります")).to_be_visible()
    expect(notes.get_by_role("heading", name="チームからのお知らせ")).to_have_count(0)
    expect(notes.get_by_label("本文を読む：集合場所が変わります", exact=True)).to_be_visible()
    expect(notes.get_by_text("正門前で集合。", exact=False).first).to_be_visible()


def verify_demo(page, base):
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
    page.goto(base + "/demo-parent-notices-v1.html")
    page.add_style_tag(content="html{font-size:125%}")
    page.get_by_role("button", name="チームからの連絡を開く").click()
    topic = page.get_by_role("heading", name="チームからのお知らせ")
    page.get_by_role("button", name="チームのお知らせへ", exact=True).click()
    expect(topic).to_be_focused()
    expect(topic).to_be_in_viewport()
    expect(page.get_by_role("heading", name="集合場所が変わります")).to_be_visible()
    verify_no_overflow(page)
    more = page.get_by_label("本文を読む：集合場所が変わります", exact=True)
    more.click()
    expect(page.get_by_text("自転車は正門右側の駐輪場", exact=False)).to_be_visible()
    expect(page.get_by_text("飲み物とタオルをお持ちください。")).to_be_visible()
    expect(page.get_by_label("本文を読む：練習の持ち物", exact=True)).to_have_count(0)
    verify_no_overflow(page)
    team = page.get_by_label("表示するチーム")
    team.select_option("b")
    expect(team).to_be_focused()
    expect(page.get_by_text("コーチからのお知らせはまだありません。")).to_be_visible()
    expect(page.get_by_role("heading", name="集合場所が変わります")).to_have_count(0)
    team.select_option("a")
    expect(more).to_be_visible()
    expect(page.get_by_text("自転車は正門右側の駐輪場", exact=False)).to_be_hidden()
    page.get_by_role("button", name="読み込みエラーを試す").click()
    expect(page.get_by_role("heading", name="集合場所が変わります")).to_have_count(0)
    page.get_by_role("button", name="お知らせをもう一度読み込む").click()
    expect(page.get_by_role("heading", name="集合場所が変わります")).to_be_visible()
    verify_no_overflow(page)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT))
    Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:" + str(server.server_port)
    with sync_playwright() as p:
        for test, width in [(verify_guardian, 320), (verify_athlete, 390), (verify_demo, 390)]:
            launcher = p.webkit if os.getenv("SAKURA_TEST_WEBKIT") else p.chromium
            binary = os.getenv("SAKURA_TEST_CHROMIUM")
            browser = launcher.launch(**({"executable_path": binary} if binary else {}))
            try:
                page = browser.new_page(viewport={"width": width, "height": 820}, is_mobile=True,
                                        has_touch=True, timezone_id="Pacific/Honolulu", service_workers="block")
                page.set_default_timeout(6500)
                test(page, base)
                print(test.__name__, "PASS")
            finally:
                browser.close()
    server.shutdown()
