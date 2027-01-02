"""Existing today shortcuts, synthetic three-role normal/large text review."""
from datetime import datetime,timezone
from pathlib import Path
import sys,os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import diary_calendar_browser as dc
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
dc.TEST_TIME=datetime(2026,12,23,7,tzinfo=timezone.utc)
DAY='2026-12-23'

def measure(loc,w,s,name):
    expect(loc).to_be_visible()
    d=loc.evaluate("""e=>{const b=e.getBoundingClientRect(),r=document.createRange();r.selectNodeContents(e);return {text:e.textContent,font:parseFloat(getComputedStyle(e).fontSize),w:b.width,h:b.height,rect:[...r.getClientRects()].filter(x=>x.width>0).map(x=>[x.left-b.left,b.right-x.right,x.top-b.top,b.bottom-x.bottom])}}""")
    print('BASE' if BASE else 'NEW',name,w,s,d,flush=True)
    if BASE:
        assert d['font']<=16.01,d
        if name=='planner':assert d['h']==40,d
    else:
        assert d['font']>=max(16,16*s/100*.875)-.15 and d['h']>=44,d
        assert all(min(row)>=-1.5 for row in d['rect']),d

def run(b,role,w,s):
    p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
    p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
    writes=[]
    def watch(r):
        path=urlsplit(r.url).path
        if path.startswith('/rest/v1/') and (r.method in ('PATCH','DELETE','PUT') or (r.method=='POST' and '/rpc/' not in path)):
            writes.append(path)
    p.on('request',watch)
    a=dc.DiaryCalendarAPI(role);a.parent_shared=True
    cal=dc.fixture(p,a,ROOT,True)
    main=cal.locator('[data-today-schedule-jump-v1]')
    measure(main,w,s,'main '+role)
    day=cal.locator('[data-log-date="'+DAY+'"]')
    expect(day).to_have_attribute('aria-current','date')
    now=day.evaluate("e=>parseFloat(getComputedStyle(e,'::after').fontSize)")
    assert abs(now-.72*16*s/100)<.2,now
    cal.locator('[data-log-date="2026-12-11"]').click()
    main.click()
    expect(day).to_have_attribute('aria-pressed','true')
    list_=cal.locator('.athlete-daily-list-v1')
    lower=cal.locator('[data-today-daily-jump-v1]')
    measure(lower,w,s,'daily '+role)
    first="e=>[...e.querySelectorAll('[data-day]')].find(x=>x.getBoundingClientRect().bottom>e.getBoundingClientRect().top+e.clientTop+1)?.dataset.day"
    list_.evaluate('e=>e.scrollTop=0')
    assert list_.evaluate(first)=='2026-12-01'
    lower.click()
    p.wait_for_function("(day)=>{const e=document.querySelector('.athlete-daily-list-v1');return [...e.querySelectorAll('[data-day]')].find(x=>x.getBoundingClientRect().bottom>e.getBoundingClientRect().top+e.clientTop+1)?.dataset.day===day}",arg=DAY)
    if role=='coach':
        cal.get_by_role('button',name='練習メニュー管理',exact=True).click()
        p.locator('#plannerListToggle99').click()
        planner=p.locator('#plannerToday58');measure(planner,w,s,'planner')
        label=p.locator('.planner-date[aria-current=date]')
        expect(label).to_be_visible()
        size=label.evaluate("e=>({font:parseFloat(getComputedStyle(e,'::after').fontSize),w:e.clientWidth})")
        print('planner badge',size,flush=True)
        assert abs(size['font']-(12 if BASE else max(12,.75*16*s/100)))<.2,size
        p.locator('#menuList23').evaluate('e=>e.scrollTop=0');planner.click()
        p.wait_for_function("(day)=>{const e=document.querySelector('#menuList23');return [...e.querySelectorAll('.planner-day')].find(x=>x.getBoundingClientRect().bottom>e.getBoundingClientRect().top+e.clientTop+1)?.id==='training-day-'+day}",arg=DAY)
    else:
        expect(p.locator('#planner26')).to_be_hidden()
        expect(p.locator('#plannerToday58')).to_be_hidden()
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    p.locator('#logout20').click()
    expect(p.locator('#login20')).to_be_visible()
    expect(cal).to_be_hidden()
    assert not writes,writes
    p.close();print('PASS today exact jump',role,w,s,flush=True)

if __name__=='__main__':
    with sync_playwright() as pw:
        with (pw.webkit.launch() if os.environ['SAKURA_TEST_ENGINE']=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
            for w,s in ((390,100),(320,125),(390,200)):
                for role in ('coach','athlete','parent'):run(b,role,w,s)
