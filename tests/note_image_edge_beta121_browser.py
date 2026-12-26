"""Exact beta117 signed-in page, cross-origin Edge transport bridged to local synthetic HTTP service.
Start tests/reflection-052/note-image-loopback-15-server.mjs first.
"""
import os,sys,json,base64,urllib.request,urllib.error
from pathlib import Path
from urllib.parse import urlsplit,parse_qs,unquote
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve();origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site';project='https://ueyiqauadzsghsvwchhj.supabase.co';local='http://127.0.0.1:8765'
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
  self.req=req;self.url=req.url.replace(project,'https://ffffffffffffffffffff.supabase.co')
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
 def __init__(self,role):
  super().__init__(role);self.mode='ready';self.calls=[];self.lost=False;self.image_uploads=0;self.denied_image=False;self.ready_denied=False;self.hold_ready=False;self.held_ready=None;self.extra_notes=[];self.note_writes=0
 def direct(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);path=u.path.removeprefix('/fixture-supabase')
  if path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert r.request.method=='POST' and r.request.post_data_json.get('p_kind')=='profiles';return r.fulfill(json=[])
  if path=='/rest/v1/rpc/team_note_audience_ready_v1':return r.fulfill(json=self.mode=='ready')
  if path=='/rest/v1/team_notes_052':
   if q.get('select')==['audience']:
    return r.fulfill(status=400,json={'code':'42703'}) if self.mode=='legacy' else r.fulfill(json=[])
   t=q.get('team_id',['eq.'+team])[0][3:]
   rows=[dict(id=i,team_id=team,archived=False,title=title,body='架空の本文',pinned=False,revision=1,updated_at='2026-12-20T01:00:00Z',audience=aud) for i,title,aud in [(uid(11),'共通の架空ノート','all'),(uid(12),'選手の架空ノート','athlete'),(uid(13),'保護者の架空ノート','parent')]]
   rows+=self.extra_notes
   if r.request.method=='POST':
    assert self.role=='coach'
    d=r.request.post_data_json;assert d['team_id']==team and d['audience'] in ('all','athlete','parent')
    new=dict(d,id=uid(180),archived=False,revision=1,updated_at='2026-12-24T04:00:00Z');self.extra_notes.append(new);self.note_writes+=1
    return r.fulfill(json=[{'id':new['id'],'revision':new['revision']}])
   if 'id' in q:return r.fulfill(json=[x for x in rows if x['id']==q['id'][0].removeprefix('eq.') and t==x['team_id']])
   allowed=q.get('audience',['in.(all,athlete,parent)'])[0][4:-1].split(',')
   rows=[x for x in rows if t==team and x['audience'] in allowed and (self.role=='coach' or x['audience'] in ('all',self.role))]
   return r.fulfill(json=sorted(rows,key=lambda x:(x['pinned'],x['updated_at'],x['id']),reverse=True))
  if path=='/rest/v1/rpc/team_poll_list_052':return r.fulfill(json=[])
  if path=='/rest/v1/teams' and q.get('select')==['id,direct_chat_enabled']:
   assert r.request.method=='GET' and q.get('id',[None])[0] in ('eq.'+team,'eq.'+other)
   return r.fulfill(json=[{'id':q['id'][0][3:],'direct_chat_enabled':False}])
  if path=='/rest/v1/rpc/get_chat_unread_total_v1':return r.fulfill(json=0)
  if path=='/rest/v1/rpc/get_chat_unread_v1':return r.fulfill(json={'count':0,'unread_ids':[],'visible_ids':[]})
  if path=='/rest/v1/rpc/get_chat_dispatch_receipt_v1':
   assert r.request.method=='POST';return r.fulfill(json=False)
  if path=='/rest/v1/rpc/list_chat_dispatch_v1':
   assert r.request.method=='POST';return r.fulfill(json=[])
  if path=='/rest/v1/rpc/list_legacy_team_chat_v1':return r.fulfill(json={'read_only':True,'messages':[]})
  if path=='/rest/v1/chat_rooms':return r.fulfill(json=[])
  return self.respond(RouteProxy(r,self.role))
 def image(self,r):
  action=urlsplit(r.request.url).path.rsplit('/',1)[-1];self.calls.append(action)
  assert r.request.headers['authorization']=='Bearer fixture-'+self.role
  cors={'Cache-Control':'no-store','Access-Control-Allow-Origin':origin,'Access-Control-Allow-Headers':'authorization,apikey,content-type,x-sakura-team,x-sakura-note,x-sakura-revision'}
  assert r.request.headers.get('apikey') and r.request.headers.get('origin')==origin
  if action=='ready' and self.hold_ready:self.held_ready=r;return
  if action=='ready' and self.ready_denied:return r.fulfill(status=403,json={},headers=cors)
  if self.denied_image and action!='ready':return r.fulfill(status=403,json={},headers=cors)
  headers={k:v for k,v in r.request.headers.items() if k in ('authorization','content-type','x-sakura-team','x-sakura-note','x-sakura-revision')}
  request=urllib.request.Request(local+'/api/note-images-v1/'+action,method='POST',headers=headers,data=r.request.post_data_buffer)
  try:response=urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request,timeout=8)
  except urllib.error.HTTPError as e:response=e
  with response:body=response.read();status=response.code;mime=response.headers.get('Content-Type')
  if action=='upload':
   self.image_uploads+=1
   if self.lost:self.lost=False;assert status==200;return r.abort()
  return r.fulfill(status=status,body=body,headers={**cors,'Content-Type':mime})
