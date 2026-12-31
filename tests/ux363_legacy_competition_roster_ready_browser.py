"""Synthetic actual attendance form: a failed/held roster is not empty."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta186_event_roster_browser as existing

class API(existing.API):
 def __init__(self,role,store):
  super().__init__(role,store);self.mode='hold';self.roster_reads=0;self.held=[];self.empty_posts=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,status'] and q.get('order')==['name,id']:
   assert self.role=='coach' and q['team_id']==['eq.fixture-team']
   self.roster_reads+=1
   if self.mode=='hold':self.held.append(r);return
   if self.mode=='fail':return r.fulfill(status=503,json={})
   rows=[] if self.mode=='empty' else [dict(id='a',name='架空 Ａ',status='active'),dict(id='c',name='架空C',status='active')]
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/team_events' and r.request.method=='POST' and r.request.post_data_json.get('event_type')=='competition' and not r.request.post_data_json.get('id'):
   assert self.role=='coach'
   self.empty_posts.append(r.request.post_data_json)
   return r.fulfill(json=[dict(id='fictional-no-roster')])
  return super().respond(r)
existing.API=API

def form(b,mode='hold'):
 s=existing.Store();p,a,cal=existing.mount(b,'coach',s);a.mode=mode
 panel=p.locator('#eventCreate47');panel.locator(':scope>summary').click()
 f=p.locator('#eventForm47')
 f.locator('[name=title]').fill('架空の大会')
 f.locator('[name=date]').fill('2026-12-18')
 for _ in range(40):
  if a.roster_reads:break
  p.wait_for_timeout(50)
 assert a.roster_reads==1
 return p,a,s,f

def log_out(p):
 p.locator('#logout20').click()
 expect(p.locator('#member22')).to_be_empty()
 p.close()

def coach(b):
 p,a,s,f=form(b);save=f.get_by_role('button',name='予定を登録',exact=True)
 if '--baseline' in sys.argv:
  expect(f.locator('.event-roster186')).to_contain_text('0人を表示')
  save.click()
  for _ in range(40):
   if a.empty_posts:break
   p.wait_for_timeout(50)
  assert len(a.empty_posts)==1 and not s.calls
  assert a.empty_posts[0]['title']=='架空の大会'
  a.mode='fail'
  for pending in a.held:pending.fulfill(status=503,json={})
  p.wait_for_timeout(300)
  p.close();print('BASELINE: held roster looked empty; one event POST with no selected athletes',flush=True);return
 status=f.locator('[data-legacy-roster-status-ux363]')
 expect(status).to_contain_text('一覧を確認中')
 expect(f.locator('.event-roster186')).to_be_hidden()
 save.click();expect(p.locator('#eventStatus47')).to_contain_text('一覧を確認してから')
 assert not a.empty_posts and not s.posts and not s.calls
 assert len(a.held)==1
 a.held.pop().fulfill(status=503,json={})
 retry=f.get_by_role('button',name='出場選手を再取得',exact=True)
 expect(retry).to_be_visible();expect(status).to_contain_text('入力はそのまま')
 expect(f.locator('[name=title]')).to_have_value('架空の大会')
 expect(f.locator('[name=date]')).to_have_value('2026-12-18')
 save.click();assert not a.empty_posts and not s.posts and not s.calls
 for w,scale in [(320,125),(390,200)]:
  p.set_viewport_size({'width':w,'height':844});p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  assert retry.evaluate('x=>x.getBoundingClientRect().height')>=44
  assert retry.evaluate('x=>parseFloat(getComputedStyle(x).fontSize)')>=18 if scale==125 else retry.evaluate('x=>parseFloat(getComputedStyle(x).fontSize)')>=30
 status.evaluate("x=>x.scrollIntoView({block:'center'})");p.wait_for_timeout(150)
 status.locator('..').screenshot(path='/tmp/ux363-'+os.environ.get('SAKURA_TEST_ENGINE','chromium')+'.png')
 a.mode='ready';retry.click()
 expect(f.locator('.event-roster186')).to_be_visible()
 expect(status).to_be_hidden();expect(retry).to_be_hidden()
 expect(p.locator('#eventStatus47')).not_to_contain_text('一覧を確認してから')
 assert a.roster_reads==2
 f.locator('.event-roster186').get_by_label('架空 Ａ').check()
 f.locator('.event-roster186').get_by_label('架空C').check()
 save.click();expect(p.locator('#eventStatus47')).to_contain_text('出場選手 2人を参加予定にしました。')
 assert not a.empty_posts and len(s.posts)==len(s.calls)==1 and set(s.calls[0]['p_athlete_ids'])=={'a','c'}
 log_out(p)
 print('PASS delayed/503 guard, draft preserved, retry once, exact roster registration, responsive layout',flush=True)
 # A confirmed, intentionally empty choice remains allowed.
 p,a,s,f=form(b,'empty')
 expect(f.locator('.event-roster186')).to_be_visible()
 expect(f.locator('.event-roster186')).to_contain_text('0人を表示')
 f.get_by_role('button',name='予定を登録',exact=True).click()
 expect(p.locator('#eventStatus47')).to_contain_text('登録しました')
 assert len(a.empty_posts)==1 and not s.calls
 log_out(p)
 print('PASS confirmed empty roster still permits intentional later assignment',flush=True)
 # A slow response after logout never restores the roster.
 p,a,s,f=form(b)
 expect(f.locator('[data-legacy-roster-status-ux363]')).to_be_visible()
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty()
 a.held.pop().fulfill(json=[dict(id='a',name='架空 Ａ',status='active')])
 p.wait_for_timeout(150);expect(p.locator('#eventCreate47')).not_to_be_visible()
 assert not a.empty_posts and not s.posts
 p.close()
 print('PASS logout rejects old response',flush=True)

def family(b):
 for role in ('athlete','parent'):
  p,a,cal=existing.mount(b,role,existing.Store())
  expect(p.locator('#eventCreate47')).to_be_hidden()
  expect(cal.locator('.event-roster186')).to_have_count(0)
  assert not a.empty_posts and not a.store.posts
  log_out(p)
 print('PASS athlete/parent no roster editor',flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   coach(b);family(b)
