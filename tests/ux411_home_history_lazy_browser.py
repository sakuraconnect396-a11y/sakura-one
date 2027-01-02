"""Synthetic home current-month history: defer hidden rows without new reads."""
import os,sys,re
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from playwright.sync_api import sync_playwright,expect
from beta276_home_current_month_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();OLD='--baseline' in sys.argv

class API(Base):
 def __init__(self,role):
  super().__init__(role);self.menu_reads=[];self.writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/training_menus' and sel=='training_date,detail,notes,team_id':
   assert r.request.method=='GET'
   month=q['training_date'][0][4:11];self.menu_reads.append(month)
   return r.fulfill(json=[dict(training_date=f'{month}-{d:02d}',detail=f'架空練習{d:02d}-{part}\n詳細{d}-{part}',notes=f'備考{d}-{part}',team_id='fixture-team') for d in range(1,11) for part in (1,2,3)]+
       [dict(training_date=f'{month}-{d:02d}',detail=('架空今日' if d==11 else '架空今後'),notes='当日備考',team_id='fixture-team') for d in (11,20)])
  if r.request.method in ('PATCH','PUT','DELETE') or (r.request.method=='POST' and '/rest/v1/' in u.path and '/rpc/' not in u.path):
   self.writes.append(u.path)
  return super().respond(r)

def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 home=p.locator('#homeMenus45')
 if role=='parent':
  expect(home.get_by_text('架空年末休み',exact=False)).to_be_visible();expect(home.locator('.homeMonth52')).to_have_count(0);expect(home.locator('[data-home-past276]')).to_have_count(0)
  assert not a.menu_reads and not a.fee_reads;p.close();print('PASS parent unchanged',w,s,flush=True);return
 root=home.locator('.homeMonth52').locator('..')
 history=root.locator('[data-home-past276]');expect(history).to_be_visible()
 expect(root.get_by_text('架空今日',exact=True)).to_be_visible();expect(root.get_by_text('架空今後',exact=True)).to_be_visible()
 expect(history).not_to_have_attribute('open','')
 count=int(re.search(r'（(\d+)件）',history.locator(':scope>summary').inner_text())[1])
 assert count>=30,count
 rows=history.locator('.homeDay52');metrics=history.evaluate("e=>({nodes:e.querySelectorAll('*').length,rows:e.querySelectorAll('.homeDay52').length,h:e.getBoundingClientRect().height})")
 print('BASE' if OLD else 'NEW','closed history',role,w,s,'count',count,metrics,flush=True)
 if OLD:assert metrics['rows']==count and metrics['nodes']>=count*5
 else:assert metrics['rows']==0 and metrics['nodes']==2,metrics
 reads=(list(a.menu_reads),list(a.reads))
 history.locator(':scope>summary').click();expect(rows).to_have_count(count)
 first=rows.filter(has_text='架空練習01-1');expect(first).to_have_count(1);expect(first).to_be_visible()
 first.locator('summary').click();expect(first.get_by_text('詳細1-1',exact=False)).to_be_visible();expect(first.get_by_text('備考1-1',exact=False)).to_be_visible()
 history.locator(':scope>summary').click();expect(first).to_be_hidden()
 history.locator(':scope>summary').click();expect(first).to_be_visible();expect(first.get_by_text('詳細1-1',exact=False)).to_be_visible()
 expect(rows).to_have_count(count);assert reads==(a.menu_reads,a.reads), (reads,a.menu_reads,a.reads)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 root.get_by_role('button',name='前月',exact=True).click();expect(root.locator('.homeMonth52')).to_contain_text('2026年11月')
 expect(history).to_have_count(0);expect(root.get_by_text('架空練習01-1',exact=True)).to_be_visible()
 root.get_by_role('button',name='翌月',exact=True).click();expect(history).to_be_visible();expect(history).not_to_have_attribute('open','')
 expect(rows).to_have_count(count if OLD else 0)
 before=(list(a.menu_reads),list(a.reads));history.locator(':scope>summary').click();expect(rows).to_have_count(count);assert before==(a.menu_reads,a.reads)
 # Logout invalidates old detached disclosure, not just visible cards.
 p.locator('#logout20').click();expect(home).to_be_empty();assert not a.writes and not a.fee_reads
 p.close();print('PASS one render, all rows, no extra read/write, month and logout',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ['SAKURA_TEST_ENGINE']=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
