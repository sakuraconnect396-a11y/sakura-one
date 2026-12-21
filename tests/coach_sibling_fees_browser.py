"""Run the shared coach editor in a browser with synthetic, no-write data."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import expect, sync_playwright
from parent_fees_browser import attach
from training_planner_browser import TrainingApi, login


def check(browser, base):
    page = browser.new_page(viewport={"width": 320, "height": 740}, is_mobile=True, has_touch=True)
    page.set_default_timeout(6000)
    seen, errors = [], []
    page.on("request", lambda req: seen.append((req.method, req.url)))
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(base + "/demo-coach-sibling-fees-v1.html")
    page.add_style_tag(content="html { font-size:125% }")
    toggle = page.get_by_role("checkbox", name="このチームで兄弟割を使う")
    expect(toggle).not_to_be_checked()
    amounts = page.get_by_label("2人分の合計から引く額（円）", exact=True)
    for i, value in enumerate(("4000", "3000", "2000")):
        expect(amounts.nth(i)).to_have_value(value)
    toggle.check()
    page.get_by_role("button", name="確認した2人組を追加").click()
    page.get_by_label("1人目の選手", exact=True).first.select_option("a1")
    page.get_by_label("2人目の選手", exact=True).first.select_option("a1")
    save = page.get_by_role("button", name="兄弟割の設定を保存")
    save.click()
    expect(page.get_by_text("きょうだいの2人は、別々の選手を選んでください。")).to_be_visible()
    page.get_by_label("2人目の選手", exact=True).first.select_option("a2")
    page.get_by_role("button", name="確認した2人組を追加").click()
    page.get_by_label("1人目の選手", exact=True).nth(1).select_option("a2")
    page.get_by_label("2人目の選手", exact=True).nth(1).select_option("a3")
    save.click()
    expect(page.get_by_text("同じ選手が複数の組にいます。", exact=False)).to_be_visible()
    page.get_by_role("button", name="この2人組を削除").last.click()
    amounts.nth(1).fill("50000")
    save.click()
    expect(page.get_by_text("割引額は2人分の月謝の合計以下にしてください。")).to_be_visible()
    amounts.nth(1).fill("3100")
    page.get_by_label("次の保存で通信エラーを試す").check()
    save.click()
    expect(save).to_be_disabled()
    page.get_by_role("button", name="保存状況を確認する").click()
    expect(page.get_by_text("保存済みの設定と一致しました。", exact=False)).to_be_visible()
    expect(save).to_be_enabled()
    page.get_by_role("combobox", name="チーム", exact=True).select_option("b")
    expect(toggle).not_to_be_checked()
    expect(amounts).to_have_count(0)
    expect(page.get_by_label("1人目の選手", exact=True)).to_have_count(0)
    page.get_by_role("combobox", name="チーム", exact=True).select_option("a")
    expect(toggle).to_be_checked()
    expect(amounts.nth(1)).to_have_value("3100")
    expect(page.get_by_label("1人目の選手", exact=True)).to_have_value("a1")
    toggle.uncheck()
    save.click()
    expect(page.get_by_text("兄弟割の設定を保存しました。", exact=False)).to_be_visible()
    page.get_by_role("combobox", name="チーム", exact=True).select_option("b")
    page.get_by_role("combobox", name="チーム", exact=True).select_option("a")
    expect(toggle).not_to_be_checked()
    expect(amounts.nth(1)).to_have_value("3100")
    query = page.get_by_role("button", name="発行予定を確認する")
    month = page.get_by_label("何月分の月謝か")
    month.fill("2027-02")
    query.click()
    expect(page.get_by_text("2027年2月分の発行予定")).to_be_visible()
    expect(page.get_by_text("兄弟割：0組、合計 0円引き")).to_be_visible()
    expect(page.get_by_text("新たに発行する月謝の合計：32,000円")).to_be_visible()
    toggle.check()
    save.click()
    expect(page.get_by_text("新たに発行する月謝の合計：32,000円")).to_have_count(0)
    query.click()
    expect(page.get_by_text("兄弟割：1組、合計 3,100円引き")).to_be_visible()
    expect(page.get_by_text("新たに発行する月謝の合計：28,900円")).to_be_visible()
    month.fill("2027-03")
    expect(page.get_by_text("兄弟割：1組、合計 3,100円引き")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    assert page.evaluate("!localStorage.length && !sessionStorage.length")
    assert seen and all(method == "GET" and url.startswith(base+"/") for method,url in seen)
    assert not errors, errors
    page.close()


class CoachApi(TrainingApi):
    def __init__(self):
        super().__init__()
        self.saved = {"enabled": False, "revision": 0, "rules": [], "pairs": []}
        self.requests = []
        self.conflict = False
        self.missing_settings = False

    def respond(self, route):
        req = route.request
        url = urlsplit(req.url)
        if url.path.endswith("/rpc/get_sibling_fee_settings_v1"):
            assert req.method == "POST" and req.post_data_json == {"p_team_id": "fixture-team"}
            self.requests.append("read")
            if self.missing_settings:
                route.fulfill(status=404, json={"code": "PGRST202"})
            else:
                route.fulfill(json=self.saved)
        elif url.path.endswith("/rpc/set_sibling_fee_settings_v1"):
            assert req.method == "POST" and req.headers["authorization"] == "Bearer fixture-token"
            self.requests.append("save")
            payload = req.post_data_json
            assert payload == {"p_team_id":"fixture-team","p_revision":0,"p_enabled":True,"p_rules":[],"p_pairs":[]}
            if self.conflict:
                self.saved = {"enabled": False, "revision": 1, "rules": [], "pairs": []}
                route.fulfill(status=409, json={"code": "PT409"})
            else:
                self.saved = {"enabled": True, "revision": 1, "rules": [], "pairs": []}
                route.fulfill(json=self.saved)
        elif url.path.endswith("/rpc/preview_monthly_fees_v1"):
            assert req.method == "POST" and req.headers["authorization"] == "Bearer fixture-token"
            assert req.post_data_json == {"p_team_id":"fixture-team","p_billing_month":"2027-02-01"}
            self.requests.append("preview")
            if self.missing_settings:
                route.fulfill(status=404,json={"code":"PGRST202"})
            else:
                route.fulfill(json={"billing_month":"2027-02-01","new_count":2,"existing_count":1,
                                    "pair_count":1,"sibling_discount":3000,"amount":29000})
        elif url.path.endswith("/fee_courses"):
            assert req.method == "GET" and parse_qs(url.query)["team_id"] == ["eq.fixture-team"]
            route.fulfill(json=[{"id":"free","name":"見本フリー","monthly_fee":20000,"active":True}])
        else:
            super().respond(route)


def check_app(browser, base):
    page = browser.new_page(viewport={"width":320,"height":740},is_mobile=True,has_touch=True,service_workers="block")
    api = CoachApi()
    attach(page,base,api)
    page.goto(base+"/index.html")
    login(page)
    page.locator("#adminTab51").click()
    details=page.locator("#coachSiblingFeeV1")
    expect(details).to_be_visible()
    assert not api.requests
    details.locator("summary").click()
    toggle=details.get_by_role("checkbox",name="このチームで兄弟割を使う")
    expect(toggle).not_to_be_checked()
    expect(details.get_by_text("対象チーム：",exact=False)).to_be_visible()
    toggle.check()
    api.conflict=True
    details.get_by_role("button",name="兄弟割の設定を保存").click()
    expect(details.get_by_text("ほかのコーチが設定を更新しました。",exact=False)).to_be_visible()
    details.get_by_role("button",name="最新の設定を読み直す").click()
    expect(toggle).not_to_be_checked()
    assert api.requests == ["read","save","read"]
    details.get_by_label("何月分の月謝か").fill("2027-02")
    details.get_by_role("button",name="発行予定を確認する").click()
    expect(details.get_by_text("新たに発行する月謝の合計：29,000円")).to_be_visible()
    assert api.requests == ["read","save","read","preview"]
    details.locator("summary").click()
    expect(toggle).to_have_count(0)
    api.missing_settings=True
    details.locator("summary").click()
    expect(details.get_by_text("この環境では兄弟割の設定はまだ利用できません。",exact=False)).to_be_visible()
    expect(toggle).to_have_count(0)
    details.get_by_label("何月分の月謝か").fill("2027-02")
    details.get_by_role("button",name="発行予定を確認する").click()
    expect(details.get_by_text("この環境では発行前の確認はまだ使えません。",exact=False)).to_be_visible()
    page.locator("#logout20").click()
    expect(details).not_to_be_visible()
    expect(page.locator("#coachSiblingFeeBodyV1")).to_be_empty()
    page.close()

    parent=browser.new_page(service_workers="block")
    api=CoachApi()
    api.role="parent"
    attach(parent,base,api)
    parent.goto(base+"/index.html")
    login(parent)
    expect(parent.locator("#adminTab51")).not_to_be_visible()
    expect(parent.locator("#coachSiblingFeeV1")).not_to_be_visible()
    assert not api.requests
    parent.close()


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=root)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        webkit = os.environ.get("SAKURA_TEST_WEBKIT") == "1"
        browser = pw.webkit.launch() if webkit else pw.chromium.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM"))
        try:
            base=f"http://127.0.0.1:{server.server_port}"
            check(browser,base)
            check_app(browser,base)
        finally:
            browser.close()
            server.shutdown()
    print("PASS: small-screen coach settings, pair validation, disabled settings retention, read-back after lost response")
