"""Critical holiday/competition/closure labels respect large text, all synthetic."""
from pathlib import Path
from datetime import datetime,timezone
import os,sys
from playwright.sync_api import sync_playwright,expect
from beta251_calendar_event_preview_browser import PreviewAPI,Store,event
import diary_calendar_browser as dc
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
dc.TEST_TIME=datetime(2026,12,25,0,tzinfo=timezone.utc)
def metric(loc,role,width,scale,label):
 expect(loc).to_be_visible()
 d=loc.evaluate("""e=>{const b=e.closest('button').getBoundingClientRect(),r=document.createRange();r.selectNodeContents(e);return {font:parseFloat(getComputedStyle(e).fontSize),root:parseFloat(getComputedStyle(document.documentElement).fontSize),text:e.textContent,cell:b.width,lines:[...r.getClientRects()].filter(z=>z.width>0).map(z=>[z.left-b.left,b.right-z.right,z.top-b.top,b.bottom-z.bottom]),color:getComputedStyle(e).color}}""")
 print('BASE' if BASE else 'NEW',role,width,scale,label,d,flush=True)
 if BASE:
  if label in ('大会','中止'):assert d['font']<=11
  if label=='休み':assert d['font']==11
  if label.startswith('祝日') and scale==200:assert d['font']<=15
 else:
  assert d['font']>=.7*d['root']-.2,(label,d)
  assert all(min(line)>=-1.5 for line in d['lines']),d
 return d
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 p.set_default_timeout(8000);s=Store()
 close=event('closed','架空年末年始休業','2027-01-01','2027-01-02',kind='other');close.update(calendar_closure=True,attendance_required=False)
 race=event('race','架空祝日の大会','2027-02-23')
 cancel=event('cancel','架空中止大会','2027-02-22',cancelled=True)
 s.events={e['id']:e for e in (close,race,cancel)};s.rosters={'closed':set(),'race':{'a'},'cancel':set()}
 a=PreviewAPI(role,s);a.parent_shared=True;cal=dc.fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 cal.get_by_role('button',name='翌月',exact=True).click();grid=cal.locator('.schedule-grid037');cell=lambda date:grid.locator('[data-log-date="'+date+'"]')
 holiday=cell('2027-01-11');expect(holiday.locator('[data-calendar-note245=holiday]')).to_have_text('成人の日')
 metric(holiday.locator('[data-calendar-note245=holiday]'),role,width,scale,'祝日')
 expect(holiday).to_have_css('background-color','rgb(252, 227, 232)')
 if role=='coach':
  d=cell('2027-01-01').locator('.break-label100');expect(d).to_have_text('休み');metric(d,role,width,scale,'休み')
  expect(cell('2027-01-02')).not_to_have_attribute('data-public-holiday249','true')
 cal.get_by_role('button',name='翌月',exact=True).click()
 d=cell('2027-02-23');expect(d.locator('.meetDay187')).to_have_text('大会');metric(d.locator('.meetDay187'),role,width,scale,'大会')
 expect(d.locator('[data-calendar-note245=holiday]')).to_have_text('天皇誕生日');metric(d.locator('[data-calendar-note245=holiday]'),role,width,scale,'祝日')
 if role!='parent':
  c=cell('2027-02-22').locator('.meetDay187');expect(c).to_have_text('中止');metric(c,role,width,scale,'中止')
 d.locator('[data-preview-title251]').tap();expect(cal.locator('[data-calendar-meets187]').get_by_text('架空祝日の大会',exact=True)).to_be_visible()
 if role!='coach':
  panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope>summary').click()
  panel.get_by_label('表示する日付').fill('2027-02-23')
  fam=panel.locator('[data-family-day="2027-02-23"]');h=fam.locator('[data-calendar-note245=holiday]');expect(h).to_have_text('天皇誕生日');metric(h,role,width,scale,'祝日(出欠)')
  fam.tap();expect(panel.get_by_text('祝日・休日：天皇誕生日',exact=False).first).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not s.posts and not s.calls
 p.close();print('PASS scope, card bounds, detail, no writes',role,width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for width,scale in ((320,125),(390,200)):run(b,role,width,scale)
