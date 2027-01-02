"""Synthetic same-day injury diary identity and authorized labels; no real accounts."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as GoalAPI
from diary_calendar_browser import fixture

ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(GoalAPI):
 def __init__(self,role):
  super().__init__(role);self.log_reads=[];self.injury_writes=[];self.visible_parent=True
  self.logs=[dict(id=f'd{i:02}',log_date='2026-12-09',session_kind='morning',distance_km=1) for i in range(29)]
  self.logs += [dict(id='morning-a',log_date='2026-12-10',session_kind='morning'),dict(id='morning-b',log_date='2026-12-10',session_kind='morning'),dict(id='night',log_date='2026-12-10',session_kind='evening'),dict(id='unspecified',log_date='2026-12-11',session_kind=None)]
  self.entries=[dict(id='i1',occurred_on='2026-12-10',area='架空関連A',status='rehab',kind='athlete',diary_id='morning-a'),dict(id='i2',occurred_on='2026-12-10',area='架空関連B',status='rehab',kind='coach',diary_id='morning-b'),dict(id='i3',occurred_on='2026-12-11',area='架空未共有',status='rehab',kind='athlete',diary_id='unavailable')]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);method=r.request.method
  if u.path=='/rest/v1/training_logs' and q.get('select')==['id,log_date,distance_km,duration_minutes,intensity,session_kind']:
   assert method=='GET' and q['team_id']==['eq.fixture-team'] and q['order']==['log_date,id'];self.log_reads.append(q['athlete_id'][0])
   return r.fulfill(json=self.logs if q['athlete_id']==['eq.a'] and (self.role!='parent' or self.visible_parent) else [])
  if u.path=='/rest/v1/rpc/read_health_040' and r.request.post_data_json['requested']==['injury']:
   d=r.request.post_data_json;assert d['t']=='fixture-team'
   return r.fulfill(json=[dict(field='injury',day=e['occurred_on'],id=e['id'],entry=e) for e in self.entries if d['a']=='a' and d['from_date']<=e['occurred_on']<=d['through_date']])
  if u.path=='/rest/v1/rpc/can_write_injury_note_040':
   assert self.role=='coach';return r.fulfill(json=True)
  if u.path=='/rest/v1/injury_entries':
   d=r.request.post_data_json;assert method=='POST' and self.role in ('athlete','coach') and d['team_id']=='fixture-team' and d['athlete_id']=='a';self.injury_writes.append(d)
   self.entries.append(dict(d,id='new'));return r.fulfill(json=[])
  return super().respond(r)

def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);fixture(p,a,ROOT,True)
 p.locator('#recordsTab49').click();dev=p.locator('#development038');dev.locator(':scope>summary').click();dev.get_by_role('button',name='怪我・体調',exact=True).click()
 cards=dev.locator('.injury-card149');expect(cards).to_have_count(3)
 labelA='2026-12-10' if BASE else '2026-12-10 ／ 1部 ／ 午前練習'
 labelB='2026-12-10' if BASE else '2026-12-10 ／ 2部 ／ 午前練習'
 expect(cards.filter(has_text='架空関連A')).to_contain_text(labelA)
 expect(cards.filter(has_text='架空関連B')).to_contain_text(labelB)
 expect(cards.filter(has_text='架空未共有').get_by_text('関連する練習日誌',exact=True)).to_have_count(0)
 picker=dev.locator('select[name=diary_id]')
 if role=='parent':
  expect(picker).to_have_count(0);expect(dev.get_by_role('button',name='経過を記録')).to_have_count(0)
  a.visible_parent=False;dev.get_by_label('育成記録の選手').select_option('sibling');expect(cards).to_have_count(0)
  dev.get_by_label('育成記録の選手').select_option('a');expect(cards).to_have_count(3)
  expect(cards.get_by_text('関連する練習日誌',exact=True)).to_have_count(0)
  assert not a.injury_writes
 else:
  expect(picker).to_be_visible()
  opts=picker.locator('option').evaluate_all('(xs)=>xs.map(x=>[x.value,x.textContent])')
  assert len(opts)==31 and opts[0][0]=='' and opts[1][0]=='unspecified'
  labels=dict(opts);assert labels['morning-a']==labelA and labels['morning-b']==labelB
  assert labels['night']==('2026-12-10' if BASE else '2026-12-10 ／ 3部 ／ 夜練習')
  assert labels['unspecified']==('2026-12-11' if BASE else '2026-12-11 ／ 時間帯未指定')
  assert labels['d03']==('2026-12-09' if BASE else '2026-12-09 ／ 4部 ／ 午前練習') and 'd02' not in labels
  assert len(set(labels.values()))==(4 if BASE else 31)
  form=picker.locator('xpath=ancestor::form')
  form.locator('[name=occurred_on]').fill('2026-12-11')
  form.locator('[name=area]').fill('架空の新規記録')
  # Existing raw diary identity must not change with its label.
  picker.select_option('morning-b')
  form.get_by_role('button',name='コーチの注意事項を記録' if role=='coach' else '経過を記録',exact=True).click()
  expect(cards.filter(has_text='架空の新規記録')).to_contain_text(labelB)
  assert len(a.injury_writes)==1 and a.injury_writes[0]['diary_id']=='morning-b' and a.injury_writes[0]['kind']==role
  print('BASE' if BASE else 'NEW',role,width,scale,'unique labels',len(set(labels.values())), 'of',len(labels),'writes',len(a.injury_writes),flush=True)
  if role=='coach':
   dev.get_by_label('育成記録の選手').select_option('c');expect(cards).to_have_count(0)
   expect(picker.locator('option')).to_have_count(1)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);expect(picker).to_have_count(0);p.close()
 print('PASS injury related diary scope, labels and payload',role,width,scale,'log reads',len(a.log_reads),flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('athlete','parent','coach'):
    for width,scale in ((320,125),(390,200)):run(b,role,width,scale)
