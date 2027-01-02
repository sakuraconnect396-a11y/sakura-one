"""Synthetic old response after successful pace save: all three owner roles."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta295_pace_result_scope_browser import API as Base,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role,case):
  super().__init__(role);self.case=case;self.pace_held396=None;self.pace_reads396=[]
  self.old=[dict(id=f'p{i:03}',name=f'架空旧設定{i}',distance=1500,seconds=270,segment=400) for i in range(200)] if case=='page' else self.paces[:]
  self.paces=self.old[:]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/saved_paces' and r.request.method=='GET':
   offset=int(q.get('offset',['0'])[0]);self.pace_reads396.append(offset)
   if len(self.pace_reads396)==1:
    self.pace_held396=r;return
   return r.fulfill(json=self.paces[offset:offset+200])
  return super().respond(r)
def wait(p,cond):
 for _ in range(160):
  if cond():return
  p.wait_for_timeout(25)
 assert cond()
def run(b,role,w,z,case):
 p=b.new_page(viewport=dict(width=w,height=844),is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{z}%')")
 a=API(role,case);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click();dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 panel=dev.locator('[data-pace-tool267]');panel.locator(':scope>summary').click();f=panel.locator('form')
 wait(p,lambda:a.pace_held396 is not None);assert a.pace_reads396==[0]
 f.locator('[name=name]').fill('架空新規1500m');f.locator('[name=distance]').fill('1500');f.locator('[name=seconds]').fill('4:30');f.get_by_role('button',name='計算').click()
 panel.get_by_role('button',name='通過タイムを保存',exact=True).click()
 new=panel.get_by_role('button',name='架空新規1500m',exact=True)
 expect(new).to_be_visible(timeout=15000)
 expect(panel.get_by_role('button',name='保存済み',exact=True)).to_be_disabled()
 expected=[0,0,200] if case=='page' else [0,0]
 assert a.pace_reads396==expected,a.pace_reads396
 if case=='page':
  # An obsolete full page must not issue a second pagination request.
  a.pace_held396.fulfill(json=a.old)
  if BASE:wait(p,lambda:len(a.pace_reads396)>len(expected))
 elif case=='error':a.pace_held396.fulfill(status=503,json={})
 else:a.pace_held396.fulfill(json=a.old)
 p.wait_for_timeout(500)
 if BASE:
  if case=='page':assert a.pace_reads396==expected+[200],a.pace_reads396
  else:expect(new).to_have_count(0)
  if case=='error':expect(panel.get_by_text('保存済みの設定を取得できませんでした。',exact=True)).to_be_visible()
 else:
  expect(new).to_be_visible();assert a.pace_reads396==expected,a.pace_reads396
  expect(panel.get_by_text('保存済みの設定を取得できませんでした。',exact=True)).to_have_count(0)
  new.click();expect(f.locator('[name=seconds]')).to_have_value('270.000')
  expect(panel.get_by_role('button',name='保存済み',exact=True)).to_be_disabled()
 assert a.pace_writes==[dict(name='架空新規1500m',distance=1500,seconds=270,segment=400)] and not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(panel).to_have_count(0);p.close()
 print('BASE' if BASE else 'NEW',role,w,z,case,'reads',a.pace_reads396,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,z in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):
     for case in ('old','error','page'):run(b,role,w,z,case)
