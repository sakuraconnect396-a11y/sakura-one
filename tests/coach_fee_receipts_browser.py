"""Test the receipt controls at narrow width, including writes whose response is lost."""
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright
from coach_sibling_fees_browser import CoachApi
from parent_fees_browser import attach
from training_planner_browser import login

BILL = dict(id="fee-a", athlete_id="athlete-a", billing_month="2026-12-01", amount=18000,
            course_name="フリー", payment_method="bank", payment_status="unpaid", paid_at=None)


class ReceiptsApi(CoachApi):
    def __init__(self):
        super().__init__()
        self.bill = dict(BILL)
        self.writes = []
        self.fail_read = False
        self.disconnect = True
        self.revoked = False
        self.atomic_conflict = False
        self.missing_rpc = False

    def respond(self, route):
        req = route.request
        url = urlsplit(req.url)
        query = parse_qs(url.query)
        if url.path.endswith("/team_members") and query.get("select") == ["role"]:
            assert query["team_id"] == ["eq.fixture-team"] and query["role"] == ["eq.coach"]
            route.fulfill(json=[] if self.revoked else [{"role": "coach"}])
        elif url.path.endswith("/athletes") and query.get("select") == ["id,name"]:
            assert query["team_id"] == ["eq.fixture-team"]
            route.fulfill(json=[{"id": "athlete-a", "name": "さくら 選手A"}])
        elif url.path.endswith("/monthly_fees"):
            assert req.method == "GET" and query["team_id"] == ["eq.fixture-team"]
            assert "notes" not in query["select"][0] and "confirmed_by" not in query["select"][0]
            if query.get("id"):
                assert query["id"] == ["eq.fee-a"]
            if self.fail_read and query.get("id"):
                route.abort()
            else:
                route.fulfill(json=[self.bill] if query["billing_month"] == ["eq.2026-12-01"] else [])
        elif url.path.endswith("/rpc/set_fee_receipt_expected_v1"):
            payload=req.post_data_json
            assert payload["p_team_id"]=="fixture-team" and payload["p_fee_id"]=="fee-a"
            assert req.headers["authorization"]=="Bearer fixture-token"
            expected={k:self.bill[k] for k in ("athlete_id","billing_month","course_name","amount","payment_method","payment_status","paid_at")}
            assert payload["p_expected"]==expected
            if self.atomic_conflict:
                self.bill["paid_at"]="2026-12-21T03:00:00Z"
                route.fulfill(status=409,json={"code":"PT409"})
                return
            if self.missing_rpc:
                route.fulfill(status=404,json={"code":"PGRST202"})
                return
            if self.bill["payment_status"]=="unpaid":
                self.writes.append("confirm")
                self.bill.update(payment_status="paid",paid_at="2026-12-21T01:00:00Z")
            else:
                self.writes.append("cancel")
                self.bill.update(payment_status="unpaid",paid_at=None)
            if self.disconnect:
                self.disconnect=False
                route.abort()
            else:
                route.fulfill(json=True)
        else:
            super().respond(route)


