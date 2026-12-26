"""Exercise the actual signed-in parent view and the public mock, using only fixture data."""
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from threading import Thread
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import expect, sync_playwright
from training_planner_browser import ROOT, TrainingApi, login


def fee(month, amount, method, due, status):
    return dict(billing_month=month + "-01", amount=amount, payment_method=method,
                due_date=due, payment_status=status)


class ParentFeeApi(TrainingApi):
    def __init__(self, role="parent", hide_fees=False):
        super().__init__()
        self.role = role
        self.hide_fees = hide_fees
        self.linked_sibling = True
        self.sibling_link_active = True
        self.first_error = True
        self.hold = False
        self.held = []
        self.reads = []
        self.paid = False
        self.legacy = False
        self.access_error = False
        self.field_reads = []

    def respond(self, route):
        url = urlsplit(route.request.url)
        if url.path == "/rest/v1/training_team_settings":
            route.fulfill(json=[{"show_fees": False}] if self.hide_fees else [])
        elif url.path == "/rest/v1/parent_links" and not self.sibling_link_active:
            route.fulfill(json=[{"athlete_id": "a"}] if
                          parse_qs(url.query)["team_id"] == ["eq.fixture-team"] else [])
        elif url.path == "/rest/v1/monthly_fees":
            q = parse_qs(url.query)
            assert self.role == "parent"
            assert not self.hide_fees
            assert route.request.method == "GET"
            assert route.request.headers["authorization"] == "Bearer fixture-token"
            assert q["team_id"] == ["eq.fixture-team"]
            if q['athlete_id'][0].startswith('in.'):
                # Existing individual-history regression with a separate family overview outage.
                # Full family-summary success/failure coverage is in beta129_parent_family_fees_browser.py.
                assert q['athlete_id'] == ['in.(a,sibling)'] and q['billing_month'] == ['eq.2026-12-01'] and q['limit'] == ['3']
                return route.fulfill(status=503, json={})
            common = "billing_month,amount,payment_method,due_date,payment_status"
            extended = q["select"] in ([common + ",base_amount,discount_amount,sibling_discount_amount"],[common + ",course_name,base_amount,discount_amount,sibling_discount_amount"])
            assert extended or self.legacy and q["select"] == [common]
            self.field_reads.append(extended)
            assert q["order"] == ["billing_month.desc"] and q["limit"] == ["24"]
            athlete = q["athlete_id"][0].removeprefix("eq.")
            assert athlete in {"a", "sibling"}
            self.reads.append(athlete)
            if self.access_error:
                route.fulfill(status=403, json={"code": "42501", "message": "permission denied"})
            elif self.legacy and extended:
                route.fulfill(status=400, json={"code": "42703", "message": "column monthly_fees.sibling_discount_amount does not exist"})
            elif self.hold and athlete == "a":
                self.held.append(route)
            elif self.first_error:
                self.first_error = False
                route.fulfill(status=503, json={})
            elif athlete == "sibling":
                route.fulfill(json=[fee("2026-12", 10000, "cash", None, "waived")] if self.sibling_link_active else [])
            else:
                route.fulfill(json=[
                    dict(fee("2026-12", 12000, "bank", "2026-12-20", "paid" if self.paid else "unpaid"),
                         **({"base_amount": 13500, "discount_amount": 1500, "sibling_discount_amount": 1500} if extended else {})),
                    dict(fee("2026-11", 13000, "bank", "2026-11-20", "unpaid"),
                         **({"base_amount": 13500, "discount_amount": 500, "sibling_discount_amount": 0} if extended else {})),
                    fee("2026-10", 14000, "bank", "2026-10-20", "paid"),
                    fee("2027-01", 15000, "bank", "2027-01-20", "unpaid"),
                    fee("2027-02", 16000, "cash", "2026-12-28", "unpaid"),
                    {key:val for key,val in fee("2026-09", 9000, "cash", None, "unpaid").items() if key != "due_date"},
                ])
        else:
            super().respond(route)

    def finish_held(self):
        for route in self.held:
            route.fulfill(json=[fee("2026-12", 99999, "bank", None, "paid")])
        self.held.clear()


def attach(page, base, api):
    def route_all(route):
        url = urlsplit(route.request.url)
        if url.hostname and url.hostname.endswith(".supabase.co"):
            api.respond(route)
        elif f"{url.scheme}://{url.netloc}" == base:
            route.continue_()
        else:
            route.abort()
            raise AssertionError(f"Unexpected browser request: {url.hostname}")
    page.route("**/*", route_all)


