"""Read-only diary calendar: fixture Auth/REST, no real athlete data or writes."""
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import os,sys,re
from playwright.sync_api import sync_playwright,expect
from training_planner_browser import TrainingApi,login,TEST_TIME,ROOT

class DiaryCalendarAPI(TrainingApi):
    def __init__(self,role):
        super().__init__();self.role=role;self.reads=[];self.fail=False;self.hold=None;self.held=[];self.parent_shared=False;self.parent_health=False;self.health_fail=False
    def respond(self,route):
        req=route.request;u=urlsplit(req.url)
        # The current app checks archived profiles when the authenticated
        # record view is entered. These fixtures have no former athletes.
        if u.path=='/rest/v1/rpc/former_athlete_archive_v1':
            assert req.method=='POST' and req.post_data_json==dict(p_kind='profiles',p_team=None,p_athlete=None,p_before_date=None,p_before_id=None)
            return route.fulfill(json=[])
        if u.path=='/rest/v1/training_logs':
            q=parse_qs(u.query)
            assert req.method=='GET'
            if not q.get('select',[''])[0].startswith('id,athlete_id,log_date,detail,session_kind'):
                return route.fulfill(json=[])
            detailed='distance_km' in q['select'][0]
            team=q['team_id'][0];athlete=q['athlete_id'][0]
            assert q['limit']==['200'] and q['order']==['log_date,id']
            self.reads.append((team,athlete,q['and'][0]))
            if self.fail:
                self.fail=False;return route.fulfill(status=403,json={'code':'42501'})
            if team!='eq.fixture-team' or (self.role=='parent' and not self.parent_shared):return route.fulfill(json=[])
            if self.role=='athlete':assert athlete=='eq.a'
            def entry(id,athlete,kind,day,slot,body,feeling):
                return dict(id=id,athlete_id=athlete,log_date=day,detail=f'【練習種別：{kind}】\n{body}\n\n【選手の感想】\n{feeling}',session_kind=slot)
            rows=[entry('jog','a','ジョグ','2026-12-11','morning','朝のジョグ30分\n詳細A','朝の感想A'),entry('quality','a','ポイント練習','2026-12-11','evening','夕方1000m×3\n詳細B','夕方の感想B'),entry('cross','c','ジョグ','2026-12-11','morning','Cだけの実績','Cだけの感想'),entry('wrong-month','a','ジョグ','2026-11-30','morning','月外の実績','月外の感想')]
            if detailed:
                rows[0].update(distance_km=0,duration_minutes=30,intensity=5,location_id='fixture-site',team_locations={'name':'架空競技場'},
                    weather='晴',environment={'weather':'sunny','temperature':0},training_metric_values=[{'metric_id':'drill','value':0,'training_metric_definitions':{'label':'流し回数','unit':'回'}},
                    {'metric_id':'duration','value':30,'training_metric_definitions':{'label':'練習時間','unit':'分'}}])
                rows[1].update(distance_km=3.2,intensity=8)
            if self.hold==athlete:
                self.held.append((route,rows));return
            # Deliberately inject a wrong-athlete and out-of-month row; client must exclude both too.
            return route.fulfill(json=rows)
        if u.path=='/rest/v1/rpc/read_health_040' and req.method=='POST':
            payload=req.post_data_json
            if self.health_fail:
                return route.fulfill(status=503,json={'code':'503'})
            if self.role=='parent' and not self.parent_health:return route.fulfill(json=[])
            if payload.get('t')!='fixture-team' or payload.get('a')!='a':return route.fulfill(json=[])
            return route.fulfill(json=[{'id':'jog','field':'diary_fatigue','numeric_value':6},{'id':'jog','field':'diary_sleep','numeric_value':7},
                {'id':'jog','field':'diary_condition','numeric_value':0},{'id':'jog','field':'weight','numeric_value':49},
                {'id':'cross','field':'diary_fatigue','numeric_value':10}])
        if u.path=='/rest/v1/event_attendance' and parse_qs(u.query).get('select')==['team_id,event_id,athlete_id,status']:
            # The configured legacy fallback explicitly reads one athlete's
            # registered attending rows. Dedicated fixture overrides this path.
            if self.role=='coach' and parse_qs(u.query).get('status')==['eq.attending']:
                q=parse_qs(u.query);assert q.get('athlete_id') and q.get('team_id') and q.get('event_id',[""])[0].startswith('in.(')
                return route.fulfill(json=[])
            q=parse_qs(u.query)
            if self.role=='coach' and q.get('event_id',[''])[0].startswith('in.('):
                assert req.method=='GET' and q.get('team_id')==['eq.fixture-team'] and q.get('athlete_id') and q.get('order')==['event_id']
                ids=q['event_id'][0][4:-1].split(',')
                return route.fulfill(json=[dict(team_id='fixture-team',event_id='competition',athlete_id='a',status='attending')] if 'competition' in ids and q['athlete_id']==['eq.a'] else [])
            assert req.method=='GET' and q.get('event_id') and q.get('team_id')==['eq.fixture-team']
            if self.role=='coach':assert 'athlete_id' not in q
            else:assert q.get('athlete_id') in (['eq.a'],['eq.sibling'])
            id=q['event_id'][0][3:]
            return route.fulfill(json=[dict(team_id='fixture-team',event_id=id,athlete_id='a',status='attending')] if id=='competition' and q.get('athlete_id')!=['eq.sibling'] else [])
        if u.path=='/rest/v1/team_events' and req.method=='GET':
            q=parse_qs(u.query)
            if 'calendar_discipline' in q.get('select',[''])[0] and q.get('team_id')==['eq.fixture-team']:
                def race(id,title,date,kind='competition',end=None,cancelled=False):
                    return dict(id=id,title=title,event_type=kind,event_date=date,end_date=end,start_time='09:00:00',end_time=None,location='架空会場',notes='備考',cancelled=cancelled,attendance_required=True,calendar_location_id=None,calendar_closure=False,calendar_discipline='1500m',calendar_goal='4分30秒')
                return route.fulfill(json=[race('competition','明日の架空大会','2026-12-12'),race('cross-month','月をまたぐ架空大会','2026-11-30',end='2026-12-01'),
                     race('cancelled-race','中止の架空大会','2026-12-29',cancelled=True),race('camp','架空合宿','2026-12-09','camp',end='2026-12-11')])
        if u.path in ('/rest/v1/diary_parent_grants','/rest/v1/weekly_attendance_090','/rest/v1/athlete_practice_weekdays_090','/rest/v1/athlete_practice_weekdays_105','/rest/v1/practice_absence_090') and req.method=='GET':return route.fulfill(json=[])
        if u.path in ('/rest/v1/rpc/planner_read_120','/rest/v1/rpc/coach_practice_exclusions_118','/rest/v1/rpc/coach_regular_practice_counts_v1') and req.method=='POST':return route.fulfill(json=[])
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
    teamDays=cal.get_by_role('region',name='月の日別練習メニュー（全体）')
    expect(teamDays).to_be_visible()
    expect(teamDays.locator('[data-day]')).to_have_count(31)
    expect(teamDays.locator('[data-day="2026-12-09"] [data-team-menu-entry] summary').filter(has_text='ジョグ20分')).to_be_visible()
    menu=teamDays.locator('[data-day="2026-12-09"] [data-team-menu-entry]').filter(has_text='ジョグ20分')
    menu.locator('summary').click();expect(menu.locator(':scope > p').filter(has_text='ジョグ20分').last).to_be_visible()
    assert not api.reads
    picker.select_option('a')
    expect(teamDays).to_have_count(0)
    cell=cal.locator('[data-log-date="2026-12-11"]')
    expect(cell.locator('.bars98 i')).to_have_count(2)
    expect(cal.locator('.athlete-daily-list-v1 [data-day]')).to_have_count(31)
    if cal.locator('[data-coach-meet-status260]').count():
        expect(cal.locator('.athlete-meets-v1').get_by_role('heading',name='大会予定（1件）')).to_be_visible()
        expect(cal.locator('[data-meet-event="cross-month"],[data-meet-event="cancelled-race"]')).to_have_count(0)
    else:expect(cal.locator('.athlete-meets-v1').get_by_role('heading',name='大会予定（3件）')).to_be_visible()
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
    for value in ['実走距離：0 km','練習時間：30分','練習場所：架空競技場','練習強度：5/10','練習前疲労度：6/10','体調：0/10','睡眠時間：7','流し回数：0 回']:
        expect(morning.get_by_text(value,exact=True)).to_be_visible()
    expect(morning.get_by_text('練習時間：30分',exact=True)).to_have_count(1)
    expect(morning.get_by_text('49',exact=False)).to_have_count(0)
    expect(morning.get_by_text('練習前疲労度：10/10',exact=True)).to_have_count(0)
    night.locator('summary').click();expect(night.get_by_text('夕方の感想B')).to_be_visible()
    expect(daily.get_by_text('Cだけの実績')).to_have_count(0)
    expect(daily.get_by_role('button',name='日誌を削除')).to_have_count(0)
    cal.get_by_role('button',name='この日の練習メニューへ').click()
    line=page.locator('#training-day-2026-12-11');expect(line.locator('[data-diary-calendar-entry]')).to_have_count(0)
    expect(cal).to_be_visible()
    expect(cal.locator('.schedule-grid037')).to_be_visible()
    planner=page.locator('#menuList23')
    expect(planner.locator('.planner-day:visible')).to_have_count(1)
    expect(planner.locator('.planner-day:visible')).to_have_id('training-day-2026-12-11')
    page.locator('#plannerListToggle99').click()
    expect(planner).to_be_visible()
    page.wait_for_function("document.querySelector('#menuList23').scrollTop>0")
    assert planner.evaluate("x=>[...x.children].find(y=>y.getBoundingClientRect().bottom>x.getBoundingClientRect().top+x.clientTop+1)?.id")=='training-day-2026-12-11'
    planner.evaluate("x=>x.scrollTop=0")
    page.locator('#plannerToday58').click()
    page.wait_for_function("document.querySelector('#menuList23').scrollTop>0")
    assert planner.evaluate("x=>[...x.children].find(y=>y.getBoundingClientRect().bottom>x.getBoundingClientRect().top+x.clientTop+1)?.id")=='training-day-2026-12-11'
    page.locator('#calendarBack98').click();expect(cal).to_be_visible();expect(planner).to_be_hidden()
    cal.locator('.athlete-daily-list-v1 [data-diary-calendar-entry="quality"] summary').click()
    expect(cal.locator('.athlete-daily-list-v1').get_by_text('夕方の感想B')).to_be_visible()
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
    expect(teamDays.locator('[data-day]')).to_have_count(31)
    expect(cal.locator('[data-diary-calendar-entry]')).to_have_count(0)
    page.locator('#team21').select_option('fixture-other-team')
    expect(cal.get_by_label('選手の表示').locator('option')).to_have_text(['全員','別チーム選手'])
    expect(teamDays.locator('[data-day]')).to_have_count(31)
    expect(teamDays.get_by_text('ジョグ20分',exact=False)).to_have_count(0)
    cal.get_by_label('選手の表示').select_option('d')
    expect(cal.locator('[data-diary-calendar-entry]')).to_have_count(0)
    expect(cal.locator('.logs92').get_by_text('この日の日誌はありません。')).to_be_visible()
    assert api.reads[-1][0:2]==('eq.fixture-other-team','eq.d')
    page.locator('#logout20').click();expect(page.locator('#login20')).to_be_visible();expect(page.locator('[data-diary-calendar-entry]')).to_have_count(0)
    page.close()