def test_app(browser, base):
    page = browser.new_page(viewport={"width": 320, "height": 740}, is_mobile=True, has_touch=True,
                            timezone_id="Pacific/Honolulu", service_workers="block")
    page.clock.set_fixed_time(datetime(2026, 11, 30, 15, 2, tzinfo=timezone.utc))
    api = ReceiptsApi()
    attach(page, base, api)
    page.goto(base + "/index.html")
    login(page)
    page.locator("#adminTab51").click()
    panel = page.locator("#coachSiblingFeeV1")
    panel.locator(":scope > summary").click()
    panel.get_by_text("月謝の支払い確認", exact=True).click()
    expect(panel.get_by_label("確認する月謝の月")).to_have_value("2026-12")
    unpaid = panel.get_by_role("button", name="入金を確認する：さくら 選手A")
    paid = panel.get_by_role("button", name="支払い確認を取り消す：さくら 選手A")
    reload = panel.get_by_role("button", name="月謝を読み込む")
    unpaid.click()
    expect(panel.get_by_text("18,000円・銀行振込")).to_be_visible()
    panel.get_by_role("button", name="やめる").click()
    assert api.writes == []
    unpaid.click()
    panel.get_by_role("button", name="受け取ったことを記録する").click()
    check = panel.get_by_role("button", name="支払いの結果を確認する")
    expect(check).to_be_visible()
    expect(reload).to_be_disabled()
    api.fail_read = True
    check.click()
    expect(panel.get_by_text("結果を読み込めませんでした。", exact=False)).to_be_visible()
    expect(check).to_be_focused()
    expect(panel.get_by_text("確認した月謝：", exact=False)).to_have_count(0)
    assert api.writes == ["confirm"]
    api.fail_read = False
    check.click()
    expect(panel.get_by_text("現在の表示は「支払い確認済み」です。", exact=False)).to_be_visible()
    expect(panel.get_by_text("確認した月謝：さくら 選手A（2026年12月分）", exact=True)).to_be_visible()
    expect(reload).to_be_focused()
    assert api.writes == ["confirm"]
    reload.click()
    paid.click()
    expect(panel.get_by_text("実際のお金は返金されません。", exact=False)).to_be_visible()
    # A changed receipt timestamp must not be cancelled on stale confirmation.
    api.bill["paid_at"] = "2026-12-21T02:00:00Z"
    panel.get_by_role("button", name="未確認に戻す").click()
    expect(panel.get_by_text("支払い状況が変わっています。", exact=False)).to_be_visible()
    assert api.writes == ["confirm"]
    reload.click()
    paid.click()
    api.atomic_conflict=True
    panel.get_by_role("button", name="未確認に戻す").click()
    expect(panel.get_by_text("今回の変更は行っていません。",exact=False)).to_be_visible()
    expect(panel.get_by_role("button",name="支払いの結果を確認する")).to_have_count(0)
    assert api.writes==["confirm"]
    api.atomic_conflict=False
    reload.click()
    paid.click()
    api.missing_rpc=True
    panel.get_by_role("button", name="未確認に戻す").click()
    expect(panel.get_by_text("新しい支払い確認をまだ利用できません。",exact=False)).to_be_visible()
    assert api.writes==["confirm"]
    api.missing_rpc=False
    reload.click()
    paid.click()
    panel.get_by_role("button", name="未確認に戻す").click()
    expect(panel.get_by_text("支払い確認を取り消しました。", exact=False)).to_be_visible()
    assert api.writes == ["confirm", "cancel"]
    reload.click()
    unpaid.click()
    api.revoked = True
    panel.get_by_role("button", name="受け取ったことを記録する").click()
    expect(panel.get_by_text("変更していません。", exact=False)).to_be_visible()
    expect(panel.get_by_text("さくら 選手A", exact=True)).to_have_count(0)
    assert api.writes == ["confirm", "cancel"]
    page.close()


def test_demo(browser, base):
    page = browser.new_page(viewport={"width": 320, "height": 740}, is_mobile=True, has_touch=True)
    urls = []
    page.on("request", lambda req: urls.append((req.method, req.url)))
    page.goto(base + "/demo-coach-fee-receipts-v1.html")
    page.add_style_tag(content="html{font-size:125%}")
    expect(page.get_by_text("未確認：2人分、28,000円",exact=True)).to_be_visible()
    expect(page.get_by_text("支払い確認済み：1人分、10,500円",exact=True)).to_be_visible()
    expect(page.get_by_text("確認日時：2026/12/06 9:00",exact=True)).to_be_visible()
    page.get_by_role("button",name="入金を確認する：さくら 選手A").click()
    expect(page.get_by_role("heading",name="さくら 選手Aの月謝（2026年12月分）")).to_be_focused()
    page.get_by_label("支払い方法で絞り込み").select_option("cash")
    expect(page.get_by_role("button",name="受け取ったことを記録する")).to_have_count(0)
    expect(page.get_by_text("対象を選び直してください。",exact=False)).to_be_visible()
    expect(page.get_by_text("未確認：2人分、28,000円",exact=True)).to_have_count(0)
    expect(page.get_by_text("支払い確認済み：1人分、10,500円",exact=True)).to_be_visible()
    page.get_by_label("支払い方法で絞り込み").select_option("all")
    expect(page.get_by_text("0円 ／ 現金手渡し ／ 免除", exact=False)).to_be_visible()
    expect(page.get_by_role("button", name="入金を確認する：たちばな 選手C")).to_have_count(0)
    page.get_by_label("選手名で絞り込み").fill("たちばな")
    expect(page.get_by_text("さくら 選手A", exact=True)).to_have_count(0)
    page.get_by_label("選手名で絞り込み").fill("")
    page.get_by_label("支払い状況で絞り込み").select_option("unpaid")
    page.get_by_label("次の更新で通信が切れた場面を試す").check()
    page.get_by_role("button", name="入金を確認する：さくら 選手A").click()
    page.get_by_role("button", name="受け取ったことを記録する").click()
    page.get_by_role("button", name="支払いの結果を確認する").click()
    expect(page.get_by_text("現在の表示は「支払い確認済み」です。", exact=False)).to_be_visible()
    expect(page.get_by_text("確認した月謝：さくら 選手A（2026年12月分）", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="月謝を読み込む")).to_be_focused()
    page.get_by_label("確認する月謝の月").fill("2027-01")
    page.get_by_role("button", name="月謝を読み込む").click()
    expect(page.get_by_text("この月には発行済みの月謝がありません。")).to_be_visible()
    expect(page.get_by_text("確認した月謝：", exact=False)).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert page.evaluate("!localStorage.length && !sessionStorage.length")
    assert all(method == "GET" and url.startswith(base + "/") for method, url in urls)
    page.close()