def mount(b,role,hold=False):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API(role);a.hold_ready=hold;p.on('dialog',lambda d:d.accept())
 p.set_default_timeout(10000)
 p.add_init_script("""document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%');window.revokedImages=0;const prev=URL.revokeObjectURL.bind(URL);URL.revokeObjectURL=u=>{window.revokedImages++;prev(u)};""")
 if b.browser_type.name=='webkit':
  # Playwright's WebKit interception returns zero post_data_buffer for Blob.
  # Preserve exact JPEG bytes while bridging intercepted test traffic only.
  # The separate WebKit direct loopback smoke checks real Blob transmission.
  p.add_init_script("""const rawFetch=window.fetch.bind(window);window.fetch=async (url,opts)=>{if(typeof url==='string'&&url==='https://ueyiqauadzsghsvwchhj.supabase.co/functions/v1/note-images-v1/upload'&&opts?.body instanceof Blob){opts={...opts,body:await opts.body.arrayBuffer()};}return rawFetch(url,opts);};""")
 def route(r):
  u=urlsplit(r.request.url)
  if f'{u.scheme}://{u.netloc}'==project:
   if u.path.startswith('/functions/v1/note-images-v1/'):
    if r.request.method=='OPTIONS':return r.fulfill(status=204,headers={'Access-Control-Allow-Origin':origin,'Access-Control-Allow-Methods':'POST','Access-Control-Allow-Headers':'authorization,apikey,content-type,x-sakura-team,x-sakura-note,x-sakura-revision'})
    return a.image(r)
   return a.direct(r)
  # WebKit exposes local blob requests to interception. No external network.
  if u.scheme=='blob' and r.request.url.startswith('blob:'+origin+'/'):return r.continue_()
  if f'{u.scheme}://{u.netloc}'!=origin:r.abort();raise AssertionError('Unexpected external request scheme/host '+u.scheme+' '+str(u.hostname))
  f=root/(u.path.lstrip('/') or 'index.html')
  if f.is_file() and (f.parent==root or f.parent==root/'drafts'):return r.fulfill(path=f,content_type='text/javascript' if f.suffix in ('.js','.mjs') else None)
  r.abort()
 p.route('**/*',route);p.goto(origin);login(p);p.locator('#contactTab49').click()

 return p,a,p.locator('#teamNotes052')