def open_home(page, base):
    page.clock.set_fixed_time(datetime(2026, 12, 20, 1, tzinfo=timezone.utc))
    page.goto(base + "/index.html")
    login(page)
    expect(page.locator("#familyQuickTitleV1")).to_be_visible()


def test_parent(browser, base):
    # Browser timezone intentionally differs from Japan; the billing date uses JST.
    page = browser.new_page(viewport={"width": 320, "height": 740}, has_touch=True,
                            is_mobile=True, timezone_id="Pacific/Honolulu", service_workers="block")
    api = ParentFeeApi()
    attach(page, base, api)
    open_home(page, base)
    shortcut = page.get_by_role("button", name="月謝の確認", exact=True)
    assert not api.reads
    shortcut.click()
    detail = page.locator("#member22 details[data-team-fee039]:visible")
    expect(detail.get_by_text("月謝を読み込めませんでした。", exact=False)).to_be_visible()
    detail.get_by_role("button", name="もう一度読み込む", exact=True).click()
    current = detail.locator("[data-fee-month='2026-12-01']")
    expect(current.get_by_text("12,000円")).to_be_visible()
    expect(current.get_by_text("兄弟割", exact=True)).to_be_visible()
    expect(current.get_by_text("−1,500円", exact=True)).to_be_visible()
    expect(current.get_by_text("13,500円", exact=True)).to_be_visible()
    expect(current.get_by_text("コーチの支払い確認はまだです")).to_be_visible()
    expect(current.get_by_text("2026年12月20日")).to_be_visible()
    expect(current.get_by_text("支払い期限を過ぎています。", exact=False)).to_have_count(0)
    previous = detail.locator("[data-fee-month='2026-11-01']")
    expect(previous.locator("time")).to_have_text("2026年11月20日")
    expect(previous.get_by_text("兄弟割", exact=True)).to_have_count(0)
    expect(previous.get_by_text("支払い期限を過ぎています。")).to_have_count(0)
    for card in (current, previous):
        expect(card.get_by_text("すでに支払った方：払い直さず、コーチの確認をお待ちください。", exact=True)).to_be_visible()
        expect(card.get_by_text("まだ支払っていない方：金額と期限を確認し、表示の方法でお支払いください。", exact=True)).to_be_visible()
    early_due = detail.locator("[data-fee-month='2027-02-01']")
    expect(early_due.locator("time")).to_have_text("2026年12月28日")
    expect(early_due.get_by_text("今月分とは別の請求です。いつ支払うかは、期限とチームの案内をご確認ください。", exact=False)).to_be_visible()
    assert_unknown_deadline(detail.locator("[data-fee-month='2026-09-01']"))
    assert_future_guidance(detail)
    expect(detail.get_by_text("14,000円")).not_to_be_visible()
    detail.get_by_text("過去の月謝（1件）").click()
    expect(detail.get_by_text("14,000円")).to_be_visible()
    api.paid = True
    refresh = detail.get_by_role("button", name="月謝の状況を更新")
    refresh.click()
    expect(current.get_by_text("支払い確認済み")).to_be_visible()
    expect(current.get_by_text("まだ支払っていない方：", exact=False)).to_have_count(0)
    expect(refresh).to_be_focused()
    expect(detail.get_by_role("status")).to_have_text("月謝の表示を更新しました。")
    expect(detail.get_by_text("14,000円")).to_be_visible()
    expect(detail.get_by_text("15,000円")).to_be_visible()
    api.first_error = True
    refresh.click()
    expect(detail.get_by_text("月謝を読み込めませんでした。", exact=False)).to_be_visible()
    expect(detail.get_by_text("14,000円")).to_have_count(0)
    retry = detail.get_by_role("button", name="もう一度読み込む", exact=True)
    expect(retry).to_be_focused()
    retry.click()
    expect(detail.get_by_text("14,000円")).to_be_visible()
    expect(detail.get_by_text("15,000円")).to_be_visible()
    expect(refresh).to_be_focused()
    api.hold = True
    with page.expect_request(lambda req: "/monthly_fees?" in req.url):
        refresh.click()
    expect(detail.get_by_text("月謝を読み込んでいます…")).to_be_visible()
    picker = page.get_by_label("表示するお子さん")
    picker.select_option("sibling")
    expect(detail.get_by_text("10,000円")).to_be_visible()
    expect(detail.get_by_text("現金手渡し")).to_be_visible()
    expect(detail.get_by_text("期限なし")).to_be_visible()
    expect(detail.get_by_text("支払い不要（免除）", exact=True)).to_be_visible()
    expect(detail.locator(".fee-amount-v1")).to_have_text("免除になった月謝：10,000円")
    expect(detail.get_by_text("まだ支払っていない方：", exact=False)).to_have_count(0)
    assert len(api.held) == 1
    with page.expect_response(lambda res: "/monthly_fees?" in res.url):
        api.finish_held()
    expect(page.get_by_text("99,999円")).to_have_count(0)
    expect(page.get_by_text("12,000円")).to_have_count(0)
    api.hold = False
    picker.select_option("a")
    expect(current.get_by_text("支払い確認済み")).to_be_visible()
    expect(detail.locator("details[data-fee-group][open]")).to_have_count(0)
    picker.select_option("sibling")
    expect(detail.get_by_text("10,000円")).to_be_visible()
    expect(detail.get_by_text("兄弟割", exact=True)).to_have_count(0)
    api.sibling_link_active = False
    detail.get_by_role("button", name="月謝の状況を更新").click()
    expect(detail.get_by_text("表示できる月謝はありません。", exact=False)).to_be_visible()
    expect(page.get_by_text("10,000円")).to_have_count(0)
    page.locator("#homeTab45").click()
    expect(detail).to_have_count(0)
    page.locator("#logout20").click()
    expect(page.locator("#login20")).to_be_visible()
    expect(page.locator("[data-fee-month]")).to_have_count(0)
    assert set(api.reads) == {"a", "sibling"}
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    page.close()


