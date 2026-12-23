"""Read-only diary calendar: fixture Auth/REST, no real athlete data or writes."""
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import os,sys,re
from playwright.sync_api import sync_playwright,expect
from training_planner_browser import TrainingApi,login,TEST_TIME,ROOT

class DiaryCalendarAPI(TrainingApi):
    def __init__(self,role):
        super().__init__();self.role=role;self.reads=[];self.fail=False;self.hold=None;self.held=[]
    def respond(self,route):
        req=route.request;u=urlsplit(req.url)
        if u.path=='/rest/v1/training_logs':
            q=parse_qs(u.query)
            assert req.method=='GET'
            if q.get('select')!=['id,athlete_id,log_date,detail,session_kind']:
                return route.fulfill(json=[])
            team=q['team_id'][0];athlete=q['athlete_id'][0]
            assert q['limit']==['200'] and q['order']==['log_date,id']
            self.reads.append((team,athlete,q['and'][0]))
            if self.fail:
                self.fail=False;return route.fulfill(status=403,json={'code':'42501'})
            if team!='eq.fixture-team' or self.role=='parent':return route.fulfill(json=[])
            if self.role=='athlete':assert athlete=='eq.a'
            def entry(id,athlete,kind,day,slot,body,feeling):
                return dict(id=id,athlete_id=athlete,log_date=day,detail=f'【練習種別：{kind}】\n{body}\n\n【選手の感想】\n{feeling}',session_kind=slot)
            rows=[entry('jog','a','ジョグ','2026-12-11','morning','朝のジョグ30分\n詳細A','朝の感想A'),entry('quality','a','ポイント練習','2026-12-11','evening','夕方1000m×3\n詳細B','夕方の感想B'),entry('cross','c','ジョグ','2026-12-11','morning','Cだけの実績','Cだけの感想'),entry('wrong-month','a','ジョグ','2026-11-30','morning','月外の実績','月外の感想')]
            if self.hold==athlete:
                self.held.append((route,rows));return
            # Deliberately inject a wrong-athlete and out-of-month row; client must exclude both too.
            return route.fulfill(json=rows)
        if u.path in ('/rest/v1/diary_parent_grants','/rest/v1/weekly_attendance_090','/rest/v1/athlete_practice_weekdays_090','/rest/v1/athlete_practice_weekdays_105','/rest/v1/practice_absence_090') and req.method=='GET':return route.fulfill(json=[])
        if u.path in ('/rest/v1/rpc/planner_read_120','/rest/v1/rpc/coach_practice_exclusions_118') and req.method=='POST':return route.fulfill(json=[])
        return super().respond(route)

def fixture(page,api,root,beta):
    base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if beta else 'https://example.invalid'
    def intercept(route):
        u=urlsplit(route.request.url)
        if u.hostname and u.hostname.endswith('.supabase.co'):return api.respond(route)
        if f'{u.scheme}://{u.netloc}'==base:
            f=root/(u.path.lstrip('/') or 'index.html')
            if f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
        route.abort()
    page.route('**/*',intercept)
    page.clock.set_fixed_time(TEST_TIME)
    page.goto(base+'/index.html')
    login(page)
    page.locator('#scheduleTab49').click()
    return page.locator('#seasonSchedule037')

