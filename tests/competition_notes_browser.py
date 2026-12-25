"""Fixture read/write: existing competition note field, no real DB or users."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
beta='beta' in str(root)
NOTE='前半は落ち着いて\n後半はペースアップ。<img src=x onerror="window.noteAttack=1">'+'長い備考'*50
NEW='前半の反省\n次はラストを意識'
def rec(id,name,note):
 return dict(id=id,competition_date='2026-12-10',competition_name=name,event='800m',result_value=125,result_unit='seconds',wind=None,official=True,approval_status='approved',notes=note)
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.record_rows={'a':[rec('one','架空大会',NOTE),rec('blank','空欄の記録','  \n ')], 'c':[rec('other','別選手の大会','別選手の備考')], 'sibling':[rec('sib','兄弟の大会','別の子の備考')], 'd':[rec('d','別チームの大会','別チームの備考')]};self.record_reads=[];self.writes=[];self.fail=True
 def respond(self,route):
  req=route.request;u=urlsplit(req.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event'] and q.get('status')==['eq.active']:
   assert self.role=='coach'
   team=q['team_id'][0];rows=[dict(id='a',name='架空 Ａ'),dict(id='c',name='架空C')] if team=='eq.fixture-team' else [dict(id='d',name='別チーム選手')]
   return route.fulfill(json=rows if q['offset']==['0'] else [])
  if u.path=='/rest/v1/competition_records':
   if req.method=='POST':
    assert self.role!='parent';data=req.post_data_json;assert data['team_id']=='fixture-team' and data['athlete_id']=='a' and data['notes']==NEW
    assert data['approval_status']==('approved' if self.role=='coach' else 'pending')
    assert not self.writes, 'must not repeat POST'
    self.record_rows['a'].insert(0,data);self.writes.append(data)
    return route.fulfill(status=503,json={'message':'lost response after commit'})
   if req.method=='GET' and q.get('select')==['id'] and 'id' in q:
    athlete=q['athlete_id'][0].removeprefix('eq.');id=q['id'][0].removeprefix('eq.')
    return route.fulfill(json=[{'id':r['id']} for r in self.record_rows[athlete] if r['id']==id])
   if q.get('order')==['competition_date.desc,id.desc']:
    athlete=q['athlete_id'][0].removeprefix('eq.'); team=q['team_id'][0];assert team==('eq.fixture-other-team' if athlete=='d' else 'eq.fixture-team')
    assert athlete in (['a','sibling'] if self.role=='parent' else ['a'] if self.role=='athlete' else ['a','c','d'])
    fields=q['select'][0].split(',');self.record_reads.append((athlete,'notes' in fields))
    if self.role=='parent':assert 'notes' not in fields
    return route.fulfill(json=[{k:v for k,v in r.items() if k in fields} for r in self.record_rows[athlete]] if q['offset']==['0'] else [])
  return super().respond(route)
def check(b,role,baseline=False):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API(role);fixture(p,api,root,beta);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope > summary').click();panel.locator('#competitionAthlete56').select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope > summary').click()
 card=panel.locator('[data-competition-record="one"]');expect(card).to_be_visible()
 if baseline:
  assert not api.record_reads[-1][1] and NOTE not in card.inner_text();p.close();print('REPRO saved note omitted from history');return
 if role=='parent':
  assert not api.record_reads[-1][1];expect(card.locator('[data-competition-note]')).to_have_count(0)
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  sibling=p.locator('#member22 details').filter(has=p.locator('summary').filter(has_text='架空のとても長いお子さんの名前').filter(has_text='競技記録'))
  sibling.locator(':scope > summary').click();expect(sibling.get_by_text('兄弟の大会',exact=True)).to_be_visible();assert all(not n for _,n in api.record_reads)
  expect(sibling.locator('[data-competition-note]')).to_have_count(0)
 else:
  assert api.record_reads[-1]==('a',True)
  expect(card.locator('[data-competition-note]')).to_have_text(NOTE)
  assert card.locator('[data-competition-note]').evaluate("e=>getComputedStyle(e).whiteSpace")== 'pre-wrap'
  expect(card.locator('img')).to_have_count(0);assert not p.evaluate('window.noteAttack')
  expect(panel.locator('[data-competition-record="blank"] [data-competition-note]')).to_have_count(0)
  compact=panel.locator('.competitionEntry165')
  if compact.count():
   expect(compact).to_have_js_property('open',False);expect(compact.locator('form')).to_be_hidden()
   compact.locator(':scope>summary').click();form=compact.locator('form')
  else:form=panel.locator('form').filter(has=p.get_by_role('heading',name='競技記録を登録'))
  expect(form).to_be_visible()
  form.locator('[name=name]').fill('新しい架空大会');form.locator('[name=event]').fill('800m');form.locator('[name=result]').fill('2:02.10')
  note=form.locator('[name=notes]');expect(note).to_have_attribute('maxlength','500');assert note.evaluate("e=>e.tagName")=='TEXTAREA';note.fill(NEW)
  if compact.count():
   compact.locator(':scope>summary').click();expect(form).to_be_hidden()
   compact.locator(':scope>summary').click();expect(note).to_have_value(NEW)
  form.locator('button[type=submit]').click()
  verify=form.get_by_role('button',name='登録状況を確認する');expect(verify).to_be_visible();expect(note).to_have_value(NEW)
  if compact.count():
   compact.locator(':scope>summary').click();expect(compact.locator(':scope>summary')).to_contain_text('登録状況を確認')
   compact.locator(':scope>summary').click();expect(note).to_have_value(NEW);expect(verify).to_be_visible()
  verify.click();expect(panel.get_by_text('新しい架空大会',exact=True)).to_be_visible()
  expect(panel.locator('[data-competition-record="'+api.writes[0]['id']+'"] [data-competition-note]')).to_have_text(NEW)
  assert len(api.writes)==1
  if role=='coach':
   panel.locator('#competitionAthlete56').select_option('c');expect(panel.get_by_text('別選手の大会',exact=True)).to_be_visible()
   expect(panel.locator('[data-competition-record="one"]')).to_have_count(0)
   p.locator('#team21').select_option('fixture-other-team');expect(panel.locator('#competitionAthlete56')).to_have_value('')
   panel.locator('#competitionAthlete56').select_option('d');expect(panel.get_by_text('別チームの大会',exact=True)).to_be_visible()
   expect(panel.locator('[data-competition-record="other"]')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();expect(p.locator('[data-competition-note]')).to_have_count(0);p.close()
 print('PASS competition notes',role,flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  if os.getenv('REPRO'):check(b,'athlete',True)
  else:
   for role in ('athlete','coach','parent'):check(b,role)
  if not os.getenv('REPRO'):
   p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
   p.route('**/*',lambda r:r.fulfill(path=root/'demo-competition-notes-v1.html') if urlsplit(r.request.url).path=='/demo-competition-notes-v1.html' else r.abort())
   p.goto('https://fixture.invalid/demo-competition-notes-v1.html');p.add_style_tag(content='html{font-size:125%}')
   expect(p.locator('[data-competition-note]')).to_be_visible()
   p.locator('#note').fill(NEW);p.locator('#preview').click();expect(p.locator('[data-competition-note]')).to_have_text(NEW)
   p.locator('#role').select_option('parent');expect(p.locator('#entry')).to_be_hidden();expect(p.locator('[data-competition-note]')).to_have_count(0)
   p.locator('#role').select_option('coach');expect(p.locator('[data-competition-note]')).to_have_text(NEW)
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close();print('PASS login-free competition notes demo',flush=True)