def coach(b):
 p,a,n=mount(b,'coach');expect(n.locator('article')).to_have_count(3)
 card=n.locator('article').filter(has=p.get_by_role('heading',name='保護者の架空ノート'));card.get_by_role('button',name='画像を追加・確認').click();expect(card.get_by_text('画像はまだありません。')).to_be_visible()
 png=base64.b64decode(p.evaluate("""()=>{let c=document.createElement('canvas');c.width=100;c.height=80;let x=c.getContext('2d');x.fillStyle='pink';x.fillRect(0,0,100,80);return c.toDataURL('image/png').split(',')[1]}"""))
 def upload():
  card.locator('input[type=file]').set_input_files({'name':'fixture.png','mimeType':'image/png','buffer':png});expect(card.get_by_alt_text('添付する画像の確認')).to_be_visible();card.get_by_role('button',name='この画像を追加').click()
 upload();expect(card.get_by_text('追加した画像を確認しました。',exact=False)).to_be_visible();expect(card.locator('img')).to_have_count(1)
 a.lost=True;upload();expect(card.get_by_text('追加結果が確認できません。',exact=False)).to_be_visible();expect(card.get_by_role('button',name='この画像を追加')).to_be_disabled()
 card.get_by_role('button',name='画像を更新').click();expect(card.locator('img')).to_have_count(2);assert a.image_uploads==2
 count=p.evaluate('revokedImages');n.get_by_role('button',name='ノートを更新').click();expect(card.locator('img')).to_have_count(0);assert p.evaluate('revokedImages')>count
 card.get_by_role('button',name='画像を追加・確認').click();expect(card.locator('img')).to_have_count(2)
 # Explicit readiness false stops image surface, not note text.
 a.ready_denied=True;n.get_by_role('button',name='ノートを更新').click();expect(n.get_by_text('画像添付を確認できません。',exact=False)).to_be_visible();expect(card.get_by_role('button',name='画像を追加・確認')).to_have_count(0);expect(card.get_by_text('架空の本文')).to_be_visible()
 a.ready_denied=False;n.get_by_role('button',name='ノートを更新').click();expect(card.get_by_role('button',name='画像を追加・確認')).to_be_visible()
 # Strict cutover cannot use legacy shared fallback.
 a.mode='legacy';p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(n.locator('article')).to_have_count(0);expect(n.get_by_text('現在は共通ノートです。',exact=False)).to_have_count(0)
 a.mode='ready';n.get_by_role('button',name='ノートを更新').click();expect(card.get_by_role('button',name='画像を追加・確認')).to_be_visible()
 card.get_by_role('button',name='画像を追加・確認').click();expect(card.locator('img')).to_have_count(2);count=p.evaluate('revokedImages')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(card).to_have_count(0);assert p.evaluate('revokedImages')>count
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS coach exact beta117 cross-origin fixture HTTP add, response loss, reload/dispose, readiness/strict/ logout',flush=True)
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
def nonblocking(b):
 p,a,n=mount(b,'coach',hold=True)
 cards=n.locator('article');expect(cards).to_have_count(3)
 expect(n.get_by_text('画像添付の接続を確認中',exact=False)).to_be_visible()
 expect(n.get_by_text('架空の本文').first).to_be_visible()
 expect(n.get_by_role('button',name='画像を追加・確認')).to_have_count(0)
 assert a.held_ready
 a.hold_ready=False;a.held_ready.fulfill(status=200,json={'ready':True},headers={'Content-Type':'application/json','Cache-Control':'no-store','Access-Control-Allow-Origin':origin})
 expect(n.get_by_role('button',name='画像を追加・確認')).to_have_count(3)
 view=n.get_by_label('表示するノート');view.select_option('parent')
 expect(cards).to_have_count(2)
 n.get_by_text('新しいノートを書く',exact=True).click()
 form=n.locator('details').filter(has=p.get_by_text('新しいノートを書く',exact=True)).locator('form')
 expect(n.get_by_text('画像を添付するには、ノートを掲載',exact=False)).to_be_visible()
 form.get_by_label('タイトル').fill('新規の架空ノート')
 form.get_by_label('本文').fill('架空の本文追加')
 form.get_by_label('公開先（必須）').select_option('athlete')
 form.get_by_role('button',name='ノートを掲載').click()
 title=n.get_by_role('heading',name='新規の架空ノート',exact=True)
 expect(title).to_be_visible();expect(title).to_be_focused();expect(view).to_have_value('any')
 expect(title.locator('..').get_by_role('button',name='画像を追加・確認')).to_be_visible();assert a.note_writes==1 and a.image_uploads==0
 a.hold_ready=True;a.held_ready=None;n.get_by_role('button',name='ノートを更新').click()
 expect(cards).to_have_count(4);expect(n.get_by_text('画像添付の接続を確認中',exact=False)).to_be_visible();assert a.held_ready
 p.locator('#manageTab45').click();p.locator('#logout20').click()
 a.held_ready.fulfill(status=200,json={'ready':True},headers={'Cache-Control':'no-store','Access-Control-Allow-Origin':origin})
 expect(n).to_be_empty();p.close()
 print('PASS text while image readiness held, create/filter/focus, no unsolicited upload, logout stale response',flush=True)


