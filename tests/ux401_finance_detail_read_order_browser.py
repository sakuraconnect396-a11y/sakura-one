"""Synthetic cash and expense-rule responses delayed past a successful registration."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta180_jst_rollover_browser import CoachAPI,API as FamilyAPI,open_details
from diary_calendar_browser import fixture
from ux394_inventory_history_loading_browser import wait
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(CoachAPI):
 def __init__(self,role,kind,case):
  super().__init__(role);self.kind=kind;self.case=case
  self.details=[];self.saved=[];self.held=None;self.finances=[]
  self.table='club_cash_entries_041' if kind=='cash' else 'club_expense_rules_041'
  self.old=[dict(id='old-'+str(i),title='架空旧記録'+str(i),amount=100,kind='expense',occurred_on='2026-12-10',location_id=None,course=None,voided=False,from_month='2026-12-01',to_month=None) for i in range(200 if case=='page' else 1)]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/rpc/club_finance_rows_041':
   assert self.role=='coach' and m=='POST';d=r.request.post_data_json;self.finances.append(d);return r.fulfill(json=[])
  if u.path in ('/rest/v1/club_cash_entries_041','/rest/v1/club_expense_rules_041'):
   assert self.role=='coach'
   if u.path!='/rest/v1/'+self.table:
    assert m=='GET';return r.fulfill(json=[])
   if m=='POST':
    d=r.request.post_data_json;expected=dict(team_id='fixture-team',title='架空新規記録',amount=1234,location_id=None,course=None)
    expected.update(dict(kind='expense',occurred_on='2026-12-11') if self.kind=='cash' else dict(from_month='2026-12-01',to_month=None))
    assert d==expected,(d,expected)
    self.saved.append(dict(id='new',voided=False,**d));return r.fulfill(status=201,json=self.saved[-1:])
   assert m=='GET'
   team=q['team_id'][0][3:];offset=int(q.get('offset',['0'])[0]);self.details.append((team,offset))
   if len(self.details)==1:self.held=r;return
   if team!='fixture-team':return r.fulfill(json=[dict(self.old[0],title='架空別団体記録')])
   rows=self.saved+self.old
   return r.fulfill(json=rows[offset:offset+200] if self.kind=='rules' else rows[:50])
  return super().respond(r)
class NoFinanceAPI(FamilyAPI):
 def __init__(self,role):
  super().__init__(role);self.finance_accesses=[]
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path in ('/rest/v1/club_cash_entries_041','/rest/v1/club_expense_rules_041','/rest/v1/rpc/club_finance_rows_041'):
   self.finance_accesses.append(u.path);return r.fulfill(status=403,json={})
  return super().respond(r)
def open_panel(p,kind):
 p.locator('#adminTab51').click();panel=p.locator('#clubFinance041');open_details(panel)
 title='入出金の登録・取消' if kind=='cash' else '固定経費のルール'
 box=panel.locator('details').filter(has=p.get_by_text(title,exact=True))
 expect(box).to_be_visible();open_details(box)
 return panel,box
def run(b,role,w,s,kind,case):
 p=b.new_page(viewport=dict(width=w,height=844),is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role,kind,case) if role=='coach' else NoFinanceAPI(role);fixture(p,a,ROOT,True)
 if role!='coach':
  p.locator('#recordsTab49').click();expect(p.locator('#clubFinance041')).to_be_hidden();expect(p.locator('#clubFinanceBody041')).to_be_empty()
  assert not a.finance_accesses and not a.writes;p.close();print('PASS member finance absent',role,w,s,flush=True);return
 panel,box=open_panel(p,kind);wait(p,lambda:a.held is not None)
 form=box.locator('form').first
 form.get_by_label('名目').fill('架空新規記録')
 form.get_by_label('金額（円）').fill('1234')
 if kind=='cash':
  form.get_by_label('入出金の種類').select_option('expense')
  form.get_by_label('入出金日').fill('2026-12-11')
 else:form.get_by_label('開始月').fill('2026-12')
 form.get_by_role('button',name='入出金を保存' if kind=='cash' else '固定経費ルールを保存').click()
 new=box.get_by_text('架空新規記録',exact=False)
 expect(new).to_contain_text('1234円')
 expect(form.get_by_text('保存しました。',exact=True)).to_be_visible()
 expected=[('fixture-team',0)]*2+([('fixture-team',200)] if case=='page' else [])
 assert a.details==expected,a.details
 if case=='error':a.held.fulfill(status=503,json={})
 else:a.held.fulfill(json=a.old)
 p.wait_for_timeout(500)
 error='入出金一覧を取得できませんでした。' if kind=='cash' else '固定経費を取得できませんでした。'
 if BASE:
  if case=='old':expect(new).to_have_count(0)
  elif case=='error':expect(box.get_by_text(error,exact=True)).to_be_visible()
  else:
   wait(p,lambda:len(a.details)>len(expected));assert a.details==expected+[('fixture-team',200)]
   expect(new).to_have_count(0)
 else:
  expect(new).to_contain_text('1234円')
  expect(box.get_by_text(error,exact=True)).to_have_count(0)
  assert a.details==expected,a.details
 assert len(a.saved)==1 and len(a.finances)==2
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#team21').select_option('fixture-other-team');panel,box=open_panel(p,kind)
 expect(box.get_by_text('架空別団体記録',exact=False)).to_be_visible();expect(box.get_by_text('架空新規記録',exact=False)).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('#clubFinanceBody041')).to_be_empty()
 p.close();print('BASE' if BASE else 'NEW',role,w,s,kind,case,'detail reads',a.details,'saved',len(a.saved),flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for kind,case in (('cash','old'),('cash','error'),('rules','old'),('rules','error'),('rules','page')):run(b,'coach',w,s,kind,case)
    for role in ('athlete','parent'):run(b,role,w,s,'cash','old')