def test_legacy(browser, base):
    page = browser.new_page(service_workers="block")
    api = ParentFeeApi()
    api.legacy = True
    api.first_error = False
    attach(page, base, api)
    open_home(page, base)
    page.get_by_role("button", name="月謝の確認", exact=True).click()
    detail = page.locator("#member22 details[data-team-fee039]:visible")
    expect(detail.get_by_text("12,000円")).to_be_visible()
    expect(detail.get_by_text("兄弟割", exact=True)).to_have_count(0)
    assert api.field_reads == [True, False]
    api.access_error = True
    detail.get_by_role("button", name="月謝の状況を更新").click()
    expect(detail.get_by_text("月謝を読み込めませんでした。", exact=False)).to_be_visible()
    expect(detail.get_by_text("12,000円")).to_have_count(0)
    assert api.field_reads == [True, False, True]
    page.close()


def test_hidden(browser, base, role, hide_fees):
    page = browser.new_page(service_workers="block")
    api = ParentFeeApi(role, hide_fees)
    attach(page, base, api)
    page.goto(base + "/index.html")
    expect(page.get_by_role("button", name="月謝の確認", exact=True)).to_have_count(0)
    open_home(page, base)
    expect(page.get_by_role("button", name="月謝の確認", exact=True)).to_have_count(0)
    page.locator("#recordsTab49").click()
    expect(page.locator("[data-team-fee039]:visible")).to_have_count(0)
    assert not api.reads
    page.close()


def assert_unknown_deadline(card):
    expect(card.get_by_text("期限を確認できません", exact=True)).to_be_visible()
    expect(card.get_by_text("期限なし", exact=True)).to_have_count(0)
    expect(card.get_by_text("まだ支払っていない方：支払う前に、コーチにご確認ください。", exact=True)).to_be_visible()
    expect(card.get_by_text("表示の方法でお支払いください。", exact=False)).to_have_count(0)


def assert_future_guidance(root):
    future = root.locator("[data-fee-month='2027-01-01']")
    expect(future).not_to_be_visible()
    summary = root.get_by_text("来月以降の請求（1件）", exact=True)
    expect(summary).to_be_visible()
    summary.click()
    expect(future.locator("time")).to_have_text("2027年1月20日")
    expect(future.get_by_text("今月分とは別の請求です。いつ支払うかは、期限とチームの案内をご確認ください。", exact=False)).to_be_visible()
    expect(future.get_by_text("すでに支払った方：払い直さず、コーチの確認をお待ちください。", exact=True)).to_be_visible()
    expect(future.get_by_text("表示の方法でお支払いください。", exact=False)).to_have_count(0)


