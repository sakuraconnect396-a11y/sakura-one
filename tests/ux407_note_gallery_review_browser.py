"""Review only: current pinned note-image assets with fully intercepted synthetic JPEG responses."""
import os,sys,importlib
from pathlib import Path
from hashlib import sha256
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve()
for path,digest in {
 'index.html':'70aedbc84f7fbac81c44e5d88f7266204517a893245f507be7e9bf5dec521250',
 'note-image-edge-client-v1.js':'9c12fbd3c223d2958f7bcdde73b00fb2c7857072137ca6c19e3d3201b413e4f8',
 'note-images-edge-v1.js':'3abf786b78e6612fc5d69e7afc0ff204ad59180bbac1b5c55a07073f4452a104'}.items():
 if sha256((root/path).read_bytes()).hexdigest()!=digest:raise ValueError('Unexpected review asset: '+path)
name='beta153_note_gallery_browser'
from ux393_competition_shortcut_focus_browser import Width
m=importlib.import_module(name)
if name.startswith('beta153'):
 import note_image_edge_beta121_browser as fixture_image
 from io import BytesIO
 from PIL import Image
 from urllib.parse import urlsplit
 buf=BytesIO();Image.new('RGB',(8,8),(236,214,225)).save(buf,'JPEG');jpeg=buf.getvalue()
 def image(self,r):
  action=urlsplit(r.request.url).path.rsplit('/',1)[-1];self.calls.append(action)
  assert r.request.headers['authorization']=='Bearer fixture-'+self.role
  assert r.request.headers.get('apikey') and r.request.headers.get('origin')==fixture_image.origin
  cors={'Cache-Control':'no-store','Access-Control-Allow-Origin':fixture_image.origin,'Access-Control-Allow-Headers':'authorization,apikey,content-type,x-sakura-team,x-sakura-note,x-sakura-revision'}
  if action=='ready':return r.fulfill(json={'ready':True},headers=cors)
  if self.denied_image:return r.fulfill(status=403,json={},headers=cors)
  d=r.request.post_data_json
  assert d['team']==fixture_image.team
  note=d['note'];scope={fixture_image.uid(11):'all',fixture_image.uid(12):'athlete',fixture_image.uid(13):'parent'}
  assert note in scope and (self.role=='coach' or scope[note] in ('all',self.role))
  n=15 if scope[note]=='athlete' else 2 if scope[note]=='parent' else 0
  rows=[dict(id=fixture_image.uid(100+i+(100 if scope[note]=='parent' else 0)),team=d['team'],note=note,size=len(jpeg)) for i in range(n)]
  if action=='list':return r.fulfill(json=rows,headers=cors)
  if action=='capacity':assert self.role=='coach';return r.fulfill(json={'remaining':26214400-(17*len(jpeg)),'slots':15-n,'expiredHeld':0},headers=cors)
  if action=='download':
   assert d['id'] in {x['id'] for x in rows}
   return r.fulfill(body=jpeg,headers={**cors,'Content-Type':'image/jpeg'})
  raise AssertionError('Unexpected image write or request '+action)
 fixture_image.API.image=image
engine=os.environ['SAKURA_TEST_ENGINE']
with sync_playwright() as pw:
 with getattr(pw,engine).launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {})) as b:
  for w,s in ((320,125),(390,200)):
   wb=Width(b,w,s);wb.browser_type=b.browser_type
   for role in ('coach','athlete','parent'):m.gallery(wb,role)
   print('PASS width',w,s,engine,name,flush=True)
