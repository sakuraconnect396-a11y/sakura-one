"""Synthetic pace calculator: no stale results or duplicate saved-setting writes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.paces=[dict(id='p1',name='架空5000m',distance=5000,seconds=1000,segment=1000)];self.pace_writes=[]
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/saved_paces':
   if r.request.method=='GET':return r.fulfill(json=self.paces)
   assert r.request.method=='POST';d=r.request.post_data_json;self.pace_writes.append(d);self.paces.append(dict(id='new',**d));return r.fulfill(json=[])
  return super().respond(r)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click();dev=p.locator('#development038');dev.locator(':scope>summary').click();dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 panel=dev.locator('[data-pace-tool267]');panel.locator(':scope>summary').click();f=panel.locator('form')
 f.locator('[name=name]').fill('架空1500m');f.locator('[name=distance]').fill('1500');f.locator('[name=seconds]').fill('4:30');f.get_by_role('button',name='計算').click()
 expect(panel.locator('table tbody tr')).to_have_count(4);save=panel.get_by_role('button',name='通過タイムを保存',exact=True);expect(save).to_be_enabled()
 handle=save.element_handle();f.locator('[name=seconds]').fill('5:00')
 if BASE:
  expect(panel.locator('table tbody tr')).to_have_count(4);expect(save).to_be_enabled()
  panel.get_by_role('button',name='架空5000m',exact=True).click();expect(panel.locator('table tbody tr')).to_have_count(5);expect(f.locator('[name=distance]')).to_have_value('1500');expect(f.locator('[name=seconds]')).to_have_value('5:00')
  print('BASELINE stale result after input, saved form mismatch',role,flush=True);p.close();return
 expect(panel.locator('table')).to_have_count(0);expect(save).to_have_count(0);expect(panel.get_by_text('入力を変更しました。もう一度計算してください。',exact=True)).to_be_visible()
 handle.evaluate('b=>b.click()');assert not a.pace_writes
 f.get_by_role('button',name='計算').click();expect(panel.get_by_text('架空1500m ／ 1,500m ／ 5:00.00 ／ 区間400m',exact=True)).to_be_visible();expect(panel.locator('table tbody tr').last).to_contain_text('5:00.00')
 f.locator('[name=seconds]').fill('4:99');f.get_by_role('button',name='計算').click();expect(f.get_by_text('目標タイムの形式を確認してください。',exact=True)).to_be_visible();expect(panel.locator('table')).to_have_count(0)
 panel.get_by_role('button',name='架空5000m',exact=True).click()
 expect(f.locator('[name=name]')).to_have_value('架空5000m');expect(f.locator('[name=distance]')).to_have_value('5000');expect(f.locator('[name=seconds]')).to_have_value('1000.000');expect(f.locator('[name=segment]')).to_have_value('1000')
 expect(panel.locator('table tbody tr')).to_have_count(5);expect(panel.get_by_text('架空5000m ／ 5,000m ／ 16:40.00 ／ 区間1,000m',exact=True)).to_be_visible()
 expect(panel.get_by_role('button',name='保存済み',exact=True)).to_be_disabled();assert not a.pace_writes
 f.locator('[name=name]').fill('架空5000m新');f.locator('[name=seconds]').fill('16:00')
 expect(panel.locator('table')).to_have_count(0);f.get_by_role('button',name='計算').click();save.click();expect(panel.get_by_role('button',name='架空5000m新',exact=True)).to_be_visible()
 expect(panel.get_by_role('button',name='保存済み',exact=True)).to_be_disabled();assert a.pace_writes==[dict(name='架空5000m新',distance=5000,seconds=960,segment=1000)]
 panel.locator(':scope>summary').click();panel.locator(':scope>summary').click();expect(panel.locator('table tbody tr')).to_have_count(5)
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(panel).to_have_count(0);print('PASS fresh calculation, saved fields, stale action blocked, exact synthetic save, logout',role,390 if large else 320,flush=True);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for large in ((False,) if BASE else (False,True)):run(b,role,large)
