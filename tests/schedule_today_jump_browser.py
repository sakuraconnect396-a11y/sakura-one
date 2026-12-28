"""Today's shortcut scrolls to the daily diary today row, not the attendance card."""
from datetime import datetime, timezone
from pathlib import Path
import os,sys
from playwright.sync_api import sync_playwright,expect
import diary_calendar_browser as dc

def check(browser,root,beta,role,shared=True,individual=False):
    page=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
    dc.TEST_TIME=datetime(2026,12,23,7,tzinfo=timezone.utc)
    api=dc.DiaryCalendarAPI(role)
    if role=='parent':api.parent_shared=shared
    calendar=dc.fixture(page,api,root,beta)
    if individual:calendar.get_by_label('選手の表示').select_option('a')
    today=calendar.get_by_role('button',name='今日へ',exact=True)
    fallback=calendar.locator('[data-today-schedule-target-v1]')
    entry=calendar.locator('[data-log-date="2026-12-23"]')
    listing=calendar.locator('.athlete-daily-list-v1')
    page.add_style_tag(content='html{font-size:125%}')
    has_list=role!='parent' or (beta and shared)
    target=calendar.locator('.diary-calendar-month-v1') if has_list else fallback
    def jump():
        today.scroll_into_view_if_needed()
        before=page.evaluate('scrollY')
        today.click()
        expect(entry).to_have_attribute('aria-pressed','true')
        expect(target).to_be_focused()
        page.wait_for_function("selector=>{const e=document.querySelector(selector);const r=e.getBoundingClientRect();return r.top>=-4&&r.top<innerHeight-128}",arg='.athlete-daily-list-v1' if has_list else '[data-today-schedule-target-v1]')
        assert page.evaluate('scrollY')>before,(role,before,page.evaluate('scrollY'))
        if has_list:
            first=listing.evaluate("el=>[...el.querySelectorAll('[data-day]')].find(row=>row.getBoundingClientRect().bottom>el.getBoundingClientRect().top+el.clientTop+1)?.dataset.day")
            assert first=='2026-12-23',(role,first)
            row=listing.locator('[data-day="2026-12-23"]')
            assert row.evaluate('el=>{const r=el.getBoundingClientRect();return r.top>=-4&&r.top<innerHeight-128}'),row.evaluate('el=>({row:el.getBoundingClientRect().top,list:el.parentElement.getBoundingClientRect().top,scroll:el.parentElement.scrollTop,height:innerHeight})')
            assert not fallback.evaluate('el=>el===document.activeElement')
        else:expect(listing).to_have_count(0)
    expect(entry).to_have_attribute('aria-pressed','true')
    if listing.is_visible():listing.evaluate('el=>el.scrollTop=0')
    jump() # same month, already today selected, must physically jump
    calendar.locator('[data-log-date="2026-12-11"]').click()
    jump()
    calendar.get_by_role('button',name='前月',exact=True).click()
    expect(calendar.locator('[data-log-date="2026-11-01"]')).to_have_count(1)
    jump()
    calendar.get_by_role('button',name='年間スケジュール',exact=True).click()
    expect(calendar.get_by_role('button',name='4月',exact=True)).to_be_visible()
    jump()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.close()
    print('PASS exact today diary jump (same day, separate day, prior month, annual):',role,shared,individual,flush=True)

if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else dc.ROOT
    with sync_playwright() as pw:
        with pw.chromium.launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if 'SAKURA_TEST_CHROMIUM' in os.environ else {})) as browser:
            for role in ('coach','athlete','parent'):check(browser,root,'beta' in str(root),role)
            check(browser,root,'beta' in str(root),'coach',individual=True)
            check(browser,root,'beta' in str(root),'parent',shared=False)
