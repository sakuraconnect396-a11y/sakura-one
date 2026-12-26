from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs,urlsplit
import os
from playwright.sync_api import expect,sync_playwright
from training_planner_browser import TrainingApi, login
from parent_fees_browser import attach

class FamilyApi(TrainingApi):
    def __init__(self,role,shared):
        super().__init__()
        self.role=role
        self.shared=shared
        self.old_schema=False
        self.member=True
        self.fee_reads=0
    def respond(self,route):
        req=route.request; u=urlsplit(req.url); q=parse_qs(u.query)
        if u.path=="/rest/v1/practice_week_090":
            if req.method=="GET":
                assert q["team_id"]==["eq.fixture-team"] and q["athlete_id"]==["eq.a"]
                if self.old_schema and q.get("select")==["age_band"]:
                    return route.fulfill(status=400,json={"code":"42703"})
                if self.old_schema:
                    return route.fulfill(json=[{k:v for k,v in self.shared.items() if k!="age_band"}])
                return route.fulfill(json=[self.shared] if self.member else [])
            assert req.method=="PATCH" and self.member
            assert q["team_id"]==["eq.fixture-team"] and q["athlete_id"]==["eq.a"]
            if q["revision"]!=["eq."+self.shared["revision"]]:
                return route.fulfill(json=[])
            self.shared.update(req.post_data_json)
            return route.fulfill(json=[self.shared])
        if "/monthly_fees" in u.path or "/fee_courses" in u.path or "/athlete_fee_settings" in u.path:
            self.fee_reads+=1
            assert self.role=="parent","athlete must not request fee amounts"
            return route.fulfill(json=[])
        return super().respond(route)

def opening(browser,base,api):
    page=browser.new_page(viewport={"width":320,"height":740},is_mobile=True,has_touch=True,service_workers="block")
    page.clock.set_fixed_time(datetime(2026,12,23,2,tzinfo=timezone.utc))
    attach(page,base,api)
    page.goto(base+"/index.html");login(page)
    page.locator("#scheduleTab49").click()
    week=page.locator("#seasonSchedule037 .week90")
    expect(week.locator("summary")).to_be_visible()
    if week.get_attribute("open") is None: week.locator("summary").click()
    return page,week

def test(browser,base):
    shared={"team_id":"fixture-team","athlete_id":"a","course":"weekly","days":4,"age_band":None,"revision":"start"}
    aa,pa=FamilyApi("athlete",shared),FamilyApi("parent",shared)
    a,aw=opening(browser,base,aa)
    p,pw=opening(browser,base,pa)
    expect(aw.get_by_label("対象区分")).to_have_value("")
    aw.get_by_label("通い方（必須）").select_option("free")
    aw.get_by_label("対象区分").select_option("elementary")
    aw.get_by_label("火曜",exact=True).check()
    aw.get_by_label("金曜",exact=True).check()
    aw.get_by_role("button",name="曜日を保存").click()
    expect(aw.locator("summary")).to_contain_text("フリー・小学生")
    assert shared["age_band"]=="elementary" and shared["days"]==36
    # Parent has an older view; reload the source row, not a second record.
    pw.get_by_role("button",name="曜日と出欠を再取得").click()
    expect(pw.locator("summary")).to_contain_text("フリー・小学生")
    if pw.get_attribute("open") is None:pw.locator("summary").click()
    expect(pw.get_by_label("対象区分")).to_have_value("elementary")
    pw.get_by_label("通い方（必須）").select_option("weekly")
    pw.get_by_label("対象区分").select_option("secondary_plus")
    pw.get_by_label("火曜",exact=True).check()
    pw.get_by_role("button",name="曜日を保存").click()
    expect(pw.locator("summary")).to_contain_text("週1・中学生以上")
    aw.locator("summary").click()
    aw.get_by_role("button",name="曜日と出欠を再取得").click()
    expect(aw.locator("summary")).to_contain_text("週1・中学生以上")
    # Older database must continue showing existing controls, not a broken submit.
    aa.old_schema=True
    if aw.get_attribute("open") is None:aw.locator("summary").click()
    aw.get_by_role("button",name="曜日と出欠を再取得").click()
    expect(aw.locator("summary")).to_contain_text("週1・火")
    if aw.get_attribute("open") is None:aw.locator("summary").click()
    expect(aw.get_by_label("対象区分")).to_have_count(0)
    expect(aw.get_by_text("この環境では対象区分の設定をまだ利用できません。")).to_be_visible()
    expect(aw.get_by_label("通い方（必須）")).to_have_value("weekly")
    assert aa.fee_reads==0
    p.close();a.close()

def demo(browser,base):
    page=browser.new_page(viewport={"width":320,"height":740},is_mobile=True,has_touch=True)
    page.goto(base+"/demo-family-course-age-v1.html")
    page.add_style_tag(content="html{font-size:125%}")
    expect(page.get_by_text("10,000円（12月分）")).to_have_count(0)
    page.get_by_label("通い方（必須）").select_option("free")
    page.get_by_label("対象区分").select_option("secondary_plus")
    page.get_by_label("火曜",exact=True).check()
    page.get_by_label("金曜",exact=True).check()
    page.get_by_role("button",name="曜日を保存").click()
    page.get_by_role("button",name="保護者画面").click()
    expect(page.get_by_label("通い方（必須）")).to_have_value("free")
    expect(page.get_by_label("対象区分")).to_have_value("secondary_plus")
    expect(page.get_by_text("10,000円（12月分）")).to_be_visible()
    page.get_by_label("対象区分").select_option("elementary")
    page.get_by_role("button",name="曜日を保存").click()
    page.get_by_role("button",name="選手画面").click()
    expect(page.get_by_label("対象区分")).to_have_value("elementary")
    expect(page.get_by_text("10,000円（12月分）")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    assert page.evaluate("!localStorage.length&&!sessionStorage.length")
    page.close()

if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=root)) as server,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        with pw.chromium.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM")) as browser:
            test(browser,f"http://127.0.0.1:{server.server_port}")
            demo(browser,f"http://127.0.0.1:{server.server_port}")
        server.shutdown()
    print("PASS: independent athlete and guardian screens share course and age, old schema retains prior controls, no athlete fee requests")
