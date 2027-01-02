"""Fictional initial staff operations read finishes after an explicit save."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta180_jst_rollover_browser import CoachAPI
from diary_calendar_browser import fixture
from ux394_inventory_history_loading_browser import wait
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(CoachAPI):
 def __init__(self,role,case,kind='club'):
  super().__init__(role);self.case=case;self.kind=kind;self.staff_reads=[];self.staff_writes=[];self.old_hold=None
  self.old=dict(id='old',kind='shift',happened_on='2026-12-10',subject='架空旧勤務',note='',minutes=30,compensation_yen=None,voided=False)
  if kind!='club':self.old.update(kind='handover',minutes=None)
  self.new=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/training_team_settings' and self.role=='coach':
   assert m=='GET';return r.fulfill(json=[dict(team_id=q['team_id'][0][3:],team_kind=self.kind,show_fees=True,show_guardians=True,morning_fields=['condition'])])
  if u.path=='/rest/v1/staff_operations_045':
   assert self.role=='coach'
   if m=='POST':
    d=r.request.post_data_json
    assert d==dict(team_id='fixture-team',kind='shift' if self.kind=='club' else 'external',happened_on='2026-12-11',subject='架空新規勤務',note='架空運営メモ',minutes=75 if self.kind=='club' else None,compensation_yen=1200 if self.kind=='club' else None),d
    self.staff_writes.append((m,d));self.new=dict(id='new',voided=False,**d);return r.fulfill(status=201,json=[self.new])
   if m=='PATCH':
    assert q['team_id']==['eq.fixture-team'] and q['id']==['eq.new'] and r.request.post_data_json=={'voided':True}
    self.staff_writes.append((m,r.request.post_data_json));self.new['voided']=True
    return r.fulfill(json=[self.new])
   assert m=='GET' and q['order']==['happened_on.desc,id.desc'] and q['limit']==['100']
   team=q['team_id'][0][3:];self.staff_reads.append(team)
   if len(self.staff_reads)==1:self.old_hold=r;return
   if team!='fixture-team':return r.fulfill(json=[dict(self.old,subject='架空別団体勤務')])
   return r.fulfill(json=([self.new] if self.new else [])+[self.old])
  return super().respond(r)
def open_staff(p):
 p.locator('#adminTab51').click();panel=p.locator('#staffOperations045');expect(panel).to_be_visible()
 if not panel.evaluate('e=>e.open'):panel.locator(':scope>summary').click()
 return panel
def run(b,role,w,s,case,kind='club'):
 p=b.new_page(viewport=dict(width=w,height=844),is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role,case,kind);fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#adminTab51')).to_be_hidden();expect(p.locator('#staffOperations045')).to_be_hidden()
  p.locator('#recordsTab49').click();p.locator('#manageTab45').click()
  assert not a.staff_reads and not a.staff_writes
  p.locator('#logout20').click();p.close();print('PASS member no staff operation',role,w,s,flush=True);return
 panel=open_staff(p);wait(p,lambda:a.old_hold is not None)
 panel.get_by_label('日付',exact=True).fill('2026-12-11')
 if kind=='club':
  panel.get_by_label('スタッフ名').fill('架空新規勤務')
  panel.get_by_label('勤務時間（分）').fill('75')
  panel.get_by_label('報酬（円、任意）').fill('1200')
 else:
  panel.get_by_label('記録の種類').select_option('external')
  panel.get_by_label('件名').fill('架空新規勤務')
  expect(panel.get_by_label('勤務時間（分）')).to_have_count(0)
  expect(panel.get_by_label('報酬（円、任意）')).to_have_count(0)
 panel.get_by_label('運営メモ',exact=False).fill('架空運営メモ')
 panel.get_by_role('button',name='スタッフ運営記録を保存').click()
 new=panel.locator('article').filter(has_text='架空新規勤務')
 expect(new).to_contain_text('勤務 75分 ／ 報酬 1,200円' if kind=='club' else '外部指導員の活動')
 expect(panel.get_by_text('保存しました。',exact=True)).to_be_visible()
 assert a.staff_reads==['fixture-team']*2
 if case=='error':a.old_hold.fulfill(status=503,json={})
 else:a.old_hold.fulfill(json=[a.old])
 p.wait_for_timeout(500)
 if BASE:
  if case=='old':expect(new).to_have_count(0)
  else:expect(panel.get_by_text('スタッフ運営記録を取得できませんでした。',exact=True)).to_be_visible()
 else:
  expect(new).to_contain_text('架空運営メモ')
  expect(panel.get_by_text('保存しました。',exact=True)).to_be_visible()
  expect(panel.get_by_text('スタッフ運営記録を取得できませんでした。',exact=True)).to_have_count(0)
  assert a.staff_reads==['fixture-team']*2 and len(a.staff_writes)==1
  new.get_by_role('button',name='運営記録を取消').click()
  expect(new).to_contain_text('（取消済み）');expect(new.get_by_role('button')).to_have_count(0)
  expect(panel.get_by_text('取り消しました。',exact=True)).to_be_visible()
  assert a.staff_reads==['fixture-team']*3 and [m for m,d in a.staff_writes]==['POST','PATCH']
 assert len([m for m,d in a.staff_writes if m=='POST'])==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#team21').select_option('fixture-other-team');panel=open_staff(p)
 expect(panel.get_by_text('架空別団体勤務',exact=True)).to_be_visible();expect(new).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('#staffOpsBody045')).to_be_empty()
 p.close();print('BASE' if BASE else 'NEW',role,w,s,case,kind,'reads',a.staff_reads,'writes',[m for m,d in a.staff_writes],flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for case in ('old','error'):
     for kind in ('club','middle_school'):run(b,'coach',w,s,case,kind)
    for role in ('parent','athlete'):run(b,role,w,s,'old')
