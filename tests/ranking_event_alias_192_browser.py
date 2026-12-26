"""Exercise the unchanged public beta191 UI against isolated old/candidate SQL.
All network requests intercepted. No real Auth or team/athlete data.
"""
import os,sys,json,subprocess
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve();base=Path(__file__).resolve().parent
team='fixture-team'
class Bridge:
 def __init__(self,mode):self.mode=mode
 def __enter__(self):
  self.p=subprocess.Popen(['node',str(base/'reflection-052/ranking-sql-loopback.mjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1,env={**os.environ,'SAKURA_RANK_ALIAS192':self.mode})
  assert json.loads(self.p.stdout.readline())=={'ready':True}
  return self
 def __exit__(self,*exc):
  self.p.stdin.close()
  try:self.p.wait(timeout=10)
  except subprocess.TimeoutExpired:self.p.kill()
 def call(self,actor,name,args,expected=200):
  self.p.stdin.write(json.dumps(dict(actor=actor,name=name,params=args),ensure_ascii=False)+'\n');self.p.stdin.flush()
  r=json.loads(self.p.stdout.readline());assert r['status']==expected,(actor,name,r,expected);return r['data']
class API(DiaryCalendarAPI):
 def __init__(self,role,bridge):
  super().__init__(role);self.bridge=bridge;self.linked_sibling=role=='parent';self.calls=[]
 def respond(self,route):
  path=urlsplit(route.request.url).path
  if path.startswith('/rest/v1/rpc/ranking_'):
   name=path.rsplit('/',1)[-1];args=route.request.post_data_json;self.calls.append((name,args))
   return route.fulfill(json=self.bridge.call(self.role,name,args))
  assert not path.endswith('shared_distance_ranking')
  return super().respond(route)
def open_page(browser,role,db):
 p=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block',timezone_id='Pacific/Honolulu')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.set_default_timeout(12000);a=API(role,db);fixture(p,a,root,True);p.locator('#recordsTab49').click()
 return p,a
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 launch=dict(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']) if engine=='chromium' else {}
 with getattr(pw,engine).launch(**launch) as b:
  for mode in ('baseline','candidate'):
   with Bridge(mode) as db:
    # Coach uses the same production screen to enable the fictional ranking.
    p,a=open_page(b,'coach',db)
    p.locator('#rankingMenuV1>summary').click();panel=p.locator('#rankingShareCoachV1');panel.locator(':scope>summary').click()
    setting=panel.locator('.rank-v1-setting').filter(has_text='競技記録');expect(setting).to_be_visible()
    setting.locator('select').select_option('true');setting.get_by_role('button',name='変更を保存').click();expect(setting.locator('p')).to_have_text('選手に公開中')
    for actor,athlete in [('athlete','a'),('sibling','sibling'),('c','c'),('d','d')]:
     assert db.call(actor,'ranking_own_consent_v1',dict(t=team,a=athlete,k='competition',v=True))
    assert db.call('parent','ranking_own_consent_v1',dict(t=team,a='a',k='competition',v=True))
    pp,pa=open_page(b,'parent',db)
    expect(pp.locator('#athleteRankingHub167')).to_be_hidden();assert not any(n=='ranking_read_rows_v1' for n,_ in pa.calls)
    s,sa=open_page(b,'athlete',db)
    pane=s.locator('#athleteRankingHub167 [data-athlete-ranking167=viewer]').first
    pane.locator(':scope>summary').click()
    if mode=='baseline':
     expect(pane.get_by_text('表示できる競技記録がありません。')).to_be_visible()
     expect(pane.locator('[data-ranking-card]')).to_have_count(0)
    else:
     expect(pane.get_by_label('種目',exact=True)).to_have_value('["1500m","seconds"]')
     expect(pane.locator('[data-ranking-card]')).to_have_count(3)
     assert pane.locator('[data-ranking-card]').first.inner_text().find('架空選手1')>=0
     assert any(n=='ranking_read_rows_v1' and x['ev']=='1500m' and x['un']=='seconds' for n,x in sa.calls)
     # Revocation lowers the combined group below three; stale view must clear.
     assert db.call('parent','ranking_own_consent_v1',dict(t=team,a='a',k='competition',v=False)) is False
     pane.get_by_role('button',name='ランキングを表示').click()
     expect(pane.get_by_text('公開対象の記録がないか、対象が3人未満のため順位が非表示です。',exact=False)).to_be_visible()
     expect(pane.locator('[data-ranking-card]')).to_have_count(0)
    assert all(page.evaluate('document.documentElement.scrollWidth<=innerWidth+1') for page in (p,pp,s))
    s.locator('#logout20').click();expect(s.locator('#athleteRankingGroups167')).to_be_empty()
    p.close();pp.close();s.close()
    print('PASS',engine,mode,'actual beta191 coach/parent/athlete ranking contract',flush=True)
