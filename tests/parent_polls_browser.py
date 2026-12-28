"""Check the actual parent poll panel via the login UI with fictional Auth/REST."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from threading import Thread
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import expect, sync_playwright
from parent_contact_fixture import attach, open_home
from training_planner_browser import ROOT, TrainingApi


class PollApi(TrainingApi):
    def __init__(self, role="parent"):
        super().__init__()
        self.role = role
        self.choices = []
        self.posts = 0
        self.fail_once = True
        self.access_denied = False
        self.fail_next_read = False

    def respond(self, route):
        request = route.request
        path = urlsplit(request.url).path
        if path == "/rest/v1/team_notes_052":
            if parse_qs(urlsplit(request.url).query).get("select")==["audience"]:return route.fulfill(status=400,json={"code":"42703"})
            route.fulfill(json=[])
        elif path == "/rest/v1/rpc/team_poll_list_052":
            assert request.post_data_json == {"p_team": "fixture-team"}
            if self.access_denied:
                route.fulfill(status=403, json={"code": "42501"})
                return
            if self.fail_next_read:
                self.fail_next_read = False
                route.fulfill(status=503, json={})
                return
            route.fulfill(json=[
                dict(id="next", createdAt="2026-12-20T00:00:00Z", title="希望の曜日", deadline="2026-12-23T15:00:00Z",
                     closed=False, multiple=False, myChoices=self.choices, options=["土曜日", "日曜日"]),
                dict(id="old", createdAt="2026-12-18T00:00:00Z", title="前回の投票", deadline="2026-12-18T15:00:00Z", closed=True,
                     multiple=False, myChoices=[1], options=["午前", "午後"], totals=None),
            ])
        elif path == "/rest/v1/rpc/team_poll_vote_052":
            assert request.headers["authorization"] == "Bearer fixture-token"
            assert request.post_data_json["p_team"] == "fixture-team"
            assert request.post_data_json["p_poll"] == "next"
            self.choices = request.post_data_json["p_choices"]
            self.posts += 1
            if self.fail_once:
                self.fail_once = False
                route.fulfill(status=503, json={})
            else:
                route.fulfill(json=True)
        else:
            super().respond(route)


def open_polls(page, base, api):
    attach(page, base, api)
    open_home(page, base)
    page.locator("#familyQuickV1 button").filter(has_text="チームからの連絡").click()
    return page.locator("#teamPolls052")


def check_parent(page, base):
    api = PollApi()
    polls = open_polls(page, base, api)
    current = polls.locator("article").filter(has_text="希望の曜日")
    closed = polls.locator("article").filter(has_text="前回の投票")
    expect(current.get_by_text("まだ回答していません")).to_be_visible()
    expect(current.get_by_text("回答期限：2026年12月23日", exact=False)).to_be_visible()
    expect(closed.get_by_text("締め切りました")).to_be_visible()
    expect(closed.get_by_text("回答が3人未満のため、結果は表示されません。")).to_be_visible()
    expect(closed.get_by_role("button")).to_have_count(0)
    label = current.locator("label", has_text="日曜日")
    assert label.bounding_box()["height"] >= 44
    label.click()
    expect(current.get_by_text("この選択はまだ送信されていません。")).to_be_visible()
    current.get_by_role("button", name="回答を送信する").click()
    expect(current.get_by_text("回答が反映されたか確認できません。", exact=False)).to_be_visible()
    assert api.posts == 1
    send = current.get_by_role("button", name="回答を送信する")
    expect(send).to_be_disabled()
    send.evaluate("(button) => button.form.requestSubmit()")
    assert api.posts == 1
    api.fail_next_read = True
    polls.get_by_role("button", name="投票の状況を確認する").click()
    expect(polls.get_by_text("投票を読み込めませんでした。", exact=False)).to_be_visible()
    expect(polls.locator("article")).to_have_count(0)
    assert api.posts == 1
    polls.get_by_role("button", name="投票の状況を確認する").click()
    expect(current.get_by_text("送信済みの回答：日曜日")).to_be_visible()
    expect(current.get_by_role("button", name="回答の変更を送信する")).to_be_enabled()
    assert api.posts == 1
    current.get_by_text("土曜日", exact=True).click()
    expect(current.get_by_text("送信済みの回答：日曜日")).to_be_visible()
    current.get_by_role("button", name="回答の変更を送信する").click()
    expect(current.get_by_text("送信済みの回答：土曜日")).to_be_visible()
    page.once("dialog",lambda dialog: dialog.accept())
    current.get_by_role("button", name="回答を取り消す").click()
    expect(current.get_by_text("まだ回答していません")).to_be_visible()
    assert api.posts == 3
    api.access_denied = True
    polls.get_by_role("button", name="投票の状況を確認する").click()
    expect(polls.get_by_text("投票を見る権限を確認できません。", exact=False)).to_be_visible()
    expect(polls.locator("article")).to_have_count(0)
    assert api.posts == 3
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def check_athlete(page, base):
    polls = open_polls(page, base, PollApi(role="athlete"))
    expect(polls.get_by_role("heading", name="チーム投票")).to_be_visible()
    expect(polls.get_by_role("button", name="回答を送信する")).to_be_visible()
    expect(polls.get_by_text("まだ回答していません")).to_be_visible()


def check_demo(page, base):
    def route_fixture(route):
        if route.request.url.startswith(base + "/"):
            route.continue_()
        else:
            route.abort()
            raise AssertionError("Unexpected external request")
    page.route("**/*", route_fixture)
    page.goto(base + "/demo-parent-polls-v1.html")
    page.add_style_tag(content="html{font-size:125%}")
    page.get_by_text("土曜日", exact=True).click()
    page.get_by_role("checkbox", name="送信直後の通信切れを試す").check()
    page.get_by_role("button", name="回答を送信する").click()
    expect(page.get_by_text("回答が反映されたか確認できません。", exact=False)).to_be_visible()
    expect(page.get_by_role("button", name="回答を送信する")).to_be_disabled()
    page.get_by_role("button", name="投票の状況を確認する").click()
    expect(page.get_by_text("送信済みの回答：土曜日")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    with sync_playwright() as p:
        for test, width in [(check_parent, 320), (check_athlete, 390), (check_demo, 390)]:
            binary = os.getenv("SAKURA_TEST_CHROMIUM")
            launcher = p.webkit if os.getenv("SAKURA_TEST_WEBKIT") else p.chromium
            browser = launcher.launch(**({"executable_path": binary} if binary else {}))
            try:
                page = browser.new_page(viewport={"width": width, "height": 820}, is_mobile=True,
                                        has_touch=True, timezone_id="Pacific/Honolulu", service_workers="block")
                page.set_default_timeout(7500)
                test(page, base)
                print(test.__name__, "PASS")
            finally:
                browser.close()
    server.shutdown()
