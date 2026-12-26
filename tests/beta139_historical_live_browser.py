"""Exact beta139 UI; entirely fictional intercepted HTTP, no backend writes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
T='00000000-0000-4000-8000-000000000001'
U='00000000-0000-4000-8000-000000000002'
A='00000000-0000-4000-8000-000000000003'
def mapped(value,reverse=False):
 pairs=[(T,'fixture-team'),(U,'fixture-other-team')]
 if isinstance(value,str):
  for x,y in pairs:value=value.replace(y,x) if reverse else value.replace(x,y)
  return value
 if isinstance(value,list):return [mapped(x,reverse) for x in value]
 if isinstance(value,dict):return {k:mapped(v,reverse) for k,v in value.items()}
 return value
class Request:
 def __init__(self,r):self.r=r
 @property
 def url(self):return mapped(self.r.url)
 @property
 def post_data_json(self):return mapped(self.r.post_data_json)
 def __getattr__(self,k):return getattr(self.r,k)
class Route:
 def __init__(self,r):self.r=r;self.request=Request(r.request)
 def fulfill(self,**kwargs):
  if 'json' in kwargs:kwargs['json']=mapped(kwargs['json'],True)
  return self.r.fulfill(**kwargs)
 def __getattr__(self,k):return getattr(self.r,k)

class API(DiaryCalendarAPI):
 def __init__(self,role):super().__init__(role);self.calls=[];self.enabled=os.environ.get('SAKURA_HISTORY_DEFAULT_OPEN')=='1';self.allowed=False
 def respond(self,route):
  path=urlsplit(route.request.url).path
  if path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert route.request.post_data_json.get('p_kind')=='profiles';return route.fulfill(json=[])
  if path.startswith('/rest/v1/rpc/historical_'):
   name=path.split('/')[-1];p=route.request.post_data_json or {};self.calls.append((name,p))
   if name=='historical_record_departures_v1':
    assert p=={};return route.fulfill(json=[dict(team_id=T,athlete_id=A,team_name='架空の以前のチーム',athlete_name='架空の選手',allowed=True)])
   assert p.get('t')==T,p
   if name=='historical_record_setting_v1':
    assert self.role=='coach'
    if p['v'] is not None:self.enabled=p['v']
    return route.fulfill(json=self.enabled)
   if name=='historical_record_options_v1':
    assert self.role in ('coach','athlete')
    return route.fulfill(json=[dict(event='1500m',result_unit='seconds')])
   if name=='historical_record_rows_v1':
    assert self.role in ('coach','athlete')
    return route.fulfill(json=[dict(position=1,display_name='架空の選手',result_value=244.4,result_unit='seconds',result_date='2026-12-01')])
   if name=='historical_record_subjects_v1':
    assert self.role in ('athlete','parent')
    return route.fulfill(json=[dict(athlete_id=A,display_name='架空本人')])
   if name=='historical_record_consent_v1':
    assert p['a']==A
    if p['v'] is not None:
     assert p['v'] is False or (self.role in ('athlete','parent') and p['expected']=='a'*64);self.allowed=p['v']
    return route.fulfill(json=dict(active=True,allowed=self.allowed,team_enabled=True,snapshot='a'*64,record_count=1,display_name='架空本人',records=[dict(event='1500m',unit='seconds',value=244.4,date='2026-12-01',wind=None)]))
   raise AssertionError(name)
  return super().respond(Route(route))

def run(b,role,root):
 page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API(role);fixture(page,api,root,True)
 page.locator('#recordsTab49').click()
 assert not api.calls
 if role=='coach':
  panel=page.locator('#historicalRanking68');expect(panel).to_be_visible();expect(page.locator('#historicalMember139')).to_be_hidden()
  panel.locator('summary').click()
  if os.getenv('SAKURA_HISTORY_DEFAULT_OPEN')=='1':
   expect(panel.get_by_text('現在：公開ON（同意済みの記録だけ表示）',exact=True)).to_be_visible();expect(panel.locator('.historical-rank-row-v1')).to_have_count(1)
   expect(panel.get_by_text('チームの公開設定は初期ONです。',exact=False)).to_be_visible()
  else:
   expect(panel.get_by_text('現在：公開OFF',exact=True)).to_be_visible()
   panel.get_by_role('button',name='公開設定をONにする').click();expect(panel.locator('.historical-rank-row-v1')).to_have_count(1)
  panel.get_by_role('button',name='公開設定をOFFにする').click();expect(panel.locator('.historical-rank-row-v1')).to_have_count(0)
  assert not any(n in ('historical_record_subjects_v1','historical_record_departures_v1') for n,_ in api.calls)
 else:
  panel=page.locator('#historicalMember139');expect(panel).to_be_visible();expect(page.locator('#historicalRanking68')).not_to_be_visible()
  panel.locator('summary').click();expect(panel.get_by_text('対象記録 1件',exact=True)).to_be_visible()
  expect(panel.get_by_role('button',name='公開設定をONにする')).to_have_count(0)
  if role=='parent':expect(panel.get_by_role('heading',name='歴代ランキング')).to_have_count(0)
  else:expect(panel.locator('.historical-rank-row-v1')).to_have_count(1)
  allow=panel.get_by_role('button',name='公開を許可する',exact=True);expect(allow).to_be_disabled()
  panel.get_by_role('checkbox').check();allow.click();expect(panel.get_by_text('あなたの現在の許可：許可済み',exact=True)).to_be_visible()
  if os.getenv('SAKURA_HISTORY_DEFAULT_OPEN')=='1':
   panel.get_by_role('button',name='非公開にする（公開許可を取り消す）',exact=True).click();expect(panel.get_by_text('あなたの現在の許可：許可していません',exact=True)).to_be_visible()
  assert not any(n=='historical_record_departures_v1' for n,_ in api.calls)
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 page.locator('#scheduleTab49').click();expect(panel.locator('.historical-card-v1')).to_have_count(0);expect(panel).not_to_be_visible()
 page.locator('#manageTab45').click();former=page.locator('#historicalFormer139');expect(former).to_be_visible();former.locator('summary').click()
 expect(former.get_by_text('以前の公開許可：許可済み',exact=True)).to_be_visible()
 expect(former.get_by_role('button',name='公開を許可する',exact=True)).to_have_count(0)
 page.locator('#logout20').click();expect(page.locator('#login20')).to_be_visible();expect(former.locator('.historical-card-v1')).to_have_count(0)
 page.close();print('PASS beta139 exact scope, mobile, publication/cross-role, former-only, logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as p:
  with p.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role,Path(sys.argv[1]).resolve())
