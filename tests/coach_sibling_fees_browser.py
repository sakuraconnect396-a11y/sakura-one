"""Run the shared coach editor in a browser with synthetic, no-write data."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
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
    estimates=page.locator(".sibling-rule-estimate-v1")
    expect(estimates.nth(0)).to_contain_text("36,000円")
    expect(estimates.nth(1)).to_contain_text("29,000円")
    expect(estimates.nth(2)).to_contain_text("22,000円")
    a_courses=page.get_by_label("1人目のコース", exact=True).first
    b_courses=page.get_by_label("2人目のコース", exact=True).first
    a_courses.select_option("aef")
    b_courses.select_option("aew")
    expect(estimates.nth(0)).to_contain_text("22,000円")
    a_courses.select_option("af")
    b_courses.select_option("af")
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
    expect(page.get_by_text("銀行振込：1人分、20,000円（2027年1月31日）")).to_be_visible()
    expect(page.get_by_text("月謝コース未設定：1人")).to_be_visible()
    expect(page.get_by_text("無効な月謝コース：1人")).to_be_visible()
    expect(page.get_by_text("現金手渡し：1人分、12,000円（2027年2月15日）")).to_be_visible()
    toggle.check()
    save.click()
    expect(page.get_by_text("新たに発行する月謝の合計：32,000円")).to_have_count(0)
    query.click()
    expect(page.get_by_text("兄弟割：1組、合計 3,100円引き")).to_be_visible()
    expect(page.get_by_text("新たに発行する月謝の合計：28,900円")).to_be_visible()
    expect(page.get_by_text("銀行振込：1人分、18,450円（2027年1月31日）")).to_be_visible()
    expect(page.get_by_text("現金手渡し：1人分、10,450円（2027年2月15日）")).to_be_visible()
    month.fill("2027-03")
    expect(page.get_by_text("兄弟割：1組、合計 3,100円引き")).to_have_count(0)
    query.click()
    publish=page.get_by_role("button",name="この内容で月謝を発行する")
    expect(publish).to_be_disabled()
    expect(page.get_by_text("人分の月謝を発行しました。",exact=False)).to_have_count(0)
    page.get_by_label("次の発行で通信エラーを試す").check()
    page.get_by_role("checkbox",name="この月の人数と金額を確認しました").check()
    expect(publish).to_be_disabled()
    page.get_by_role("checkbox",name="対象外の2人には今回は発行されないことを確認しました").check()
    expect(publish).to_be_enabled()
    publish.click()
    expect(page.get_by_text("発行できたか確認できませんでした。",exact=False)).to_be_visible()
    expect(query).to_be_disabled()
    page.get_by_role("button",name="発行結果を確認する",exact=True).click()
    expect(page.get_by_text("2人分の月謝を発行しました。合計 28,900円。",exact=False)).to_be_visible()
    query.click()
    expect(page.get_by_text("発行済み（変更なし）：3人分")).to_be_visible()
    expect(publish).to_have_count(0)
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
        self.issue_mode = "conflict"
        self.breakdown_mode = "valid"
        self.family_preference={"course":"weekly","age_band":"elementary"}
        self.preference_lost=False
        self.issue_id = None
        self.result = None
        self.enrollment = None
        self.enrollment_saves = 0
        self.enrollment_reached = True
        self.course_amount=20000
        self.price_saves=0
        self.deadlines={}
        self.deadline_saves=0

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
        elif url.path.endswith("/rpc/confirm_monthly_fee_issuance_v1"):
            assert req.method == "POST" and req.headers["authorization"] == "Bearer fixture-token"
            payload = dict(req.post_data_json)
            key = payload.pop("p_request_id")
            assert len(key) == 36
            assert payload == {"p_team_id":"fixture-team","p_billing_month":"2027-02-01","p_snapshot":"a"*64}
            self.requests.append("issue")
            if self.issue_mode == "conflict":
                route.fulfill(status=409,json={"code":"PT409"})
            elif not self.issue_id:
                self.issue_id = key
                route.abort("failed")
            else:
                assert self.issue_id == key, "explicit retry must reuse exactly the original request"
                self.result = {"billing_month":"2027-02-01","issued_count":2,"amount":29000}
                route.abort("failed")  # success response lost; only read it back
        elif url.path.endswith("/rpc/get_monthly_fee_issuance_v1"):
            assert req.method == "POST" and req.headers["authorization"] == "Bearer fixture-token"
            assert req.post_data_json == {"p_team_id":"fixture-team","p_request_id":self.issue_id}
            self.requests.append("receipt")
            route.fulfill(body="null" if self.result is None else json.dumps(self.result),
                          headers={"Content-Type":"application/json"})
        elif url.path.endswith("/rpc/preview_monthly_fees_v1"):
            assert req.method == "POST" and req.headers["authorization"] == "Bearer fixture-token"
            assert req.post_data_json == {"p_team_id":"fixture-team","p_billing_month":"2027-02-01"}
            self.requests.append("preview")
            if self.missing_settings:
                route.fulfill(status=404,json={"code":"PGRST202"})
            else:
                data={"billing_month":"2027-02-01","new_count":2,"existing_count":1,
                      "pair_count":1,"sibling_discount":3000,"amount":29000,"snapshot":"a"*64}
                if self.breakdown_mode != "legacy":
                    data["coverage"]={"unassigned_count":0,"inactive_course_count":0}
                    if self.breakdown_mode=="omitted":
                        data["coverage"]={"unassigned_count":2,"inactive_course_count":1}
                    if self.breakdown_mode=="bad_coverage":
                        data["coverage"]={"unassigned_count":-1,"inactive_course_count":1}
                    data["payment_breakdown"]=[
                        {"payment_method":"bank","count":1,"amount":18500,"due_date":"2027-01-25"},
                        {"payment_method":"cash","count":1,"amount":10500,"due_date":None}]
                    if self.breakdown_mode=="invalid":
                        data["payment_breakdown"][0]["amount"]=1
                route.fulfill(json=data)
        elif url.path.endswith("/rpc/update_fee_course_price_v1"):
            assert req.headers["authorization"] == "Bearer fixture-token"
            assert req.post_data_json == {"p_team_id":"fixture-team","p_course_id":"free","p_expected_monthly_fee":20000,"p_monthly_fee":21000}
            self.course_amount=21000
            self.price_saves+=1
            route.abort("failed")
        elif url.path.endswith("/rpc/get_family_course_preference_for_coach_v1"):
            assert req.headers["authorization"]=="Bearer fixture-token"
            assert req.post_data_json["p_team_id"]=="fixture-team"
            if self.preference_lost:
                route.fulfill(status=404,json={"code":"PGRST202"})
            elif req.post_data_json["p_athlete_id"]=="a":
                route.fulfill(json=self.family_preference)
            else:
                route.fulfill(json={"course":"free","age_band":"secondary_plus"})
        elif url.path.endswith("/rpc/get_fee_enrollment_v1"):
            assert req.post_data_json == {"p_team_id": "fixture-team", "p_athlete_id": "a"}
            route.fulfill(body=json.dumps(self.enrollment), content_type="application/json")
        elif url.path.endswith("/rpc/save_fee_enrollment_v1"):
            assert req.headers["authorization"] == "Bearer fixture-token"
            assert req.post_data_json == {"p_team_id":"fixture-team","p_athlete_id":"a",
                "p_course_id":"free","p_payment_method":"cash","p_expected":None}
            self.enrollment_saves += 1
            if self.enrollment_reached:
                self.enrollment = {"course_id":"free","payment_method":"cash","discount_amount":0}
            route.abort("failed")
        elif url.path.endswith("/athletes") and parse_qs(url.query).get("select") == ["id,name,grade"]:
            query = parse_qs(url.query)
            assert req.method == "GET" and query["team_id"] == ["eq.fixture-team"]
            assert query["status"] == ["eq.active"]
            rows = [{"id": a["id"], "name": a["name"], "grade": a["grade"]}
                    for a in self.athletes["fixture-team"] if a["status"] == "active"]
            offset = int(query.get("offset", ["0"])[0])
            limit = int(query.get("limit", ["200"])[0])
            route.fulfill(json=rows[offset:offset + limit])
        elif url.path.endswith("/rpc/set_fee_deadline_v1"):
            assert req.headers["authorization"]=="Bearer fixture-token"
            assert req.post_data_json=={"p_team_id":"fixture-team","p_payment_method":"bank","p_deadline_type":"specific_day","p_month_offset":-1,"p_deadline_day":25,"p_expected":None}
            self.deadline_saves+=1
            self.deadlines["bank"]={"deadline_type":"specific_day","month_offset":-1,"deadline_day":25}
            route.abort("failed")
        elif url.path.endswith("/fee_deadlines"):
            assert req.method=="GET" and parse_qs(url.query)["team_id"]==["eq.fixture-team"]
            route.fulfill(json=[{"payment_method":k,**v} for k,v in self.deadlines.items()])
        elif url.path.endswith("/fee_courses"):
            assert req.method == "GET" and parse_qs(url.query)["team_id"] == ["eq.fixture-team"]
            route.fulfill(json=[{"id":"free","name":"見本フリー","monthly_fee":self.course_amount,"active":True}])
        else:
            super().respond(route)


def check_enrollment_demo(browser, base):
    page = browser.new_page(viewport={"width":320,"height":740},is_mobile=True,has_touch=True)
    page.set_default_timeout(6000)
    calls = []
    page.on("request", lambda req: calls.append(req) if req.method != "GET" else None)
    page.goto(base+"/demo-coach-fee-enrollment-v1.html")
    page.add_style_tag(content="html { font-size: 125% }")
    page.get_by_label("コース名",exact=True).fill("週1")
    page.get_by_label("月額（円）",exact=True).fill("１２０００")
    page.get_by_label("次の登録・保存で通信エラーを試す").check()
    page.get_by_role("button",name="コースを追加する").click()
    expect(page.get_by_role("button",name="コースを追加する")).to_be_disabled()
    page.get_by_role("button",name="コースの登録結果を確認する").click()
    expect(page.get_by_text("「週1」を追加しました。",exact=False)).to_be_visible()
    # Simulate the request never reaching the server, then an edited form on retry.
    page.get_by_label("コース名",exact=True).fill("フリー")
    page.get_by_label("月額（円）",exact=True).fill("20000")
    page.get_by_label("次のコース登録が届かなかった場合を試す").check()
    page.get_by_role("button",name="コースを追加する").click()
    page.get_by_role("button",name="コースの登録結果を確認する").click()
    expect(page.get_by_text("登録済みのコースは見つかりませんでした。",exact=False)).to_be_visible()
    page.get_by_label("月額（円）",exact=True).fill("21000")
    page.get_by_role("button",name="コースを追加する").click()
    expect(page.get_by_text("前回の登録と内容が違います。",exact=False)).to_be_visible()
    page.get_by_role("button",name="前回の入力に戻す").click()
    expect(page.get_by_label("月額（円）",exact=True)).to_have_value("20000")
    expect(page.get_by_role("button",name="コースを追加する")).to_be_focused()
    expect(page.get_by_text("前回の入力に戻しました。登録はまだ行っていません。")).to_be_visible()
    page.get_by_role("button",name="コースを追加する").click()
    expect(page.get_by_text("「フリー」を追加しました。",exact=False)).to_be_visible()
    for label, price in (("小学生 週1", "10000"), ("小学生 フリー", "16000"), ("任意の体験コース", "13750")):
        page.get_by_label("コース名",exact=True).fill(label)
        page.get_by_label("月額（円）",exact=True).fill(price)
        page.get_by_role("button",name="コースを追加する").click()
        expect(page.get_by_text("「"+label+"」を追加しました。",exact=False)).to_be_visible()
    changing=page.get_by_label("変更するコース",exact=True)
    changing.select_option(label="小学生 フリー（16,000円）")
    amount=page.get_by_label("変更後の月額（円）",exact=True)
    approve=page.get_by_label("今後発行する月謝の変更を確認しました",exact=True)
    change=page.get_by_role("button",name="コースの月額を変更する",exact=True)
    expect(change).to_be_disabled()
    amount.fill("16500")
    expect(page.get_by_text("現在 16,000円 → 変更後 16,500円")).to_be_visible()
    expect(change).to_be_disabled()
    approve.check()
    page.get_by_label("次の登録・保存で通信エラーを試す").check()
    change.click()
    expect(change).to_be_disabled()
    page.get_by_role("button",name="月額の変更結果を確認する").click()
    expect(page.get_by_text("指定した月額が登録されていることを確認しました。")).to_be_visible()
    expect(amount).to_have_value("16500")
    expect(change).to_be_disabled()
    amount.fill("17000")
    approve.check()
    amount.fill("17500")
    expect(approve).not_to_be_checked()
    expect(change).to_be_disabled()
    approve.check()
    change.click()
    expect(page.get_by_text("月額を変更しました。発行済みの月謝は変わりません。")).to_be_visible()
    expect(change).to_be_disabled()
    page.get_by_label("対象の選手",exact=True).select_option("a")
    expect(page.get_by_text("選手・保護者の共有設定：小学生・週1")).to_be_visible()
    choices=page.get_by_label("月謝コース",exact=True)
    for label in ("小学生 週1（10,000円）","小学生 フリー（17,500円）","任意の体験コース（13,750円）"):
        expect(choices.locator("option").filter(has_text=label)).to_have_count(1)
    expect(page.get_by_label("月謝コース",exact=True).locator("option").filter(has_text="フリー（20,000円）")).to_have_count(1)
    page.get_by_label("月謝コース",exact=True).select_option(label="週1（12,000円）")
    page.get_by_label("支払い方法",exact=True).select_option("bank")
    save_assignment = page.get_by_role("button",name="選手の月謝設定を保存")
    expect(page.get_by_text("個別割引後の月額の目安：12,000円",exact=False)).to_be_visible()
    expect(save_assignment).to_be_enabled()
    recover_assignment = page.get_by_role("button",name="保存状況を確認・読み直す")
    page.get_by_label("次の選手の設定が届かなかった場合を試す").check()
    save_assignment.click()
    expect(recover_assignment).to_be_focused()
    recover_assignment.click()
    expect(page.get_by_text("この選手の月謝設定はまだ保存されていません。",exact=False)).to_be_visible()
    expect(page.get_by_label("月謝コース",exact=True)).to_be_focused()
    expect(page.get_by_label("支払い方法",exact=True)).to_have_value("")
    page.get_by_label("月謝コース",exact=True).select_option(label="週1（12,000円）")
    page.get_by_label("支払い方法",exact=True).select_option("bank")
    save_assignment.click()
    expect(page.get_by_text("月謝コースと支払い方法を保存しました。")).to_be_visible()
    expect(save_assignment).to_be_disabled()
    expect(page.get_by_text("登録済みの内容です。変更したときだけ保存できます。",exact=False)).to_be_visible()
    page.get_by_label("月謝コース",exact=True).select_option(label="フリー（20,000円）")
    expect(page.get_by_text("個別割引後の月額の目安：20,000円",exact=False)).to_be_visible()
    expect(save_assignment).to_be_enabled()
    page.get_by_label("月謝コース",exact=True).select_option(label="週1（12,000円）")
    expect(save_assignment).to_be_disabled()
    # Filtering after selecting must never silently change the athlete being edited.
    filter_field = page.get_by_label("選手名・学年で絞り込む")
    filter_field.fill("中学２年")
    expect(page.get_by_text("1人が見つかりました。現在選択中：さくら 選手A（中学1年）",exact=True)).to_be_visible()
    expect(page.get_by_role("group",name="さくら 選手A（中学1年）の月謝設定")).to_be_visible()
    expect(page.get_by_label("対象の選手",exact=True)).to_have_value("a")
    filter_field.fill("該当なし")
    expect(page.get_by_text("該当する選手はいません。現在選択中：さくら 選手A（中学1年）",exact=True)).to_be_visible()
    expect(page.get_by_label("対象の選手",exact=True)).to_have_value("a")
    filter_field.fill("中学２年")
    page.get_by_label("対象の選手",exact=True).select_option("b")
    expect(page.get_by_text("選手・保護者の共有設定：中学生以上・フリーコース")).to_be_visible()
    expect(page.get_by_text("この選手の設定はまだありません。")).to_be_visible()
    expect(page.get_by_role("group",name="さくら 選手B（中学2年）の月謝設定")).to_be_visible()
    filter_field.fill("")
    expect(page.get_by_label("支払い方法",exact=True)).to_have_value("")
    page.get_by_label("対象の選手",exact=True).select_option("a")
    expect(page.get_by_label("支払い方法",exact=True)).to_have_value("bank")
    assert not calls and page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.close()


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
    details.locator(":scope > summary").click()
    toggle=details.get_by_role("checkbox",name="このチームで兄弟割を使う")
    expect(toggle).not_to_be_checked()
    expect(details.get_by_text("対象チーム：",exact=False)).to_be_visible()
    details.get_by_role("button",name="兄弟割の設定を保存").click()
    expect(details.get_by_text("変更はありません。保存済みの兄弟割設定がそのまま使われます。")).to_be_visible()
    assert api.requests==["read"]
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
    expect(details.get_by_text("銀行振込：1人分、18,500円（2027年1月25日）")).to_be_visible()
    expect(details.get_by_text("現金手渡し：1人分、10,500円（期限の指定なし・未設定）")).to_be_visible()
    assert api.requests == ["read","save","read","preview"]
    confirm=details.get_by_role("button",name="この内容で月謝を発行する")
    checked=details.get_by_role("checkbox",name="この月の人数と金額を確認しました")
    expect(confirm).to_be_disabled()
    checked.check()
    confirm.click()
    expect(details.get_by_text("発行予定が変わったため、今回の操作では発行していません。",exact=False)).to_be_visible()
    expect(confirm).to_have_count(0)
    api.issue_mode="lost"
    details.get_by_role("button",name="発行予定を確認する").click()
    checked.check()
    confirm.click()
    expect(details.get_by_text("発行できたか確認できませんでした。",exact=False)).to_be_visible()
    assert api.requests[-2:]==["preview","issue"]
    details.get_by_role("button",name="発行結果を確認する",exact=True).click()
    expect(details.get_by_text("この操作の発行結果はまだ見つかりません。",exact=False)).to_be_visible()
    assert api.requests[-2:]==["issue","receipt"]
    details.get_by_role("button",name="同じ発行を再試行する").click()
    details.get_by_role("button",name="発行結果を確認する",exact=True).click()
    expect(details.get_by_text("2人分の月謝を発行しました。合計 29,000円。",exact=False)).to_be_visible()
    assert api.requests[-4:]==["issue","receipt","issue","receipt"]
    api.breakdown_mode="invalid"
    details.get_by_role("button",name="発行予定を確認する").click()
    expect(details.get_by_text("発行予定を読み込めませんでした。",exact=False)).to_be_visible()
    expect(confirm).to_have_count(0)
    api.breakdown_mode="bad_coverage"
    details.get_by_role("button",name="発行予定を確認する").click()
    expect(details.get_by_text("発行予定を読み込めませんでした。",exact=False)).to_be_visible()
    expect(confirm).to_have_count(0)
    api.breakdown_mode="omitted"
    details.get_by_role("button",name="発行予定を確認する").click()
    expect(details.get_by_text("月謝コース未設定：2人")).to_be_visible()
    expect(details.get_by_text("無効な月謝コース：1人")).to_be_visible()
    checked.check()
    expect(confirm).to_be_disabled()
    details.get_by_role("checkbox",name="対象外の3人には今回は発行されないことを確認しました").check()
    expect(confirm).to_be_enabled()
    api.breakdown_mode="legacy"
    details.get_by_role("button",name="発行予定を確認する").click()
    expect(details.get_by_text("この環境では方法別の内訳を取得できません。",exact=False)).to_be_visible()
    expect(confirm).to_be_disabled()
    api.breakdown_mode="valid"
    details.get_by_text("月謝コースと選手の設定", exact=True).click()
    details.get_by_label("対象の選手", exact=True).select_option("a")
    expect(details.get_by_role("group",name="架空 Ａ（中1）の月謝設定")).to_be_visible()
    expect(details.get_by_text("選手・保護者の共有設定：小学生・週1")).to_be_visible()
    details.get_by_label("選手名・学年で絞り込む").fill("中2")
    expect(details.get_by_text("1人が見つかりました。現在選択中：架空 Ａ（中1）",exact=True)).to_be_visible()
    expect(details.get_by_label("対象の選手",exact=True)).to_have_value("a")
    assert api.enrollment_saves == 0
    details.get_by_label("選手名・学年で絞り込む").fill("")
    details.get_by_label("月謝コース", exact=True).select_option("free")
    details.get_by_label("支払い方法", exact=True).select_option("cash")
    save_enrollment = details.get_by_role("button", name="選手の月謝設定を保存")
    recover_enrollment = details.get_by_role("button", name="保存状況を確認・読み直す")
    course_select = details.get_by_label("月謝コース", exact=True)
    api.family_preference={"course":"free","age_band":"secondary_plus"}
    save_enrollment.click()
    expect(details.get_by_text("選手・保護者の通い方が変わっています。",exact=False)).to_be_visible()
    assert api.enrollment_saves==0
    recover_enrollment.click()
    expect(details.get_by_text("選手・保護者の共有設定：中学生以上・フリーコース")).to_be_visible()
    course_select.select_option("free")
    details.get_by_label("支払い方法",exact=True).select_option("cash")
    api.enrollment_reached = False
    save_enrollment.click()
    expect(details.get_by_text("保存結果を確認できませんでした。", exact=False)).to_be_visible()
    recover_enrollment.click()
    expect(details.get_by_text("この選手の月謝設定はまだ保存されていません。コースと支払い方法を選び直してください。")).to_be_visible()
    expect(course_select).to_have_value("")
    expect(course_select).to_be_focused()
    assert api.enrollment_saves == 1
    api.enrollment_reached = True
    course_select.select_option("free")
    details.get_by_label("支払い方法", exact=True).select_option("cash")
    save_enrollment.click()
    expect(recover_enrollment).to_be_focused()
    recover_enrollment.click()
    expect(details.get_by_text("指定したコースと支払い方法が保存されていることを確認しました。")).to_be_visible()
    expect(course_select).to_be_focused()
    assert api.enrollment_saves == 2
    expect(save_enrollment).to_be_disabled()
    api.enrollment["discount_amount"]=1500
    details.get_by_label("対象の選手",exact=True).select_option("")
    details.get_by_label("対象の選手",exact=True).select_option("a")
    expect(details.get_by_text("個別割引後の月額の目安：18,500円",exact=False)).to_be_visible()
    expect(save_enrollment).to_be_disabled()
    api.enrollment["discount_amount"]=25000
    details.get_by_label("対象の選手",exact=True).select_option("")
    details.get_by_label("対象の選手",exact=True).select_option("a")
    expect(details.get_by_text("個別割引がこのコースの月額を超えるため登録できません。",exact=True)).to_be_visible()
    expect(save_enrollment).to_be_disabled()
    assert api.enrollment_saves == 2
    details.get_by_label("変更するコース",exact=True).select_option("free")
    details.get_by_label("変更後の月額（円）",exact=True).fill("21000")
    details.get_by_label("今後発行する月謝の変更を確認しました",exact=True).check()
    details.get_by_role("button",name="コースの月額を変更する",exact=True).click()
    expect(details.get_by_text("変更結果を確認できませんでした。",exact=False)).to_be_visible()
    details.get_by_role("button",name="月額の変更結果を確認する",exact=True).click()
    expect(details.get_by_text("指定した月額が登録されていることを確認しました。")).to_be_visible()
    expect(details.get_by_label("変更後の月額（円）",exact=True)).to_have_value("21000")
    assert api.price_saves==1
    assert api.enrollment_saves==2
    details.get_by_text("支払期限の設定",exact=True).click()
    expect(details.get_by_text("未設定です。現時点では期限なしとして扱います。")).to_be_visible()
    details.get_by_label("期限の種類").select_option("specific_day")
    details.get_by_label("支払う月").select_option("-1")
    details.get_by_label("支払日（1〜31）").fill("25")
    details.get_by_label("今後発行する月謝の期限変更を確認しました").check()
    details.get_by_role("button",name="支払期限を保存").click()
    expect(details.get_by_text("保存結果を確認できませんでした。再保存の前に設定を読み直してください。")).to_be_visible()
    details.get_by_role("button",name="期限設定を読み直す").click()
    expect(details.get_by_text("指定した期限が保存されていることを確認しました。")).to_be_visible()
    assert api.deadline_saves==1
    expect(details.get_by_role("button",name="支払期限を保存")).to_be_disabled()
    details.locator(":scope > summary").click()
    expect(toggle).to_have_count(0)
    api.missing_settings=True
    details.locator(":scope > summary").click()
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


def check_deadline_demo(browser, base):
    page=browser.new_page(viewport={"width":320,"height":740},is_mobile=True,has_touch=True)
    page.set_default_timeout(6000)
    writes=[]
    page.on("request",lambda req:writes.append(req.url) if req.method!="GET" else None)
    page.goto(base+"/demo-coach-fee-deadlines-v1.html")
    page.add_style_tag(content="html{font-size:125%}")
    method=page.get_by_label("支払い方法",exact=True)
    rule=page.get_by_label("期限の種類")
    offset=page.get_by_label("支払う月")
    day=page.get_by_label("支払日（1〜31）")
    month=page.get_by_label("確認する月謝の年月")
    check=page.get_by_label("今後発行する月謝の期限変更を確認しました")
    save=page.get_by_role("button",name="支払期限を保存")
    expect(page.get_by_text("期限の例：2027年1月25日")).to_be_visible()
    expect(save).to_be_disabled()
    method.select_option("cash")
    expect(page.get_by_text("期限の例：期限なし")).to_be_visible()
    rule.select_option("specific_day")
    day.fill("31")
    expect(page.get_by_text("期限の例：2027年2月28日")).to_be_visible()
    month.fill("2028-02")
    expect(page.get_by_text("期限の例：2028年2月29日")).to_be_visible()
    check.check()
    day.fill("30")
    expect(check).not_to_be_checked()
    expect(save).to_be_disabled()
    day.fill("31")
    check.check()
    page.get_by_label("次の保存で通信が切れた場合を試す").check()
    save.click()
    expect(page.get_by_text("保存結果を確認できませんでした。",exact=False)).to_be_visible()
    expect(save).to_be_disabled()
    page.get_by_role("button",name="期限設定を読み直す").click()
    expect(page.get_by_text("指定した期限が保存されていることを確認しました。")).to_be_visible()
    expect(day).to_have_value("31")
    expect(save).to_be_disabled()
    method.select_option("bank")
    expect(rule).to_have_value("specific_day")
    expect(offset).to_have_value("-1")
    expect(day).to_have_value("25")
    assert not writes
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.close()


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=root)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        webkit = os.environ.get("SAKURA_TEST_WEBKIT") == "1"
        browser = pw.webkit.launch(executable_path=os.environ.get("SAKURA_TEST_WEBKIT_PATH")) if webkit else pw.chromium.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM"))
        try:
            base=f"http://127.0.0.1:{server.server_port}"
            check(browser,base)
            check_enrollment_demo(browser,base)
            check_deadline_demo(browser,base)
            check_app(browser,base)
        finally:
            browser.close()
            server.shutdown()
    print("PASS: small-screen coach settings, pair validation, disabled settings retention, read-back after lost response")
