"""Actual records tab, synthetic auth/rest; no real account or writes."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture,login,ROOT

class StaffApi(DiaryCalendarAPI):
    def __init__(self,role):
        super().__init__(role)
        self.staff_reads=[]
    def respond(self,route):
        req=route.request;u=urlsplit(req.url)
        if u.path=='/rest/v1/team_members' and self.role in ('staff','unknown','former','failure'):
            return route.fulfill(json=[{'role':'athlete','teams':None}] if self.role=='former' else [])
        if u.path=='/rest/v1/rpc/former_athlete_archive_v1':
            assert req.method=='POST' and req.post_data_json['p_kind']=='profiles'
            return route.fulfill(json=[])
        if u.path=='/rest/v1/staff_permissions_040':
            assert req.method=='GET' and parse_qs(u.query).get('user_id')==['eq.fixture-user']
            self.staff_reads.append('permissions')
            if self.role=='failure':return route.fulfill(status=503,json={})
            return route.fulfill(json=[{'dashboard_read':False,'feedback_read':True}] if self.role=='staff' else [])
        if u.path in ('/rest/v1/saved_paces','/rest/v1/athlete_goals','/rest/v1/meet_standards','/rest/v1/standard_reviews','/rest/v1/development_milestones') and req.method=='GET':
            return route.fulfill(json=[])
        if u.path=='/rest/v1/rpc/my_wellness_assignments_039':
            self.staff_reads.append('wellness')
            return route.fulfill(json=[])
        if u.path=='/rest/v1/rpc/staff_workspace_040':
            self.staff_reads.append('workspace')
            return route.fulfill(json=[])
        if u.path=='/rest/v1/rpc/staff_threads_040':
            self.staff_reads.append('threads')
            return route.fulfill(json=[])
        return super().respond(route)

def check(b,root,beta):
    page=b.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,service_workers='block')
    api=StaffApi('coach')
    fixture(page,api,root,beta)
    for role in ('coach','athlete','parent','staff','unknown','former','failure'):
        if role!='coach':
            page.locator('#logout20').click()
            expect(page.locator('#login20')).to_be_visible()
            api.role=role;api.staff_reads=[]
            login(page)
        expect(page.locator('#status20')).to_have_text('ログイン・所属情報取得成功')
        page.locator('#recordsTab49').click()
        panel=page.locator('#staffDashboard040')
        if role=='coach':
            expect(panel).to_be_hidden()
            page.locator('#adminTab51').click()
        if role in ('coach','staff'):
            expect(panel).to_be_visible()
            panel.locator(':scope > summary').click()
            panel.get_by_text('担当選手の指導・相談',exact=True).click()
            expect(panel.get_by_text('閲覧できる担当選手はいません。')).to_be_visible()
            assert api.staff_reads==(['permissions'] if role=='staff' else [])+['workspace','threads']
        else:
            expect(panel).to_be_hidden()
            expect(panel.locator('#staffDashboardBody040')).to_be_empty()
            # Even a programmatic toggle must not start a staff request.
            panel.evaluate("el=>el.open=true")
            page.wait_for_timeout(100)
            assert api.staff_reads==(['permissions'] if role in ('unknown','failure') else []), (role,api.staff_reads)
            expect(panel.locator('#staffDashboardBody040')).to_be_empty()
            if role in ('athlete','parent'):
                development=page.locator('#development038')
                expect(development).to_be_visible()
                development.locator(':scope > summary').click()
                development.get_by_role('button',name='目標・大会',exact=True).click()
                expect(development.get_by_label('育成記録のチーム')).to_be_visible()
                expect(development.get_by_text('担当者用のコンディション閲覧',exact=True)).to_have_count(0)
                expect(development.get_by_text('担当者登録用の自分のアカウントID：',exact=False)).to_have_count(0)
        print('PASS',role,flush=True)
    page.close()

if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
    with sync_playwright() as p:
        with p.chromium.launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if 'SAKURA_TEST_CHROMIUM' in os.environ else {})) as b:
            check(b,root,'beta' in str(root))
