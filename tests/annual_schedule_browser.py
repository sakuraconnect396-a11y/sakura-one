"""Annual schedule filters only the five user-defined categories, not the underlying data."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture,ROOT

class AnnualApi(DiaryCalendarAPI):
    def respond(self,route):
        req=route.request;u=urlsplit(req.url);q=parse_qs(u.query)
        if u.path=='/rest/v1/team_events' and req.method=='GET' and 'calendar_discipline' in q.get('select',[''])[0]:
            if q.get('team_id')!=['eq.fixture-team']:return route.fulfill(json=[])
            def event(id,title,date,kind='practice',end=None,closure=False):
                return dict(id=id,title=title,event_type='other' if closure else kind,event_date=date,end_date=end,start_time='09:00:00',end_time=None,location='架空会場',notes=None,cancelled=False,attendance_required=not closure,calendar_location_id=None,calendar_closure=closure,calendar_discipline=None,calendar_goal=None)
            return route.fulfill(json=[
                event('race','架空大会','2026-12-12','competition'),
                event('camp','架空合宿','2026-12-09','camp','2026-12-11'),
                event('joint','合同練習 ／ 架空チーム','2026-12-13'),
                event('new-year','年末年始休み','2026-12-29',end='2027-01-04',closure=True),
                event('bon','お盆休み','2026-08-13',end='2026-08-16',closure=True),
                event('ordinary','通常練習','2026-12-11'),
                event('routine-joint-word','合同練習を意識した通常練習','2026-12-11'),
                event('ordinary-break','練習なし','2026-12-20',closure=True),
                event('meeting','ミーティング','2026-12-19','meeting'),
                event('other','その他予定','2026-12-18','other')])
        if u.path=='/rest/v1/athlete_schedule_entries' and req.method=='GET':
            return route.fulfill(json=[
                dict(id='personal',athlete_id='a',kind='personal',title='架空個人練習',start_date='2026-12-11',end_date='2026-12-11'),
                dict(id='school',athlete_id='a',kind='school_club',title='架空学校部活',start_date='2026-12-11',end_date='2026-12-11'),
                dict(id='personal-race',athlete_id='a',kind='competition',title='個人出場の架空大会',start_date='2026-12-16',end_date='2026-12-16')])
        if u.path=='/rest/v1/training_menus' and req.method=='GET' and 'and' in q:
            return route.fulfill(json=[dict(id='published',training_date='2026-12-11',detail='種別：ジョグ\n合同練習を意識した日々のジョグ',notes=None)])
        return super().respond(route)

def check(b,root,beta,role):
    page=b.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,service_workers='block')
    api=AnnualApi(role);cal=fixture(page,api,root,beta)
    # Wait for data before switching to annual; the selected date was Dec 11.
    if role=='coach':
        expect(cal.get_by_text('チーム共通の予定・練習メニュー（実績ではありません）',exact=True)).to_be_visible()
        expect(cal.get_by_role('region',name='月の日別練習メニュー（全体）').get_by_text('予定 ／ 通常練習 ／ 架空会場',exact=True).filter(visible=True)).to_be_visible()
    cal.get_by_role('button',name='年間スケジュール',exact=True).click()
    expect(cal.get_by_text('大会・合宿・合同練習・年末年始・お盆休みのみを表示します。',exact=False)).to_be_visible()
    for id in ('race','camp','joint','bon'):
        expect(cal.locator('[data-annual-event="'+id+'"]').first).to_be_visible()
    expect(cal.locator('[data-annual-event="new-year"]')).to_have_count(2)
    expect(cal.locator('[data-annual-event="new-year"]').first).to_contain_text('12/29〜01/04')
    expect(cal.locator('[data-annual-event="new-year"]').last).to_contain_text('12/29〜01/04')
    for id in ('ordinary','routine-joint-word','ordinary-break','meeting','other','personal','school','published'):
        expect(cal.locator('[data-annual-event="'+id+'"]')).to_have_count(0)
    if role!='parent':expect(cal.locator('[data-annual-event="personal-race"]')).to_have_count(1)
    assert set(cal.locator('[data-annual-kind]').evaluate_all('es=>es.map(e=>e.dataset.annualKind)'))=={'competition','camp','joint','closure'}
    cal.get_by_role('button',name='12月',exact=True).click()
    expect(cal.locator('.schedule-grid037')).to_be_visible()
    if role=='coach':
        listing=cal.get_by_role('region',name='月の日別練習メニュー（全体）')
        expect(listing.get_by_text('予定 ／ 通常練習 ／ 架空会場',exact=True).filter(visible=True)).to_be_visible()
        expect(listing.get_by_text('合同練習を意識した日々のジョグ' if beta else '予定 ／ 合同練習を意識した日々のジョグ',exact=True).filter(visible=True)).to_be_visible()
    page.close()
    print('PASS annual filter + range + monthly preservation',role,flush=True)
if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
    with sync_playwright() as p:
        with p.chromium.launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if 'SAKURA_TEST_CHROMIUM' in os.environ else {})) as b:
            for role in ('coach','athlete','parent'):check(b,root,'beta' in str(root),role)
