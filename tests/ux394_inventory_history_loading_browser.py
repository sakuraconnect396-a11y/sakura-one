"""Synthetic stock-history delayed read, retry, authorization and logout."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.calls=[];self.holds=[];self.hold=True;self.fail=False;self.inventory_reads=[];self.writes=[];self.stock=5
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path in ('/rest/v1/club_trial_links_042','/rest/v1/club_trial_applications_042'):
   assert self.role=='coach' and m=='GET';return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/club_analytics_043':
   assert self.role=='coach';return r.fulfill(json=dict(members=dict(active=2,paused=0,graduated=0,withdrawn=0),cohort=None,sources=[],monthly_fee_estimate=None))
  if u.path=='/rest/v1/club_inventory_044':
   assert self.role=='coach' and m=='GET';team=q['team_id'][0][3:];self.inventory_reads.append(team)
   return r.fulfill(json=[dict(id='same-item',name=('架空別チーム品' if team!='fixture-team' else '架空ウェア'),variant='M',kind='wear',stock=self.stock if team=='fixture-team' else 5),dict(id='item2',name='架空備品',variant='',kind='equipment',stock=2)] if q.get('offset')==['0'] else [])
  if u.path=='/rest/v1/club_inventory_movements_044':
   assert self.role=='coach' and m=='GET' and q['limit']==['30']
   team=q['team_id'][0][3:];item=q['item_id'][0][3:];self.calls.append((team,item))
   rows=[dict(recorded_at='2026-12-09T03:00:00Z',reason='receipt',quantity=5,operation_id='a'),dict(recorded_at='2026-12-10T03:00:00Z',reason='sale',quantity=-1,operation_id='b')]
   if team=='fixture-team' and item=='same-item' and self.writes:rows.insert(0,dict(recorded_at='2026-12-11T03:00:00Z',reason='receipt',quantity=1,operation_id='new'))
   if self.fail:self.fail=False;return r.fulfill(status=503,json={})
   if self.hold:self.holds.append((r,rows));return
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/record_club_inventory_044':
   d=r.request.post_data_json;assert self.role=='coach' and m=='POST' and d['t']=='fixture-team' and d['i']=='same-item' and d['q']==1 and d['r']=='receipt' and len(d['o'])==36
   self.writes.append(d);self.stock+=1;return r.fulfill(json=True)
  return super().respond(r)
def wait(p,cond):
 for _ in range(100):
  if cond():return
  p.wait_for_timeout(25)
 assert cond()
def open_trial(p):
 p.locator('#adminTab51').click()
 trial=p.locator('#clubTrial042');expect(trial).to_be_visible()
 if not trial.evaluate('e=>e.open'):trial.locator(':scope>summary').click()
 inventory=trial.locator('details').filter(has=p.get_by_text('ウェア・物販・備品の在庫',exact=True))
 expect(inventory).to_be_visible()
 if not inventory.evaluate('e=>e.open'):inventory.locator(':scope>summary').click()
 return trial,inventory
def history(inv,name):
 return inv.locator('article').filter(has_text=name).locator('details')
def run(b,role,w,s):
 p=b.new_page(viewport=dict(width=w,height=844),is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#adminTab51')).to_be_hidden();expect(p.locator('#clubTrial042')).to_be_hidden()
  p.locator('#recordsTab49').click();p.locator('#manageTab45').click()
  assert not a.inventory_reads and not a.calls and not a.writes
  p.locator('#logout20').click();p.close();print('PASS member inventory not exposed',role,w,s,flush=True);return
 trial,inv=open_trial(p);h=history(inv,'架空ウェア');expect(h).to_be_visible()
 assert not a.calls
 h.locator(':scope>summary').click();wait(p,lambda:len(a.holds)==1)
 # Separate toggle deliveries while the first real fixture response is held.
 h.locator(':scope>summary').click();expect(h).not_to_have_attribute('open','');p.wait_for_timeout(100)
 h.locator(':scope>summary').click();expect(h).to_have_attribute('open','')
 if BASE:wait(p,lambda:len(a.holds)==2)
 else:p.wait_for_timeout(250);assert len(a.holds)==1
 count=len(a.holds)
 for r,rows in a.holds:r.fulfill(json=rows)
 expect(h.locator('ul')).to_have_count(2 if BASE else 1)
 expect(h.locator('li')).to_have_count(4 if BASE else 2)
 print('BASE' if BASE else 'NEW','history GET',count,'display rows',h.locator('li').count(),w,s,flush=True)
 assert not a.writes
 h.locator(':scope>summary').click();h.locator(':scope>summary').click();p.wait_for_timeout(150);assert len(a.calls)==count
 # Explicit failure keeps no fake history; reopening retries once.
 a.hold=False;a.fail=True;h2=history(inv,'架空備品');h2.locator(':scope>summary').click()
 expect(trial.get_by_text('入出庫履歴を取得できませんでした。',exact=True)).to_be_visible()
 expect(h2.locator('li')).to_have_count(0)
 h2.locator(':scope>summary').click();p.wait_for_timeout(100);h2.locator(':scope>summary').click()
 expect(h2.locator('li')).to_have_count(2)
 assert a.calls[-2:]==[('fixture-team','item2')]*2
 # One intentional synthetic stock increase invalidates the old mounted card;
 # the next opening reads fresh history with the one new movement.
 card=inv.locator('article').filter(has_text='架空ウェア')
 card.get_by_label('在庫の変更理由').select_option('receipt')
 card.get_by_label('増減数（減らす場合はマイナス）').fill('1')
 card.get_by_role('button',name='在庫を更新').click()
 expect(card).to_contain_text('在庫 6点');assert len(a.writes)==1
 h=history(inv,'架空ウェア');expect(h.locator('li')).to_have_count(0)
 h.locator(':scope>summary').click();expect(h.locator('li')).to_have_count(3)
 # Pending old team history is not rendered in the new team, even with same item id.
 p.locator('#team21').select_option('fixture-other-team')
 trial,inv=open_trial(p);other=history(inv,'架空別チーム品');expect(other).to_be_visible()
 a.hold=True;a.holds=[];other.locator(':scope>summary').click();wait(p,lambda:len(a.holds)==1)
 p.locator('#team21').select_option('fixture-team')
 trial,inv=open_trial(p);new=history(inv,'架空ウェア');expect(new).to_be_visible()
 route,rows=a.holds[0];route.fulfill(json=rows);p.wait_for_timeout(150)
 expect(new.locator('li')).to_have_count(0);assert a.calls[-1]==('fixture-other-team','same-item')
 new.locator(':scope>summary').click();wait(p,lambda:len(a.holds)==2)
 p.locator('#logout20').click();route,rows=a.holds[-1];route.fulfill(json=rows);expect(p.locator('#clubTrialBody042')).to_be_empty()
 assert len(a.writes)==1 and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS inventory retry, scope, late logout',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w,s in ((320,125),(390,200)):run(b,role,w,s)
