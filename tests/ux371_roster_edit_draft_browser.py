"""Fictional coach athlete-editor draft, with athlete/guardian negative checks."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from beta158_roster_cards_browser import API as Roster
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(Roster):
 def __init__(self,role):
  super().__init__(role);self.roster_reads=0;self.writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes':
   if r.request.method!='GET':
    self.writes.append(r.request.method);raise AssertionError('No roster write intended')
   if q.get('select')==['id,name,grade,event,status,competition_category,user_id,team_id']:self.roster_reads+=1
  return super().respond(r)
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 p.set_default_timeout(6500);a=API(role);fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#adminTab51')).to_be_hidden();expect(p.locator('#form21')).to_be_hidden();assert not a.roster_reads and not a.writes
  p.close();print('PASS hidden',role,width,scale,flush=True);return
 p.locator('#adminTab51').click();root=p.locator('#list21');form=p.locator('#form21');name=p.locator('#name21')
 rows=a.athletes['fixture-team'];A=root.locator('.rosterCard158').filter(has_text=rows[0]['name']).first;B=root.locator('.rosterCard158').filter(has_text=rows[1]['name']).first
 edit=lambda c:c.get_by_role('button',name='編集',exact=True).click()
 asks=[];accept=[False]
 def dialog(d):
  asks.append(d.message)
  d.accept() if accept[0] else d.dismiss()
 p.on('dialog',dialog)
 # New registration draft, even when the form is folded.
 p.locator('#eventOpenAthleteRegistrationV1').click();name.fill('架空の新規下書き')
 p.locator('#eventOpenAthleteRegistrationV1').click();edit(A)
 if BASE:
  expect(name).to_have_value(rows[0]['name']);assert not asks
 else:
  expect(form).to_be_hidden();assert len(asks)==1 and '保存していない' in asks[-1]
  p.locator('#eventOpenAthleteRegistrationV1').click();expect(name).to_have_value('架空の新規下書き')
  accept[0]=True;edit(A);accept[0]=False
 expect(name).to_have_value(rows[0]['name']);name.fill('架空の訂正');cat=p.locator('#competitionCategory70');cat.select_option('female')
 p.locator('#athleteEventChoices157 > summary').click();p.locator('#athleteEventCustom157').fill('架空種目下書き')
 # Same editor is a reopen, not a new edit: no confirmation and no discarded data.
 p.locator('#eventOpenAthleteRegistrationV1').click();before=len(asks);edit(A)
 if BASE:
  expect(name).to_have_value(rows[0]['name']);expect(cat).to_have_value('male');expect(p.locator('#athleteEventCustom157')).to_have_value('')
  name.fill('架空の訂正')
 else:
  expect(name).to_have_value('架空の訂正');expect(cat).to_have_value('female');expect(p.locator('#athleteEventCustom157')).to_have_value('架空種目下書き');assert len(asks)==before
 edit(B)
 if BASE:
  expect(name).to_have_value(rows[1]['name']);name.fill('架空更新する前')
 else:
  expect(name).to_have_value('架空の訂正');assert len(asks)==before+1
 reads=a.roster_reads;p.locator('#refresh21').click()
 if BASE:
  expect(form).to_be_hidden();expect(name).to_have_value('');expect(A).to_be_visible();assert a.roster_reads>reads
 else:
  expect(name).to_have_value('架空の訂正');assert a.roster_reads==reads and len(asks)==before+2
  accept[0]=True;edit(B);accept[0]=False;expect(name).to_have_value(rows[1]['name'])
  # An untouched edit can switch to another athlete without a prompt.
  n=len(asks);edit(A);expect(name).to_have_value(rows[0]['name']);assert len(asks)==n
  p.locator('#cancel21').click();expect(form).to_be_hidden();expect(name).to_have_value('')
  p.locator('#team21').select_option('fixture-other-team');expect(A).to_have_count(0);expect(form).to_be_hidden()
 assert not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(root).to_be_empty();expect(name).to_have_value('')
 p.close();print('BASELINE lost new/same/other/refresh drafts' if BASE else 'PASS draft retained, no repeat read, intentional discard and scope/logout',role,width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for width,scale in ((320,125),(390,200)):run(b,role,width,scale)
