"""Synthetic signed-in app entry and actual local HTTP image service.
Start tests/reflection-052/note-image-loopback-server.mjs first.
"""
import os,sys,json,base64
from pathlib import Path
from urllib.parse import urlsplit,parse_qs,unquote
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve();origin='http://127.0.0.1:8765'
uid=lambda n:f'10000000-0000-0000-0000-{n:012d}'
team,other=uid(1),uid(2)
mapping={'fixture-team':team,'fixture-other-team':other}
def map_json(value,table):
 if isinstance(value,str):return table.get(value,value)
 if isinstance(value,list):return [map_json(x,table) for x in value]
 if isinstance(value,dict):return {k:map_json(v,table) for k,v in value.items()}
 return value
class RequestProxy:
 def __init__(self,req):
  self.req=req;self.url=req.url.replace(origin+'/fixture-supabase','https://ffffffffffffffffffff.supabase.co')
  for k,v in mapping.items():self.url=self.url.replace(v,k)
  self.headers=dict(req.headers)
  if 'authorization' in self.headers:self.headers['authorization']='Bearer fixture-token'
 @property
 def post_data_json(self):
  return map_json(self.req.post_data_json,{v:k for k,v in mapping.items()})
 def __getattr__(self,k):return getattr(self.req,k)
class RouteProxy:
 def __init__(self,r,role):self.r=r;self.request=RequestProxy(r.request);self.role=role
 def fulfill(self,**kw):
  if 'json' in kw:
   kw['json']=map_json(kw['json'],mapping)
   if urlsplit(self.request.url).path=='/auth/v1/token':kw['json']['access_token']='fixture-'+self.role
  return self.r.fulfill(**kw)
 def __getattr__(self,k):return getattr(self.r,k)
class API(DiaryCalendarAPI):
 def __init__(self,role):super().__init__(role);self.mode='ready';self.calls=[];self.lost=False;self.image_uploads=0;self.denied_image=False;self.ready_denied=False
 def direct(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);path=u.path.removeprefix('/fixture-supabase')
  if path=='/rest/v1/rpc/team_note_audience_ready_v1':return r.fulfill(json=self.mode=='ready')
  if path=='/rest/v1/team_notes_052':
   if q.get('select')==['audience']:
    return r.fulfill(status=400,json={'code':'42703'}) if self.mode=='legacy' else r.fulfill(json=[])
   t=q.get('team_id',['eq.'+team])[0][3:]
   rows=[dict(id=i,team_id=team,archived=False,title=title,body='架空の本文',pinned=False,revision=1,updated_at='2026-12-20T01:00:00Z',audience=aud) for i,title,aud in [(uid(11),'共通の架空ノート','all'),(uid(12),'選手の架空ノート','athlete'),(uid(13),'保護者の架空ノート','parent')]]
   allowed=q.get('audience',['in.(all,athlete,parent)'])[0][4:-1].split(',')
   rows=[x for x in rows if t==team and x['audience'] in allowed and (self.role=='coach' or x['audience'] in ('all',self.role))]
   return r.fulfill(json=list(reversed(rows)))
  if path=='/rest/v1/rpc/team_poll_list_052':return r.fulfill(json=[])
  if path=='/rest/v1/rpc/list_chat_dispatch_v1':
   assert r.request.method=='POST';return r.fulfill(json=[])
  if path=='/rest/v1/rpc/list_legacy_team_chat_v1':return r.fulfill(json={'read_only':True,'messages':[]})
  if path=='/rest/v1/chat_rooms':return r.fulfill(json=[])
  return self.respond(RouteProxy(r,self.role))
 def image(self,r):
  action=urlsplit(r.request.url).path.rsplit('/',1)[-1];self.calls.append(action)
  assert r.request.headers['authorization']=='Bearer fixture-'+self.role
  if action=='ready' and self.ready_denied:return r.fulfill(status=403,json={},headers={'Cache-Control':'no-store'})
  if self.denied_image and action!='ready':return r.fulfill(status=403,json={},headers={'Cache-Control':'no-store'})
  if action=='upload':
   self.image_uploads+=1
   if self.lost:self.lost=False;response=r.fetch();assert response.ok;return r.abort()
  return r.continue_()
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API(role);p.on('dialog',lambda d:d.accept())
 p.set_default_timeout(10000)
 p.add_init_script("""document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%');window.revokedImages=0;const prev=URL.revokeObjectURL.bind(URL);URL.revokeObjectURL=u=>{window.revokedImages++;prev(u)};""")
 def route(r):
  u=urlsplit(r.request.url)
  if u.netloc!='127.0.0.1:8765':r.abort();raise AssertionError('Unexpected external request')
  if u.path.startswith('/fixture-supabase/'):return a.direct(r)
  if u.path.startswith('/api/note-images-v1/'):return a.image(r)
  f=root/(u.path.lstrip('/') or 'index.html')
  if f.is_file() and (f.parent==root or f.parent==root/'drafts'):return r.fulfill(path=f,content_type='text/javascript' if f.suffix in ('.js','.mjs') else None)
  r.abort()
 p.route('**/*',route);p.goto(origin);login(p);p.locator('#contactTab49').click()
 if 'data-scoped-chat-rehearsal="enabled"' in (root/'index.html').read_text():
  expect(p.locator('#scopedChatV1 h3')).to_be_visible();expect(p.locator('#betaChatV1 h3')).to_be_visible()
 return p,a,p.locator('#teamNotes052')