def check_athlete(b,root,beta):
    page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');api=DiaryCalendarAPI('athlete');cal=fixture(page,api,root,beta)
    cell=cal.locator('[data-log-date="2026-12-11"]');expect(cell.locator('.bars98 i')).to_have_count(2)
    cell.click();daily=cal.locator('.logs92');expect(daily.locator('[data-diary-calendar-entry]')).to_have_count(2)
    daily.locator('[data-diary-calendar-entry="jog"] summary').click();expect(daily.get_by_text('朝の感想A')).to_be_visible()
    expect(daily.get_by_text('Cだけの実績')).to_have_count(0)
    expect(daily.get_by_text('練習前疲労度：6/10',exact=True)).to_be_visible()
    # Existing writing flow is still offered for the same date; no data write in this test.
    expect(cal.get_by_role('button',name='練習日誌を書く')).to_be_visible()
    panel=cal.locator('.diary-calendar-month-v1')
    expect(panel.get_by_role('heading',name='日別の練習日誌（実績）')).to_be_visible()
    listing=panel.get_by_role('region',name='月の日別練習日誌')
    expect(listing.locator('[data-day]')).to_have_count(31)
    expect(listing.locator('[data-day="2026-12-01"]')).to_have_count(1)
    expect(listing.locator('[data-day="2026-12-31"]')).to_have_count(1)
    expect(listing.locator('[data-day="2026-12-11"]')).to_contain_text('今日')
    assert listing.evaluate("x=>x.scrollTop")>0
    assert listing.evaluate("x=>[...x.children].find(y=>y.getBoundingClientRect().bottom>x.getBoundingClientRect().top+1)?.dataset.day")=='2026-12-11'
    panel.locator('[data-diary-calendar-entry="quality"] summary').click();expect(panel.get_by_text('夕方の感想B')).to_be_visible()
    listing.evaluate("x=>x.scrollTop=0")
    expect(listing.locator('[data-day="2026-12-01"]')).to_contain_text('記録なし')
    listing.evaluate("x=>x.scrollTop=x.scrollHeight")
    expect(listing.locator('[data-day="2026-12-31"]')).to_contain_text('—')
    panel.get_by_role('button',name='日別一覧の今日へ').click()
    assert listing.evaluate("x=>[...x.children].find(y=>y.getBoundingClientRect().bottom>x.getBoundingClientRect().top+1)?.dataset.day")=='2026-12-11'
    # The race overview stays separate, with the same events also marked on the calendar.
    meets=cal.locator('.athlete-meets-v1')
    expect(meets.get_by_role('heading',name='大会予定（3件）')).to_be_visible()
    expect(cal.locator('[data-log-date="2026-12-12"] i[data-kind=meet]')).to_have_count(1)
    expect(cal.locator('[data-log-date="2026-12-01"] i[data-kind=meet]')).to_have_count(1)
    expect(meets.locator('[data-meet-event="cross-month"] summary')).to_contain_text('月をまたぐ架空大会')
    expect(meets.locator('[data-meet-event="cancelled-race"] summary')).to_contain_text('中止')
    race=meets.locator('[data-meet-event="competition"]')
    race.locator('summary').click()
    expect(race.get_by_text('出場種目：1500m')).to_be_visible()
    expect(race.get_by_text('目標記録：4分30秒')).to_be_visible()
    expect(race.get_by_role('button',name='欠席を連絡する')).to_be_visible()
    # Calendar navigation must still show exact month lengths and avoid stale logs.
    cal.get_by_role('button',name='翌月',exact=True).click()
    expect(listing.locator('[data-day="2027-01-01"]')).to_have_count(1)
    cal.get_by_role('button',name='翌月',exact=True).click()
    expect(listing.locator('[data-day]')).to_have_count(28)
    expect(listing.locator('[data-day="2027-02-28"]')).to_have_count(1)
    expect(listing.locator('[data-day="2027-02-29"]')).to_have_count(0)
    expect(listing.locator('[data-diary-calendar-entry]')).to_have_count(0)
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.close()

