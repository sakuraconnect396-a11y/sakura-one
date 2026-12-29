"""Fictional coach record drafts must survive switching athletes without crossing scopes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
from training_planner_browser import login
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.saved=[];self.writes=[];self.reads302=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);t=q.get('team_id',['eq.'])[0][3:];m=r.request.method
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event'] and q.get('status')==['eq.active']:
   assert self.role=='coach'
   rows=[dict(id='a',name='架空 Ａ'),dict(id='c',name='架空C')] if t=='fixture-team' else [dict(id='d',name='架空別チーム')]
   return r.fulfill(json=rows if q['offset']==['0'] else [])
  if u.path=='/rest/v1/competition_records':
   if m=='POST':
    d=r.request.post_data_json;self.writes.append(d)
    assert self.role=='coach' and d['team_id']=='fixture-team' and d['athlete_id']=='a' and d['approval_status']=='approved'
    self.saved.append(d);return r.fulfill(json=[dict(id=d['id'])])
   if q.get('order')==['competition_date.desc,id.desc']:
    athlete=q['athlete_id'][0][3:];self.reads302.append((t,athlete))
    return r.fulfill(json=[d for d in self.saved if d['team_id']==t and d['athlete_id']==athlete] if q.get('offset')==['0'] else [])
   if q.get('select')==['id'] and 'id' in q:
    return r.fulfill(json=[dict(id=d['id']) for d in self.saved if d['team_id']==t and d['athlete_id']==q['athlete_id'][0][3:] and d['id']==q['id'][0][3:]])
  return super().respond(r)
def open_entry(panel):
 entry=panel.locator('.competitionEntry165');expect(entry).to_be_visible()
 if not entry.evaluate('e=>e.open'):entry.locator(':scope>summary').click()
 form=entry.locator('form');expect(form).to_be_visible();return form
def fill(form,title):
 form.locator('[name=date]').fill('2026-12-09')
 form.locator('[name=name]').fill(title)
 form.get_by_label('種目を選ぶ').select_option('1500m')
 form.locator('[name=result]').fill('4:30.25')
 form.locator('[name=wind]').fill('1.2')
 form.locator('[name=official]').select_option('no')
 form.locator('[name=notes]').fill('架空備考')
def verify(form,title):
 for name,value in [('date','2026-12-09'),('name',title),('result','4:30.25'),('event','1500m'),('unit','seconds'),('wind','1.2'),('official','no'),('notes','架空備考')]:
  expect(form.locator('[name='+name+']')).to_have_value(value)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 p.on('dialog',lambda d:d.accept())
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 [data-member-competition169=parent]')
  if not panel.evaluate('e=>e.open'):panel.locator(':scope>summary').click()
  expect(panel.locator('.competitionEntry165')).to_have_count(0)
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling');expect(p.locator('#member22 .competitionEntry165')).to_have_count(0)
  assert not a.writes;p.close();print('PASS parent view only',w,s,flush=True);return
 if role=='athlete':
  panel=p.locator('#member22 [data-member-competition169=athlete]')
  if not panel.evaluate('e=>e.open'):panel.locator(':scope>summary').click()
  form=open_entry(panel);fill(form,'架空本人の未登録記録')
  p.locator('#homeTab45').click();p.locator('#recordsTab49').click()
  if not panel.evaluate('e=>e.open'):panel.locator(':scope>summary').click()
  form=open_entry(panel);verify(form,'架空本人の未登録記録')
  assert not a.writes;p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close();print('PASS athlete existing own scope draft',w,s,flush=True);return
 panel=p.locator('#competition56')
 panel.locator(':scope>summary').click()
 picker=panel.locator('#competitionAthlete56');picker.select_option('a')
 form=open_entry(panel);fill(form,'架空Aの未登録記録')
 picker.select_option('c');form=open_entry(panel);expect(form.locator('[name=name]')).to_have_value('')
 fill(form,'架空Cの未登録記録')
 picker.select_option('a');form=open_entry(panel)
 if BASE:
  expect(form.locator('[name=name]')).to_have_value('');expect(form.locator('[name=result]')).to_have_value('')
  print('BASELINE loses unsaved entry after switching selected athlete twice',flush=True);assert not a.writes;p.close();return
 verify(form,'架空Aの未登録記録');expect(form.get_by_text('未登録の入力を復元しました。',exact=False)).to_be_visible()
 picker.select_option('c');form=open_entry(panel);verify(form,'架空Cの未登録記録')
 form.get_by_role('button',name='未登録の入力をクリア').click();expect(form.locator('[name=name]')).to_have_value('')
 picker.select_option('a');form=open_entry(panel);verify(form,'架空Aの未登録記録')
 p.locator('#team21').select_option('fixture-other-team');expect(picker.locator('option')).to_have_count(2)
 picker.select_option('d');form=open_entry(panel);expect(form.locator('[name=name]')).to_have_value('')
 p.locator('#team21').select_option('fixture-team');expect(picker.locator('option')).to_have_count(3)
 picker.select_option('a');form=open_entry(panel);verify(form,'架空Aの未登録記録')
 assert not a.writes
 form.locator('button[type=submit]').click();expect(panel.get_by_text('架空Aの未登録記録',exact=True)).to_be_visible()
 assert len(a.writes)==1 and a.writes[0]['result_value']==270.25
 picker.select_option('c');form=open_entry(panel);expect(form.locator('[name=name]')).to_have_value('')
 fill(form,'架空ログアウト前の入力')
 picker.select_option('a');form=open_entry(panel);expect(form.locator('[name=name]')).to_have_value('')
 p.locator('#logout20').click();login(p);p.locator('#recordsTab49').click();panel=p.locator('#competition56')
 if panel.evaluate('e=>e.open'):panel.locator(':scope>summary').click()
 panel.locator(':scope>summary').click()
 picker=panel.locator('#competitionAthlete56');picker.select_option('c')
 form=open_entry(panel);expect(form.locator('[name=name]')).to_have_value('')
 assert len(a.writes)==1 and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS coach draft scope, restore, clear, exact save, logout',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in (((320,125),) if BASE else ((320,125),(390,200))):
    for role in (('coach',) if BASE else ('coach','athlete','parent')):run(b,role,w,s)
