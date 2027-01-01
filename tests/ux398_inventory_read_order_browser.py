"""Synthetic slow initial inventory read after successful item registration."""
from pathlib import Path
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from ux394_inventory_history_loading_browser import API as Base,open_trial,wait
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role,case):
  super().__init__(role);self.case=case;self.old_hold=None;self.catalog_reads=[];self.new_items=[]
  self.old=[dict(id=f'old-{i:03}',name=f'架空旧品{i:03}',variant='',kind='equipment',stock=5) for i in range(200 if case=='page' else 1)]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/club_inventory_044':
   assert self.role=='coach'
   if m=='POST':
    d=r.request.post_data_json;assert d==dict(team_id='fixture-team',kind='equipment',name='架空新規備品',variant='小')
    self.new_items.append(dict(id='new-1',stock=0,**d));return r.fulfill(status=201,json=self.new_items[-1:])
   assert m=='GET'
   team=q['team_id'][0][3:];offset=int(q.get('offset',['0'])[0]);self.catalog_reads.append((team,offset))
   if len(self.catalog_reads)==1:self.old_hold=r;return
   rows=self.old+self.new_items if team=='fixture-team' else [dict(id='other',name='架空別団体備品',variant='',kind='equipment',stock=7)]
   return r.fulfill(json=rows[offset:offset+200])
  return super().respond(r)
def run(b,role,w,s,case):
 p=b.new_page(viewport=dict(width=w,height=844),is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role,case);fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#adminTab51')).to_be_hidden();expect(p.locator('#clubTrial042')).to_be_hidden()
  p.locator('#recordsTab49').click();p.locator('#manageTab45').click()
  assert not a.catalog_reads and not a.new_items and not a.writes
  p.locator('#logout20').click();p.close();print('PASS no inventory member reads or writes',role,w,s,flush=True);return
 trial,inv=open_trial(p);wait(p,lambda:a.old_hold is not None)
 inv.get_by_label('品目区分').select_option('equipment')
 inv.get_by_label('品目名').fill('架空新規備品')
 inv.get_by_label('サイズ・仕様（任意）').fill('小')
 inv.get_by_role('button',name='品目を登録',exact=True).click()
 new=inv.locator('article').filter(has_text='架空新規備品')
 expect(new).to_contain_text('在庫 0点',timeout=20000)
 expect(inv.get_by_text('品目を登録しました。',exact=True)).to_be_visible()
 expected=[('fixture-team',0)]*2+([('fixture-team',200)] if case=='page' else [])
 assert a.catalog_reads==expected,a.catalog_reads
 if case=='error':a.old_hold.fulfill(status=503,json={})
 else:a.old_hold.fulfill(json=a.old)
 p.wait_for_timeout(500)
 if BASE:
  if case=='old':expect(new).to_have_count(0)
  elif case=='error':expect(inv.get_by_text('在庫を取得できませんでした。',exact=True)).to_be_visible()
  else:wait(p,lambda:len(a.catalog_reads)>len(expected));assert a.catalog_reads==expected+[('fixture-team',200)]
 else:
  expect(new).to_contain_text('在庫 0点');expect(inv.get_by_text('品目を登録しました。',exact=True)).to_be_visible()
  expect(inv.get_by_text('在庫を取得できませんでした。',exact=True)).to_have_count(0)
  assert a.catalog_reads==expected,a.catalog_reads
 assert len(a.new_items)==1 and not a.writes and not a.calls
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#team21').select_option('fixture-other-team')
 trial,inv=open_trial(p);expect(inv.locator('article').filter(has_text='架空別団体備品')).to_be_visible()
 expect(inv.locator('article').filter(has_text='架空新規備品')).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('#clubTrialBody042')).to_be_empty()
 p.close();print('BASE' if BASE else 'NEW',role,w,s,case,'reads',a.catalog_reads,'registration writes',len(a.new_items),flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for case in ('old','error','page'):run(b,'coach',w,s,case)
    for role in ('parent','athlete'):run(b,role,w,s,'old')
