"""Visual hierarchy and behavior of generated invite cards; fictional data only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import INVITE_CODE,TEST_TIME,login
ROOT=Path(sys.argv[1]).resolve();ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
candidate='id="inviteCard197Style"' in (ROOT/'index.html').read_text()
PARENT='a0000000-0000-0000-0000-000000000001'
class API(DiaryCalendarAPI):
 def __init__(self):
  super().__init__('coach');self.issued=[];self.revokes=[];self.cancel_fail=True
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/create_invite':
   d=r.request.post_data_json;assert d['p_athlete_id']=='a' and d['p_team_id']=='fixture-team' and d['p_role'] in ('athlete','parent')
   self.issued.append(d);return r.fulfill(json=INVITE_CODE if d['p_role']=='athlete' else PARENT)
  if u.path=='/rest/v1/rpc/revoke_invite':
   d=r.request.post_data_json;assert d['p_code']==INVITE_CODE;self.revokes.append(d)
   return r.fulfill(json=not self.cancel_fail)
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  return super().respond(r)
def run(b,width):
 a=API();p=b.new_page(viewport={'width':width,'height':830},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("""document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%');
 window.copied197=[];window.clipFail197=false;
 Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async x=>{if(window.clipFail197)throw Error('fixture');window.copied197.push(x)}}});
 """)
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.clock.set_fixed_time(TEST_TIME);p.goto(ORIGIN);login(p)
 p.locator('#adminTab51').click()
 card=p.locator('#list21 .rosterCard158, #list21 > section > div > .item').filter(has_text='架空 Ａ')
 def open_tools():
  expect(card).to_be_visible()
  tools=card.locator('details.rosterTools158')
  if tools.count() and tools.get_attribute('open') is None:tools.locator(':scope>summary').click()
 open_tools()
 card.get_by_role('button',name='選手用招待を発行' if candidate else '選手用招待コード',exact=True).click()
 code=card.get_by_label('選手用招待コード（7日間・1回限り）')
 expect(code).to_have_value(INVITE_CODE)
 primary=card.get_by_role('button',name='選手用招待URLをコピー',exact=True);expect(primary).to_be_visible()
 if candidate:
  box=card.locator('.invite-card197[data-invite-role197=選手]')
  expect(box.get_by_role('heading',name='選手用招待',exact=True)).to_be_visible()
  expect(code).to_be_hidden()
  rect=primary.bounding_box();bounds=box.bounding_box()
  assert rect['height']>=54 and rect['width']>=bounds['width']-30 and rect['x']>=0 and rect['x']+rect['width']<=width+1
  assert primary.evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(191, 7, 85)'
  assert box.evaluate("e=>e.querySelector('.invite-url-primary197').compareDocumentPosition(e.querySelector('.invite-backup197')) & Node.DOCUMENT_POSITION_FOLLOWING")
  if os.environ.get('SAKURA_SCREEN197'):
   primary.scroll_into_view_if_needed();p.screenshot(path=os.environ['SAKURA_SCREEN197']+str(width)+'.png')
  primary.click();expect(box.get_by_role('status')).to_contain_text('選手用の招待URLをコピーしました')
  assert p.evaluate('window.copied197')==[ORIGIN+'/#invite='+INVITE_CODE]
  backup=box.locator('.invite-backup197');backup.locator('summary').click();expect(code).to_be_visible()
  backup.get_by_role('button',name='招待コードをコピー',exact=True).click();assert p.evaluate('window.copied197')[-1]==INVITE_CODE
  backup.locator('summary').click();expect(code).to_be_hidden()
 else:
  expect(code).to_be_visible();assert primary.bounding_box()['width']<width*0.75
 card.get_by_role('button',name='保護者用招待を発行' if candidate else '保護者用招待コード',exact=True).click()
 expect(card.get_by_label('保護者用招待コード（7日間・1回限り）')).to_have_value(PARENT)
 if candidate:
  parent=card.locator('.invite-card197[data-invite-role197=保護者]');expect(parent.get_by_label('保護者用招待コード（7日間・1回限り）')).to_be_hidden()
  p.evaluate('window.clipFail197=true');parent.get_by_role('button',name='保護者用招待URLをコピー',exact=True).click()
  expect(parent.get_by_label('保護者用招待URL',exact=True)).to_have_value(ORIGIN+'/#invite='+PARENT)
  expect(parent.get_by_label('保護者用招待URL',exact=True)).to_be_visible()
  expect(parent.get_by_role('status')).to_contain_text('招待URLを選択しました')
 assert len(a.issued)==2 and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#refresh21').click();open_tools();expect(card.get_by_label('選手用招待コード（7日間・1回限り）')).to_have_value(INVITE_CODE)
 if candidate:expect(card.get_by_label('選手用招待コード（7日間・1回限り）')).to_be_hidden()
 card.get_by_role('button',name='招待を取消',exact=True).first.click()
 expect(card.get_by_role('button',name='選手用招待URLをコピー',exact=True)).to_have_count(0)
 expect(card.get_by_label('選手用招待コード（7日間・1回限り）')).to_have_count(0)
 expect(card.get_by_role('button',name='保護者用招待URLをコピー',exact=True)).to_be_visible()
 a.cancel_fail=False;card.get_by_role('button',name='招待を取消',exact=True).first.click()
 expect(card.get_by_text('招待コードを取り消しました。',exact=True)).to_be_visible();assert len(a.revokes)==2 and len(a.issued)==2
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(p.locator('#list21')).to_be_empty()
 assert p.evaluate("""codes=>!codes.some(code=>[localStorage,sessionStorage].some(s=>Object.values(s).some(v=>String(v).includes(code))))""",[INVITE_CODE,PARENT])
 p.close();print('PASS',width,'candidate' if candidate else 'baseline',flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:
  for width in (320,390):run(b,width)