def coach(b):
 p,a,n=mount(b,'coach');expect(n.locator('article')).to_have_count(3)
 card=n.locator('article').filter(has=p.get_by_role('heading',name='保護者の架空ノート'));card.get_by_role('button',name='画像を表示').click();expect(card.get_by_text('画像はまだありません。')).to_be_visible()
 png=base64.b64decode(p.evaluate("""()=>{let c=document.createElement('canvas');c.width=100;c.height=80;let x=c.getContext('2d');x.fillStyle='pink';x.fillRect(0,0,100,80);return c.toDataURL('image/png').split(',')[1]}"""))
 def upload():
  card.locator('input[type=file]').set_input_files({'name':'fixture.png','mimeType':'image/png','buffer':png});expect(card.get_by_alt_text('添付する画像の確認')).to_be_visible();card.get_by_role('button',name='この画像を追加').click()
 upload();expect(card.get_by_text('追加した画像を確認しました。',exact=False)).to_be_visible();expect(card.locator('img')).to_have_count(1)
 a.lost=True;upload();expect(card.get_by_text('追加結果が確認できません。',exact=False)).to_be_visible();expect(card.get_by_role('button',name='この画像を追加')).to_be_disabled()
 card.get_by_role('button',name='画像を更新').click();expect(card.locator('img')).to_have_count(2);assert a.image_uploads==2
 count=p.evaluate('revokedImages');n.get_by_role('button',name='ノートを更新').click();expect(card.locator('img')).to_have_count(0);assert p.evaluate('revokedImages')>count
 card.get_by_role('button',name='画像を表示').click();expect(card.locator('img')).to_have_count(2)
 # Explicit readiness false stops image surface, not note text.
 a.ready_denied=True;n.get_by_role('button',name='ノートを更新').click();expect(card.get_by_role('button',name='画像を表示')).to_have_count(0);expect(card.get_by_text('架空の本文')).to_be_visible()
 a.ready_denied=False;n.get_by_role('button',name='ノートを更新').click();expect(card.get_by_role('button',name='画像を表示')).to_be_visible()
 # Strict cutover cannot use legacy shared fallback.
 a.mode='legacy';p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(n.locator('article')).to_have_count(0);expect(n.get_by_text('現在は共通ノートです。',exact=False)).to_have_count(0)
 a.mode='ready';n.get_by_role('button',name='ノートを更新').click();expect(card.get_by_role('button',name='画像を表示')).to_be_visible()
 card.get_by_role('button',name='画像を表示').click();expect(card.locator('img')).to_have_count(2);count=p.evaluate('revokedImages')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(card).to_have_count(0);assert p.evaluate('revokedImages')>count
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS coach actual loopback HTTP add, response loss, reload/dispose, readiness/strict/ logout',flush=True)
def member(b,role):
 p,a,n=mount(b,role);expect(n.locator('article')).to_have_count(2)
 if role=='parent':
  card=n.locator('article').filter(has=p.get_by_role('heading',name='保護者の架空ノート'))
  card.get_by_role('button',name='画像を表示').click();expect(card.locator('img')).to_have_count(2);assert card.locator('img').first.evaluate('(i)=>i.complete&&i.naturalWidth>0')
  a.denied_image=True;card.get_by_role('button',name='画像を更新').click();expect(card.locator('img')).to_have_count(0)
  expect(n.get_by_role('heading',name='選手の架空ノート')).to_have_count(0)
 else:expect(n.get_by_role('heading',name='保護者の架空ノート')).to_have_count(0)
 expect(n.locator('input[type=file]')).to_have_count(0);assert 'capacity' not in a.calls and 'upload' not in a.calls
 p.close();print('PASS',role,'authorized note and images only, no writes/capacity',flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']) as b:coach(b);member(b,'parent');member(b,'athlete')
