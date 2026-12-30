"""Server-derived setup badge: every active linked child independently, no dismiss, no fee/consent requirement."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta185_week_choice_receipt_browser import API as WeekAPI,choose,save,reload
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_SETUP_SHOT')
class API(WeekAPI):
 def __init__(self,role,store=None):
  super().__init__(role);self.setup_rows=store if store is not None else {};self.errors=set();self.mode='success';self.reads259=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);method=r.request.method
  if u.path=='/rest/v1/practice_week_090':
   assert self.role!='coach','Coach must not read family-only plan'
   assert q.get('team_id')==['eq.fixture-team'] or method=='POST'
   if method=='GET':
    id=q.get('athlete_id',[''])[0][3:];assert id in (['a','sibling'] if self.role=='parent' else ['a'])
    self.reads259.append(id)
    if id in self.errors:return r.fulfill(status=503,json={})
    return r.fulfill(json=[self.setup_rows[id]] if id in self.setup_rows else [])
   d=r.request.post_data_json;id=d.get('athlete_id') or q['athlete_id'][0][3:]
   self.writes.append((method,d,dict(q)));assert id in (['a','sibling'] if self.role=='parent' else ['a'])
   saved=dict(self.setup_rows.get(id,{}),**d)
   if self.mode=='reject':return r.fulfill(status=503,json={})
   self.setup_rows[id]=saved
   if self.mode=='lost-ack':return r.fulfill(status=503,json={})
   return r.fulfill(json=[saved])
  return super().respond(r)
def plan(id):return dict(team_id='fixture-team',athlete_id=id,course='weekly',days=4,age_band=None,revision='existing')
def mount(b,role,rows=None):
 p=b.new_page(viewport={'width':390 if SHOT else 320,'height':820},is_mobile=True,has_touch=True,service_workers='block')
 if not SHOT:p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role,rows);cal=fixture(p,a,ROOT,True);p.locator('#homeTab45').tap();return p,a,cal
def pending_setup(p):
 badge=p.locator('#setupNavBadge259')
 if '--beta314' in sys.argv:
  # Pending setup is an accessible description, separate from unread counts.
  expect(badge).to_be_hidden()
  expect(p.locator('#scheduleTab49')).to_have_attribute('aria-describedby','setupNavDescription259')
  expect(p.locator('#setupNavDescription259')).not_to_be_empty()
 else:
  expect(badge).to_be_visible()
def run(b,role):
 p,a,c=mount(b,role);card=p.locator('#setupAttention259');badge=p.locator('#setupNavBadge259');target=lambda id:card.locator('[data-setup-target259="'+id+'"]')
 if BASE:
  expect(card).to_have_count(0);expect(badge).to_have_count(0)
  if SHOT and role=='athlete':p.screenshot(path=SHOT)
  p.close();print('BASELINE no persistent setup indicator',role,flush=True);return
 if role=='coach':
  expect(card).to_be_hidden();expect(badge).to_be_hidden();assert not a.reads259;p.close();return
 expect(card).to_be_visible();pending_setup(p);expect(target('a')).to_be_visible()
 if role=='parent':expect(target('sibling')).to_be_visible()
 if SHOT and role=='athlete':p.screenshot(path=SHOT)
 p.locator('#recordsTab49').tap();pending_setup(p)
 p.locator('#homeTab45').tap();expect(target('a')).to_be_visible()
 # Closing, opening and typing the setting is not completion.
 target('a').tap();w=c.locator('.week90');expect(w.locator('summary')).to_contain_text('設定必須');expect(w.locator('form')).to_be_visible()
 choose(w,'weekly','secondary_plus',('火曜',));pending_setup(p)
 a.mode='reject';save(w).tap();expect(w.locator('summary')).to_contain_text('保存結果の確認が必要');pending_setup(p)
 reload(w).tap();expect(w.locator('summary')).to_contain_text('設定必須');pending_setup(p)
 if not w.evaluate('x=>x.open'):w.locator('summary').tap()
 choose(w,'weekly','secondary_plus',('火曜',));a.mode='success';save(w).tap()
 expect(w.locator('summary')).to_contain_text('週1・中学生以上・火')
 if role=='athlete':
  expect(badge).to_be_hidden()
  p.locator('#homeTab45').tap();expect(card).to_be_hidden()
  a.errors.add('a');p.locator('#scheduleTab49').tap();p.locator('#homeTab45').tap()
  expect(card.locator('[data-setup-retry259]')).to_be_visible();pending_setup(p);expect(target('a')).to_have_count(0)
  a.errors.clear();card.locator('[data-setup-retry259]').tap();expect(badge).to_be_hidden()
  assert not a.fee_reads
 else:
  pending_setup(p);p.locator('#homeTab45').tap();expect(target('a')).to_have_count(0);expect(target('sibling')).to_be_visible()
  target('sibling').tap();expect(c.get_by_label('選手の表示')).to_have_value('sibling')
  expect(w.locator('form')).to_be_visible();expect(w.locator('summary')).to_contain_text('設定必須')
  choose(w,'weekly','secondary_plus',('火曜',));a.mode='lost-ack';save(w).tap();expect(w.locator('summary')).to_contain_text('保存結果の確認が必要');pending_setup(p)
  reload(w).tap();expect(w.locator('summary')).to_contain_text('週1・中学生以上・火');expect(badge).to_be_hidden()
  assert a.setup_rows['sibling']['athlete_id']=='sibling'
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(badge).to_be_hidden();expect(card).to_be_hidden();p.close()
 # Separate login shows persisted completion (age is not a mandatory choice).
 rows={'a':plan('a'),**({'sibling':plan('sibling')} if role=='parent' else {})}
 p,a,c=mount(b,role,rows);expect(p.locator('#setupAttention259')).to_be_hidden();expect(p.locator('#setupNavBadge259')).to_be_hidden();assert not a.writes;p.close()
 print('PASS server-confirmed save and readback, no dismissal, scoped sibling, error/retry, re-login',role,flush=True)
def draft_guard(b):
 p,a,c=mount(b,'athlete');badge=p.locator('#setupNavBadge259');card=p.locator('#setupAttention259')
 pending_setup(p);p.locator('#scheduleTab49').tap()
 c.locator('[data-upper-date-add252="2026-12-13"]').tap()
 form=c.locator('form.schedule-editor037');expect(form).to_be_visible()
 form.locator('[name=title]').fill('架空の保存前予定')
 p.locator('#homeTab45').tap();expect(card).to_be_visible()
 card.locator('[data-setup-target259="a"]').tap()
 expect(form.locator('[name=title]')).to_have_value('架空の保存前予定')
 expect(form.locator('[data-setup-draft259]')).to_be_visible();pending_setup(p)
 assert not a.writes;p.close();print('PASS existing unsaved personal schedule preserved by setup shortcut',flush=True)
def invalid_scope(b):
 p,a,c=mount(b,'athlete',{'a':plan('other')})
 card=p.locator('#setupAttention259');expect(card.locator('[data-setup-retry259]')).to_be_visible()
 pending_setup(p);expect(card.locator('[data-setup-target259]')).to_have_count(0)
 assert not a.writes;p.close();print('PASS mismatched row does not clear marker or assign another athlete',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
   if not BASE:draft_guard(b);invalid_scope(b)