class PairReceiptsApi(ReceiptsApi):
    def __init__(self):
        super().__init__()
        self.other=dict(BILL,id="fee-d",athlete_id="athlete-d",amount=10000,course_name="小学生 週1")
        self.pair_enabled=True
        self.pair_calls=0
        self.pair_writes=0
    def respond(self,route):
        req=route.request;url=urlsplit(req.url);query=parse_qs(url.query)
        if url.path.endswith("/rpc/get_sibling_fee_settings_v1"):
            if self.missing_rpc:return route.fulfill(status=404,json={"code":"PGRST202"})
            return route.fulfill(json={"revision":1,"enabled":True,"rules":[],"pairs":[{"athlete_a":"athlete-a","athlete_b":"athlete-d"}] if self.pair_enabled else []})
        if url.path.endswith("/athletes") and query.get("select")==["id,name"]:
            return route.fulfill(json=[{"id":"athlete-a","name":"さくら 選手A"},{"id":"athlete-d","name":"さくら 選手D"}])
        if url.path.endswith("/monthly_fees"):
            assert req.method=="GET" and query["team_id"]==["eq.fixture-team"]
            values=[self.bill,self.other] if query["billing_month"]==["eq.2026-12-01"] else []
            if query.get("id"):
                if self.fail_read:return route.abort()
                values=[b for b in values if "eq."+b["id"]==query["id"][0]]
            return route.fulfill(json=values)
        if url.path.endswith("/rpc/confirm_sibling_fee_receipts_v1"):
            payload=req.post_data_json
            assert payload["p_team_id"]=="fixture-team"
            entries=payload["p_bills"];assert {b["id"] for b in entries}=={"fee-a","fee-d"}
            all_bills={b["id"]:b for b in [self.bill,self.other]}
            for entry in entries:
                expected={k:all_bills[entry["id"]][k] for k in ("athlete_id","billing_month","course_name","amount","payment_method","payment_status","paid_at")}
                assert entry["expected"]==expected
            self.pair_calls+=1
            if self.atomic_conflict or not self.pair_enabled:return route.fulfill(status=409,json={"code":"PT409"})
            if self.missing_rpc:return route.fulfill(status=404,json={"code":"PGRST202"})
            self.pair_writes+=1
            for b in [self.bill,self.other]:b.update(payment_status="paid",paid_at="2026-12-21T01:00:00Z")
            if self.disconnect:self.disconnect=False;return route.abort()
            return route.fulfill(json=True)
        super().respond(route)