def test_demo(browser, base):
    page = browser.new_page(viewport={"width": 320, "height": 844}, has_touch=True,
                            is_mobile=True, service_workers="block")
    seen = []
    page.on("request", lambda req: seen.append(req))
    page.goto(base + "/demo-parent-fees-v1.html")
    page.get_by_role("button", name="月謝の確認").click()
    page.add_style_tag(content="html { font-size: 125%; } body, main { font-size: 1rem; }")
    current = page.locator("[data-fee-month='2026-12-01']")
    expect(current.get_by_text("18,500円")).to_be_visible()
    expect(current.get_by_text("割引前の月謝", exact=True)).to_be_visible()
    expect(current.get_by_text("20,000円", exact=True)).to_be_visible()
    expect(current.get_by_text("−1,500円", exact=True)).to_be_visible()
    expect(page.locator("[data-fee-month='2026-11-01']").get_by_text("すでに支払った方：払い直さず、コーチの確認をお待ちください。", exact=True)).to_be_visible()
    page.get_by_text("過去の月謝（1件）", exact=True).click()
    past = page.locator("[data-fee-month='2026-10-01']")
    for label in ("割引前の月謝", "12,000円", "割引", "−1,000円", "11,000円", "支払い確認済み"):
        expect(past.get_by_text(label, exact=True)).to_be_visible()
    expect(past.get_by_text("兄弟割", exact=True)).to_have_count(0)
    early_due = page.locator("[data-fee-month='2027-02-01']")
    expect(early_due).to_be_visible()
    expect(early_due.locator("time")).to_have_text("2026年12月28日")
    expect(early_due.get_by_text("すでに支払った方：払い直さず、コーチの確認をお待ちください。", exact=True)).to_be_visible()
    expect(early_due.get_by_text("今月分とは別の請求です。", exact=False)).to_be_visible()
    assert_future_guidance(page)
    future = page.locator("[data-fee-month='2027-01-01']")
    page.get_by_role("button", name="月謝の状況を更新").click()
    expect(future).to_be_visible()
    page.get_by_role("button", name="コーチが支払いを確認した場合を見る").click()
    expect(page.locator("[data-fee-month='2026-12-01']").get_by_text("支払い確認済み")).to_be_visible()
    page.get_by_role("button", name="確認を取り消した場合を見る").click()
    expect(page.locator("[data-fee-month='2026-12-01']").get_by_text("コーチの支払い確認はまだです")).to_be_visible()
    page.get_by_role("button", name="読み込みエラーを試す").click()
    page.get_by_role("button", name="もう一度読み込む").click()
    expect(future).to_be_visible()
    page.get_by_label("表示するお子さん").select_option("b")
    expect(current.get_by_text("10,500円", exact=True)).to_be_visible()
    expect(current.get_by_text("12,000円", exact=True)).to_be_visible()
    expect(page.get_by_text("18,500円")).to_have_count(0)
    expect(page.get_by_text("20,000円")).to_have_count(0)
    page.get_by_text("過去の月謝（1件）", exact=True).click()
    waived = page.locator("[data-fee-month='2026-11-01']")
    expect(waived.get_by_text("支払い不要（免除）", exact=True)).to_be_visible()
    expect(waived.locator(".fee-amount-v1")).to_have_text("免除になった月謝：10,000円")
    expect(waived.get_by_text("まだ支払っていない方：", exact=False)).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    page.get_by_label("表示するお子さん").select_option("a")
    expect(future).not_to_be_visible()
    page.get_by_label("表示するお子さん").select_option("c")
    assert_unknown_deadline(current)
    assert all(r.method == "GET" and r.url.startswith(base + "/") for r in seen)
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    page.close()


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        webkit = os.environ.get("SAKURA_TEST_WEBKIT") == "1"
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            for test, args in ((test_parent, ()), (test_legacy, ()), (test_hidden, ("parent", True)),
                               (test_hidden, ("athlete", False)), (test_demo, ())):
                browser = pw.webkit.launch() if webkit else pw.chromium.launch(
                    executable_path=os.environ.get("SAKURA_TEST_CHROMIUM"))
                try:
                    test(browser, base, *args)
                finally:
                    browser.close()
        finally:
            server.shutdown()
        print("PASS: parent fee navigation, states, retry, stale sibling response, logout, visibility, and phone demo")


if __name__ == "__main__":
    main()