def batch(b):
 p,a,n=mount(b,'coach');card=n.locator('article').filter(has=p.get_by_role('heading',name='選手の架空ノート'))
 card.get_by_role('button',name='画像を追加・確認').click();expect(card.get_by_text('あと15枚追加できます。',exact=False)).to_be_visible()
 png=base64.b64decode(p.evaluate("""()=>{let c=document.createElement('canvas');c.width=32;c.height=16;let x=c.getContext('2d');x.fillStyle='pink';x.fillRect(0,0,32,16);return c.toDataURL('image/png').split(',')[1]}"""))
 files=[{'name':f'fixture-{i}.png','mimeType':'image/png','buffer':png} for i in range(16)]
 card.locator('input[type=file]').set_input_files(files)
 expect(card.get_by_text('あと15枚まで選べます。',exact=False)).to_be_visible();assert a.image_uploads==0
 # Lost ACK at first of two; stop and reconcile without resending.
 card.locator('input[type=file]').set_input_files(files[:2]);expect(card.get_by_role('button',name='選んだ2枚を追加')).to_be_enabled()
 a.lost=True;card.get_by_role('button',name='選んだ2枚を追加').click()
 expect(card.get_by_text('1枚目の結果は未確定です。',exact=False)).to_be_visible();assert a.image_uploads==1
 expect(card.get_by_text('あと14枚追加できます。',exact=False)).to_be_visible()
 card.locator('input[type=file]').set_input_files(files[2:16])
 expect(card.get_by_role('button',name='選んだ14枚を追加')).to_be_enabled()
 assert a.image_uploads==1
 card.get_by_role('button',name='選んだ14枚を追加').click()
 expect(card.get_by_text('14 / 14枚の追加を確認しました。',exact=False)).to_be_visible(timeout=60000)
 assert a.image_uploads==15
 expect(card.locator('img')).to_have_count(5)
 expect(card.locator('input[type=file]')).to_have_count(0)
 card.get_by_role('button',name='次の5枚を表示').click();expect(card.locator('img')).to_have_count(10)
 card.get_by_role('button',name='次の5枚を表示').click();expect(card.locator('img')).to_have_count(15)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close()
 # Role-based visibility: athlete sees the 15 attached images, parent cannot open the athlete note.
 p,a,n=mount(b,'athlete');card=n.locator('article').filter(has=p.get_by_role('heading',name='選手の架空ノート'))
 card.get_by_role('button',name='画像を表示').click();expect(card.locator('img')).to_have_count(5)
 card.get_by_role('button',name='次の5枚を表示').click();expect(card.locator('img')).to_have_count(10)
 card.get_by_role('button',name='次の5枚を表示').click();expect(card.locator('img')).to_have_count(15)
 expect(card.locator('input[type=file]')).to_have_count(0)
 a.denied_image=True;card.get_by_role('button',name='画像を更新').click();expect(card.locator('img')).to_have_count(0);p.close()
 p,a,n=mount(b,'parent');expect(n.get_by_role('heading',name='選手の架空ノート')).to_have_count(0);p.close()
 print('PASS exact beta121 multi-select 16 denied, lost ACK no resend, 15 uploaded and 5/10/15 gallery, audience and revocation',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']) as b:nonblocking(b);coach(b);member(b,'parent');member(b,'athlete');batch(b)