def test_pair_app(browser,base):
    page=browser.new_page(viewport={"width":320,"height":740},is_mobile=True,has_touch=True,service_workers="block")
    page.clock.set_fixed_time(datetime(2026,11,30,15,2,tzinfo=timezone.utc))
    api=PairReceiptsApi();attach(page,base,api);page.goto(base+"/index.html");login(page)
    page.locator("#adminTab51").click()
    panel=page.locator("#coachSiblingFeeV1");panel.locator(":scope > summary").click()
    panel.get_by_text("月謝の支払い確認",exact=True).click()
    pair=panel.get_by_role("button",name="2人分をまとめて確認する：さくら 選手A・さくら 選手D")
    confirm=panel.get_by_role("button",name="2人分の入金を確認済みにする")
    reload=panel.get_by_role("button",name="月謝を読み込む")
    expect(pair).to_be_visible();pair.click()
    expect(panel.get_by_text("合計 28,000円・銀行振込",exact=True)).to_be_visible()
    panel.get_by_label("選手名で絞り込み").fill("選手A")
    expect(pair).to_have_count(0);expect(confirm).to_have_count(0)
    panel.get_by_label("選手名で絞り込み").fill("");pair.click()
    api.other["amount"]=9999;confirm.click()
    expect(panel.get_by_text("2人とも変更していません。",exact=False)).to_be_visible()
    assert api.pair_calls==0
    api.other["amount"]=10000;reload.click();pair.click()
    api.atomic_conflict=True;confirm.click()
    expect(panel.get_by_text("2人とも変更していません。",exact=False)).to_be_visible()
    assert api.pair_calls==1 and api.pair_writes==0
    api.atomic_conflict=False;reload.click();pair.click()
    api.missing_rpc=True;confirm.click()
    expect(panel.get_by_text("まとめ確認をまだ利用できません。",exact=False)).to_be_visible()
    assert api.pair_calls==2 and api.pair_writes==0
    api.missing_rpc=False;reload.click();pair.click();confirm.click()
    check=panel.get_by_role("button",name="2人分の支払い結果を確認する")
    expect(check).to_be_visible();expect(reload).to_be_disabled()
    assert api.pair_calls==3 and api.pair_writes==1
    api.fail_read=True;check.click()
    expect(panel.get_by_text("2人分の結果を確認できませんでした。",exact=False)).to_be_visible()
    api.fail_read=False;check.click()
    expect(panel.get_by_text("さくら 選手A：支払い確認済み",exact=True)).to_be_visible()
    expect(panel.get_by_text("さくら 選手D：支払い確認済み",exact=True)).to_be_visible()
    assert api.pair_calls==3 and api.pair_writes==1
    reload.click();expect(pair).to_have_count(0)
    page.close()

def test_pair_demo(browser,base):
    page=browser.new_page(viewport={"width":320,"height":740},is_mobile=True,has_touch=True)
    urls=[];page.on("request",lambda r:urls.append((r.method,r.url)))
    page.goto(base+"/demo-coach-fee-receipts-v1.html");page.add_style_tag(content="html{font-size:125%}")
    page.get_by_role("button",name="2人分をまとめて確認する：さくら 選手A・さくら 選手D").click()
    expect(page.get_by_text("合計 28,000円・銀行振込",exact=True)).to_be_visible()
    page.get_by_label("次の更新で通信が切れた場面を試す").check()
    page.get_by_role("button",name="2人分の入金を確認済みにする").click()
    page.get_by_role("button",name="2人分の支払い結果を確認する").click()
    expect(page.get_by_text("さくら 選手A：支払い確認済み",exact=True)).to_be_visible()
    expect(page.get_by_text("さくら 選手D：支払い確認済み",exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    assert all(method=="GET" and url.startswith(base+"/") for method,url in urls)
    page.close()


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=root)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        webkit = os.environ.get("SAKURA_TEST_WEBKIT") == "1"
        browser_type = pw.webkit if webkit else pw.chromium
        path = os.environ.get("SAKURA_TEST_WEBKIT_PATH" if webkit else "SAKURA_TEST_CHROMIUM")
        with browser_type.launch(executable_path=path) as browser:
            base = f"http://127.0.0.1:{server.server_port}"
            test_demo(browser, base)
            test_app(browser, base)
            test_pair_demo(browser,base)
            test_pair_app(browser,base)
        server.shutdown()
    print("PASS: coach receipt UI, lost-response read-only recovery, stale confirmation, revoked permissions")
