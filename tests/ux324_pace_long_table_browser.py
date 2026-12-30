"""Long pace calculation display and full export on intercepted synthetic roles."""
import os,sys,math
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta295_pace_result_scope_browser import API as Base,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.pace_reads=0
  self.paces.append(dict(id='p2',name='架空最大区間',distance=1000,seconds=2000,segment=1))
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/saved_paces' and r.request.method=='GET':self.pace_reads+=1
  return super().respond(r)

def fmt(n):
 ms=math.floor(n*1000+.5);minutes=ms//60000;hours=minutes//60
 fraction=str(ms%1000).zfill(3).rstrip('0').ljust(2,'0')
 sec=str(ms//1000%60)+'.'+fraction;padded=sec.zfill(len(fraction)+3)
 return f'{hours}:{minutes%60:02}:{padded}' if hours else f'{minutes}:{padded}' if minutes else sec+'秒'
def expected(distance,seconds,segment):
 rows=[];prev=0
 for i in range(1,math.ceil(distance/segment)+1):
  end=min(distance,i*segment);elapsed=end*seconds/distance
  rows.append([f'{end:,}m',fmt(elapsed-prev),fmt(elapsed)]);prev=elapsed
 return rows
def values(rows):
 return rows.evaluate_all("es=>es.map(e=>Array.from(e.cells).map(c=>c.textContent))")
def run(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 p.add_init_script("""Object.defineProperty(navigator,'share',{value:undefined});Object.defineProperty(navigator,'clipboard',{value:{writeText:()=>Promise.reject(new Error('fixture clipboard unavailable'))}});""")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click();dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click();panel=dev.locator('[data-pace-tool267]');panel.locator(':scope>summary').click();f=panel.locator('form')
 def calc(name,d,t,s):
  for key,v in [('name',name),('distance',d),('seconds',t),('segment',s)]:f.locator('[name='+key+']').fill(str(v))
  f.get_by_role('button',name='計算',exact=True).click()
 calc('架空マラソン',42195,'3:00:00',400)
 table=panel.locator('table');rows=table.locator('tbody tr');toggle=panel.locator('[data-pace-table-toggle-ux324]')
 complete=expected(42195,10800,400)
 expect(rows).to_have_count(106 if BASE else 12)
 print('BASE' if BASE else 'CANDIDATE',role,w,scale,'rows',rows.count(),'table_height',round(table.evaluate('el=>el.getBoundingClientRect().height')),flush=True)
 share=panel.get_by_role('button',name='共有・コピー',exact=True)
 def copy_exact(name,d,all_rows):
  share.click();box=panel.get_by_label('共有用の通過タイム')
  expect(box).to_have_value(name+' ／ '+str(d)+'m\n'+'\n'.join(' ／ '.join(row) for row in all_rows))
 if BASE:
  assert values(rows)==complete
  copy_exact('架空マラソン',42195,complete)
  p.close();return
 expect(toggle).to_have_attribute('aria-expanded','false')
 assert values(rows)==complete[:10]+[['途中 95区間を省略']]+complete[-1:]
 expect(panel.get_by_text('先頭10区間と最終区間（全106区間）',exact=True)).to_be_visible()
 count=a.pace_reads;copy_exact('架空マラソン',42195,complete)
 assert a.pace_reads==count and not a.pace_writes
 toggle.click();expect(rows).to_have_count(106);assert values(rows)==complete
 expect(toggle).to_have_attribute('aria-expanded','true')
 toggle.click();expect(rows).to_have_count(12);assert a.pace_reads==count
 # Exact saved setting remains the full result, not the shortened table.
 panel.get_by_role('button',name='通過タイムを保存',exact=True).click()
 expect(panel.get_by_role('button',name='保存済み',exact=True)).to_be_disabled()
 assert a.pace_writes==[dict(name='架空マラソン',distance=42195,seconds=10800,segment=400)]
 # Reopen the saved long setting and a 1,000-row boundary, no duplicate save.
 panel.get_by_role('button',name='架空最大区間',exact=True).click()
 expect(rows).to_have_count(12);expect(rows.last).to_contain_text('1,000m')
 max_rows=expected(1000,2000,1);assert values(rows)==max_rows[:10]+[['途中 989区間を省略']]+max_rows[-1:]
 copy_exact('架空最大区間',1000,max_rows);toggle.click();expect(rows).to_have_count(1000);assert values(rows)==max_rows
 toggle.click();expect(rows).to_have_count(12);expect(panel.get_by_role('button',name='保存済み',exact=True)).to_be_disabled()
 old=toggle.element_handle();f.locator('[name=seconds]').fill('5:00')
 expect(table).to_have_count(0);expect(toggle).to_have_count(0);old.evaluate('b=>b.click()');expect(table).to_have_count(0)
 # Short table and invalid result still match existing behavior.
 calc('架空1500m',1500,'4:30',400);expect(rows).to_have_count(4);assert values(rows)==expected(1500,270,400)
 expect(toggle).to_have_count(0)
 calc('架空上限超過',1001,'30:00',1);expect(table).to_have_count(0)
 expect(f.get_by_text('距離・時間を確認してください。区間は1,000件までです。',exact=True)).to_be_visible()
 assert len(a.pace_writes)==1 and not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 panel.get_by_role('button',name='架空最大区間',exact=True).click();expect(rows).to_have_count(12);old=toggle.element_handle()
 p.locator('#logout20').click();expect(panel).to_have_count(0);old.evaluate('b=>b.click()');expect(table).to_have_count(0)
 p.close();print('PASS all splits/copy, short/1000/limit, exact save, stale invalidation, no extra reads, logout',role,w,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('parent','athlete','coach'):run(b,role,w,s)
