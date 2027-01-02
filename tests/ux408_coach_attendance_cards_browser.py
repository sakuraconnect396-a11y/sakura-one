"""Synthetic coach attendance cards: explicit status, large text, both surfaces."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from ux378_coach_home_time_order_browser import API as Base,ROOT,fixture,TODAY
OLD='--baseline' in sys.argv

class API(Base):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if self.role=='coach' and u.path=='/rest/v1/practice_absence_090' and 'athletes(name)' in q.get('select',[''])[0]:
   return r.fulfill(json=[dict(practice_date=TODAY,athlete_id='b',athletes=dict(name='架空欠席B'),reason='学校行事')])
  if self.role=='coach' and u.path=='/rest/v1/athlete_locations' and q.get('select')==['athlete_id,location_id']:
   return r.fulfill(json=[dict(athlete_id='b',location_id='site-A')])
  if self.role=='coach' and u.path=='/rest/v1/rpc/coach_regular_practice_counts_v1':
   return r.fulfill(json=[dict(site_id='site-A',practice_date=TODAY,attending_count=123,absent_count=1,ambiguous_count=0)])
  return super().respond(r)

def inspect(card):
 return card.evaluate("""e=>{const b=e.getBoundingClientRect(),g=e.parentElement;
 const ranges=[...e.children].flatMap(n=>{const r=document.createRange();r.selectNodeContents(n);return [...r.getClientRects()].filter(x=>x.width>0).map(x=>[x.left-b.left,b.right-x.right,x.top-b.top,b.bottom-x.bottom])});
 return {color:getComputedStyle(e).color,bg:getComputedStyle(e).backgroundColor,fonts:[...e.children].map(n=>parseFloat(getComputedStyle(n).fontSize)),w:b.width,h:b.height,cols:getComputedStyle(g).gridTemplateColumns,range:ranges}}""")

def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 home=p.locator('.coachToday103')
 if role!='coach':
  expect(home).to_have_count(0);expect(p.locator('#coachDaily136')).to_be_hidden();expect(p.locator('[data-attendance-status408]')).to_have_count(0)
  assert not a.home_reads and not a.writes;p.close();print('PASS other role no coach data',role,w,s,flush=True);return
 for name in ('home','manage'):
  if name=='manage':
   p.locator('#adminTab51').click();p.locator('#staffDashboard040>summary').click()
  box=home if name=='home' else p.locator('#coachDaily136 .homeCard52').filter(has=p.get_by_role('heading',name='出欠・欠席連絡',exact=True))
  expect(box.get_by_label('出欠を確認する日')).to_have_value(TODAY)
  def group(title):return box.get_by_role('heading',name=title,exact=False).locator('xpath=following-sibling::*[1]')
  weekly=group('曜日指定の欠席連絡')
  expect(weekly).to_have_class('homeStats52 weekly104')
  absent=weekly.locator('button');expect(absent).to_contain_text('1名');expect(absent).to_contain_text('理由を見る')
  configured=group('午前の追加練習')
  count=configured.locator(':scope > div');expect(count).to_contain_text('参加予定');expect(count).to_contain_text('123名')
  event=group('朝練習A')
  expect(event.locator(':scope > *')).to_have_count(2);expect(event.locator('button')).to_contain_text('1名');expect(event.get_by_text('未定',exact=True)).to_have_count(0)
  camp=group('朝練習B');expect(camp.locator(':scope > *')).to_have_count(3);expect(camp.get_by_text('未定',exact=True)).to_be_visible()
  m=inspect(absent);c=inspect(count);e=inspect(event.locator('button'))
  print('OLD' if OLD else 'NEW',name,w,s,'weekly',m,'configured',c,'ordinary',e,flush=True)
  if OLD:
   assert m['fonts'][0]==(14 if name=='home' else 12),m
   if name=='home':assert m['bg']=='rgb(232, 247, 239)',m
  else:
   assert m['bg']==e['bg']=='rgb(255, 240, 245)' and m['color']==e['color']=='rgb(161, 11, 67)',(m,e)
   assert c['bg']=='rgb(232, 247, 239)' and c['color']=='rgb(16, 99, 73)',c
   assert abs(m['fonts'][0]-.875*16*s/100)<.2 and abs(m['fonts'][2]-.75*16*s/100)<.2,m
   assert m['fonts'][1]>=1.125*16*s/100-.2,m
   for d in (m,c,e):
    assert min(x for row in d['range'] for x in row)>=-2 and d['h']>=44,d
   assert len(m['cols'].split())==len(c['cols'].split())==1 and len(e['cols'].split())==2,(m,c,e)
   expect(absent).to_have_attribute('data-attendance-status408','absent');expect(count).to_have_attribute('data-attendance-status408','attending')
  before=len(a.home_reads);absent.click()
  expect(box.get_by_text('架空欠席B：学校行事')).to_be_visible()
  expect(absent).to_have_attribute('aria-expanded','true')
  if not OLD:assert inspect(absent)['bg']=='rgb(161, 11, 67)'
  absent.click();expect(box.get_by_text('架空欠席B：学校行事')).to_have_count(0)
  expect(absent).to_have_attribute('aria-expanded','false')
  assert len(a.home_reads)==before and not a.writes
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();expect(p.locator('.coachToday103')).to_have_count(0);p.close()
 print('PASS exact status counts, reasons, no extra requests, logout',w,s,flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((390,100),(320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
