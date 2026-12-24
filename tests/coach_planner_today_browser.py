"""Direct coach login→home→schedule regression with synthetic data, no writes."""
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,login,ROOT

def check(b,root,day):
    page=b.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,service_workers='block')
    api=DiaryCalendarAPI('coach')
    base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'beta' in str(root) else 'https://example.invalid'
    def intercept(route):
        u=urlsplit(route.request.url)
        if u.hostname and u.hostname.endswith('.supabase.co'):return api.respond(route)
        if f'{u.scheme}://{u.netloc}'==base:
            f=root/(u.path.lstrip('/') or 'index.html')
            if f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
        route.abort()
    page.route('**/*',intercept)
    page.clock.set_fixed_time(datetime(2026,12,day,6,tzinfo=timezone.utc))
    page.goto(base+'/index.html');login(page)
    listing=page.locator('#menuList23')
    today=f'2026-12-{day:02}'
    expect(listing.locator('.planner-day')).to_have_count(31)
    expect(listing).to_be_hidden() # initial menu data fetched before schedule is visible
    page.locator('#scheduleTab49').click()
    cal=page.locator('#seasonSchedule037')
    expect(cal).to_be_visible()
    expect(listing).to_be_hidden()
    teamDays=cal.get_by_role('region',name='月の日別練習メニュー（全体）')
    expect(teamDays).to_be_visible()
    expect(teamDays.locator('[data-day]')).to_have_count(31)
    expect(cal.get_by_text('チーム共通の予定・練習メニュー（実績ではありません）')).to_be_visible()
    firstTeam="el=>[...el.querySelectorAll('[data-day]')].find(row=>row.getBoundingClientRect().bottom>el.getBoundingClientRect().top+el.clientTop+1)?.dataset.day"
    assert teamDays.evaluate(firstTeam)==today
    teamDays.evaluate('el=>el.scrollTop=0')
    assert teamDays.evaluate(firstTeam)=='2026-12-01'
    teamDays.evaluate('el=>el.scrollTop=el.scrollHeight')
    assert teamDays.locator('[data-day="2026-12-31"]').evaluate("el=>el.getBoundingClientRect().top<el.parentElement.getBoundingClientRect().bottom")
    assert not api.reads
    cal.get_by_label('選手の表示').select_option('a')
    expect(teamDays).to_have_count(0)
    diary=cal.get_by_role('region',name='月の日別練習日誌')
    expect(diary).to_be_visible()
    expect(diary.locator('[data-day]')).to_have_count(31)
    expect(cal.get_by_text('表示月の練習日誌（2件）')).to_be_visible()
    diary.scroll_into_view_if_needed()
    firstDiary="el=>[...el.querySelectorAll('[data-day]')].find(row=>row.getBoundingClientRect().bottom>el.getBoundingClientRect().top+el.clientTop+1)?.dataset.day"
    assert diary.evaluate(firstDiary)==today
    diary.evaluate('el=>el.scrollTop=0')
    assert diary.evaluate(firstDiary)=='2026-12-01'
    cal.get_by_role('button',name='日別一覧の今日へ').click()
    assert diary.evaluate(firstDiary)==today
    # The secondary menu calendar is now accessible only by opening management.
    cal.get_by_role('button',name='練習メニュー管理',exact=True).click()
    expect(cal).to_be_visible()
    expect(cal.locator('.schedule-grid037')).to_be_visible()
    expect(listing).to_be_visible()
    expect(listing.locator('.planner-day:visible')).to_have_count(1)
    expect(listing.locator('.planner-day:visible')).to_have_id('training-day-'+today)
    expect(listing.locator('[data-diary-calendar-entry]')).to_have_count(0)
    cal.locator('[data-log-date="2026-12-11"]').click()
    expect(listing.locator('.planner-day:visible')).to_have_id('training-day-2026-12-11')
    expect(cal.locator('.schedule-grid037')).to_be_visible()
    cal.locator('[data-log-date="'+today+'"]').click()
    expect(listing.locator('.planner-day:visible')).to_have_id('training-day-'+today)
    page.locator('#plannerListToggle99').click()
    expect(listing.locator('.planner-day:visible')).to_have_count(31)
    expect(cal.locator('.schedule-grid037')).to_be_visible()
    listing.scroll_into_view_if_needed()
    first="el=>[...el.querySelectorAll('.planner-day')].find(row=>row.getBoundingClientRect().bottom>el.getBoundingClientRect().top+el.clientTop+1)?.id"
    page.wait_for_timeout(200)
    observed=listing.evaluate(first)
    print(f'day={day}: direct schedule first visible date {observed}',flush=True)
    assert observed=='training-day-'+today
    assert listing.evaluate("el=>el.scrollHeight>el.clientHeight")
    listing.evaluate('el=>el.scrollTop=0')
    assert listing.evaluate(first)=='training-day-2026-12-01'
    listing.evaluate('el=>el.scrollTop=el.scrollHeight')
    assert listing.locator('#training-day-2026-12-31').evaluate("el=>el.getBoundingClientRect().top<el.parentElement.getBoundingClientRect().bottom")
    page.locator('#plannerToday58').click()
    page.wait_for_function("(target)=>{const el=document.querySelector('#menuList23');return [...el.querySelectorAll('.planner-day')].find(row=>row.getBoundingClientRect().bottom>el.getBoundingClientRect().top+el.clientTop+1)?.id===target}",arg='training-day-'+today)
    page.locator('#calendarBack98').click()
    expect(cal).to_be_visible()
    expect(listing).to_be_hidden()
    expect(diary).to_be_visible()
    page.locator('#homeTab45').click();page.locator('#scheduleTab49').click()
    expect(cal).to_be_visible()
    expect(listing).to_be_hidden()
    cal.get_by_role('button',name='練習メニュー管理',exact=True).click()
    expect(cal).to_be_visible();expect(listing).to_be_visible()
    expect(listing.locator('.planner-day:visible')).to_have_count(1)
    page.locator('#plannerListToggle99').click()
    expect(listing.locator('.planner-day:visible')).to_have_count(31)
    page.wait_for_function("(target)=>{const el=document.querySelector('#menuList23');return [...el.querySelectorAll('.planner-day')].find(row=>row.getBoundingClientRect().bottom>el.getBoundingClientRect().top+el.clientTop+1)?.id===target}",arg='training-day-'+today)
    page.locator('#plannerPrev26').click()
    expect(listing.locator('#training-day-2026-11-01')).to_have_count(1)
    assert listing.evaluate(first)=='training-day-2026-11-01'
    page.locator('#plannerNext26').click()
    expect(listing.locator('#training-day-'+today)).to_have_count(1)
    page.wait_for_function("(target)=>{const el=document.querySelector('#menuList23');return [...el.querySelectorAll('.planner-day')].find(row=>row.getBoundingClientRect().bottom>el.getBoundingClientRect().top+el.clientTop+1)?.id===target}",arg='training-day-'+today)
    page.close()
if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
    with sync_playwright() as p:
        with p.chromium.launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if 'SAKURA_TEST_CHROMIUM' in os.environ else {})) as b:
            for day in (23,31):check(b,root,day)