def check_parent(b,root,beta):
    page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');api=DiaryCalendarAPI('parent');cal=fixture(page,api,root,beta)
    baseline=list(api.reads)
    cell=cal.locator('[data-log-date="2026-12-11"]');expect(cell).to_be_visible();cell.click()
    expect(cal.locator('[data-diary-calendar-entry]')).to_have_count(0)
    expect(cal.locator('.athlete-daily-list-v1')).to_have_count(0)
    expect(cal.get_by_role('button',name='練習日誌を書く')).to_have_count(0)
    if beta:
        expect(cal.get_by_text('共有された日誌はありません。選手本人が許可した日誌だけ表示します。')).to_be_visible()
        api.parent_shared=True
        cal.get_by_role('button',name='日誌を更新').click()
        expect(cal.locator('.athlete-daily-list-v1 [data-day]')).to_have_count(31)
        expect(cell.locator('.bars98 i')).to_have_count(2)
        listing=cal.locator('.athlete-daily-list-v1')
        listing.locator('[data-diary-calendar-entry="jog"] summary').click()
        expect(listing.get_by_text('朝の感想A')).to_be_visible()
        expect(listing.get_by_text('実走距離：0 km',exact=True)).to_be_visible()
        expect(listing.get_by_text('練習前疲労度：6/10',exact=True)).to_have_count(0)
        api.parent_health=True
        cal.get_by_role('button',name='日誌を更新').click()
        listing.locator('[data-diary-calendar-entry="jog"] summary').click()
        expect(listing.get_by_text('練習前疲労度：6/10',exact=True)).to_be_visible()
        expect(listing.get_by_text('Cだけの実績')).to_have_count(0)
        expect(cal.get_by_role('button',name='練習日誌を書く')).to_have_count(0)
        expect(cal.get_by_role('button',name='日誌を削除')).to_have_count(0)
        api.parent_shared=False
        cal.get_by_role('button',name='日誌を更新').click()
        expect(cal.locator('.athlete-daily-list-v1')).to_have_count(0)
        expect(cal.get_by_text('朝の感想A')).to_have_count(0)
        expect(cell.locator('.bars98 i')).to_have_count(0)
    else:
        assert api.reads==baseline
    page.close()

if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
    beta='beta' in str(root)
    with sync_playwright() as p:
        with p.chromium.launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if 'SAKURA_TEST_CHROMIUM' in os.environ else {})) as b:
            check_coach(b,root,beta);print('PASS coach calendar + monthly list; scoped reads, two sessions, details, failure, logout',flush=True)
            check_athlete(b,root,beta);print('PASS athlete calendar + details + monthly diary + existing write entry',flush=True)
            check_parent(b,root,beta);print('PASS parent restrictions unchanged',flush=True)