def check_coach(b,root,beta):
    page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
    api=DiaryCalendarAPI('coach');cal=fixture(page,api,root,beta)
    picker=cal.get_by_label('選手の表示');expect(picker).to_be_visible()
    assert not api.reads
    picker.select_option('a')
    cell=cal.locator('[data-log-date="2026-12-11"]')
    expect(cell.locator('.bars98 i')).to_have_count(2)
    assert cell.locator('.bars98 i').evaluate_all('nodes=>nodes[0].getBoundingClientRect().right<=nodes[1].getBoundingClientRect().left && nodes[0].getBoundingClientRect().top===nodes[1].getBoundingClientRect().top')
    expect(cell).to_have_attribute('aria-label',re.compile('ジョグ、ポイント練習'))
    cell.click()
    daily=cal.locator('.logs92')
    expect(daily.locator('[data-diary-calendar-entry]')).to_have_count(2)
    expect(daily.locator('.tag98')).to_have_text(['ジョグ','ポイント練習'])
    expect(daily.locator('article strong')).to_have_text([re.compile('1部'),re.compile('2部')])
    morning=daily.locator('[data-diary-calendar-entry="jog"]');night=daily.locator('[data-diary-calendar-entry="quality"]')
    expect(morning.locator('summary')).to_contain_text('朝のジョグ30分');expect(night.locator('summary')).to_contain_text('夕方1000m×3')
    expect(morning.get_by_text('朝の感想A')).to_be_hidden()
    morning.locator('summary').click();expect(morning.get_by_text('朝の感想A')).to_be_visible();expect(night.get_by_text('夕方の感想B')).to_be_hidden()
    night.locator('summary').click();expect(night.get_by_text('夕方の感想B')).to_be_visible()
    expect(daily.get_by_text('Cだけの実績')).to_have_count(0)
    expect(daily.get_by_role('button',name='日誌を削除')).to_have_count(0)
    cal.get_by_role('button',name='この日の練習メニューへ').click()
    line=page.locator('#training-day-2026-12-11');expect(line.locator('[data-diary-calendar-entry]')).to_have_count(2)
    line.locator('[data-diary-calendar-entry="quality"] summary').click();expect(line.get_by_text('夕方の感想B')).to_be_visible()
    page.add_style_tag(content='html{font-size:125%}');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    picker.select_option('c');expect(cell.locator('.bars98 i')).to_have_count(1);expect(daily.locator('[data-diary-calendar-entry="cross"] summary')).to_contain_text('Cだけの実績')
    expect(line.locator('[data-diary-calendar-entry="quality"]')).to_have_count(0)
    api.fail=True;picker.select_option('a');expect(daily.get_by_text('練習日誌を取得できませんでした。')).to_be_visible();expect(daily.get_by_text('Cだけの実績')).to_have_count(0)
    daily.get_by_role('button',name='日誌を再取得').click();expect(cell.locator('.bars98 i')).to_have_count(2)
    # A delayed response for A must not reappear after switching to C.
    api.hold='eq.a';picker.select_option('');picker.select_option('a')
    page.wait_for_function("document.querySelector('.logs92') && !document.querySelector('.logs92 [data-diary-calendar-entry]')")
    page.wait_for_timeout(80)
    assert api.held
    picker.select_option('c');expect(daily.locator('[data-diary-calendar-entry="cross"]')).to_have_count(1)
    api.hold=None
    for route,rows in api.held:route.fulfill(json=rows)
    expect(daily.locator('[data-diary-calendar-entry="jog"]')).to_have_count(0)
    picker.select_option('');expect(cell.locator('.bars98 i')).to_have_count(0);expect(line.locator('[data-diary-calendar-entry]')).to_have_count(0)
    page.locator('#team21').select_option('fixture-other-team')
    expect(cal.get_by_label('選手の表示').locator('option')).to_have_text(['全員','別チーム選手'])
    cal.get_by_label('選手の表示').select_option('d')
    expect(cal.locator('[data-diary-calendar-entry]')).to_have_count(0)
    assert api.reads[-1][0:2]==('eq.fixture-other-team','eq.d')
    page.locator('#logout20').click();expect(page.locator('#login20')).to_be_visible();expect(page.locator('[data-diary-calendar-entry]')).to_have_count(0)
    page.close()

def check_athlete(b,root,beta):
    page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');api=DiaryCalendarAPI('athlete');cal=fixture(page,api,root,beta)
    cell=cal.locator('[data-log-date="2026-12-11"]');expect(cell.locator('.bars98 i')).to_have_count(2)
    cell.click();daily=cal.locator('.logs92');expect(daily.locator('[data-diary-calendar-entry]')).to_have_count(2)
    daily.locator('[data-diary-calendar-entry="jog"] summary').click();expect(daily.get_by_text('朝の感想A')).to_be_visible()
    expect(daily.get_by_text('Cだけの実績')).to_have_count(0)
    # Existing writing flow is still offered for the same date; no data write in this test.
    expect(cal.get_by_role('button',name='練習日誌を書く')).to_be_visible()
    panel=cal.locator('.diary-calendar-month-v1');panel.locator('summary').first.click()
    panel.locator('[data-diary-calendar-entry="quality"] summary').click();expect(panel.get_by_text('夕方の感想B')).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.close()

def check_parent(b,root,beta):
    page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');api=DiaryCalendarAPI('parent');cal=fixture(page,api,root,beta)
    cell=cal.locator('[data-log-date="2026-12-11"]');expect(cell).to_be_visible();cell.click()
    expect(cal.locator('[data-diary-calendar-entry]')).to_have_count(0)
    expect(cal.get_by_role('button',name='練習日誌を書く')).to_have_count(0)
    page.close()

if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
    beta='beta' in str(root)
    with sync_playwright() as p:
        with p.chromium.launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if 'SAKURA_TEST_CHROMIUM' in os.environ else {})) as b:
            check_coach(b,root,beta);print('PASS coach calendar + monthly list; scoped reads, two sessions, details, failure, logout',flush=True)
            check_athlete(b,root,beta);print('PASS athlete calendar + details + monthly diary + existing write entry',flush=True)
            check_parent(b,root,beta);print('PASS parent restrictions unchanged',flush=True)
