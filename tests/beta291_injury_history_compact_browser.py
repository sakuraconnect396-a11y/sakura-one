"""Synthetic injury history: compact initial list without hiding filtered records."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from datetime import date,timedelta
from playwright.sync_api import sync_playwright,expect
from beta149_injury_cards_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(Base):
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/read_health_040' and r.request.post_data_json['requested']==['injury']:
   d=r.request.post_data_json;assert d['t']=='fixture-team';self.reads.append(d)
   if self.fail:self.fail=False;return r.fulfill(status=503,json={'message':'synthetic outage'})
   entries=[dict(id='i'+str(i),occurred_on=str(date(2026,10,1)+timedelta(days=i)),area=f'架空部位{i:02}',status='rehab' if i%3==0 else 'recovered',kind='athlete',pain=3,progress='架空の経過記録。練習復帰の状況を確認します。',restriction='架空の練習制限') for i in range(45)]
   return r.fulfill(json=[dict(field='injury',day=e['occurred_on'],id=e['id'],entry=e) for e in entries if d['a']=='a' and d['from_date']<=e['occurred_on']<=d['through_date']])
  return super().respond(r)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 a=API(role);fixture(p,a,ROOT,True)
 p.locator('#recordsTab49').click();dev=p.locator('#development038');dev.locator(':scope>summary').click();dev.get_by_role('button',name='怪我・体調',exact=True).click()
 cards=dev.locator('.injury-card149');expect(cards).to_have_count(45 if BASE else 10)
 height=cards.evaluate_all("(items)=>items.at(-1).getBoundingClientRect().bottom-items[0].getBoundingClientRect().top")
 expect(cards.first).to_contain_text('架空部位44')
 print('BASELINE' if BASE else 'COMPACT',role,390 if large else 320,'card stack px',round(height),flush=True)
 if BASE:p.close();return
 expect(dev.get_by_text('10 / 45件を表示',exact=True)).to_be_visible()
 more=dev.get_by_role('button',name='さらに20件を表示',exact=True);more.click();expect(cards).to_have_count(30);more.click();expect(cards).to_have_count(45);expect(cards.last).to_contain_text('架空部位00');expect(more).to_have_count(0)
 count=len(a.reads);status=dev.get_by_label('記録された回復状況');status.select_option('rehab');expect(cards).to_have_count(10);expect(dev.get_by_text('10 / 15件を表示',exact=True)).to_be_visible();more.click();expect(cards).to_have_count(15);expect(cards.last).to_contain_text('架空部位00');assert len(a.reads)==count
 status.select_option('all');expect(cards).to_have_count(10)
 date_input=dev.locator('input[name=injuryThrough]');a.fail=True;date_input.fill('2026-11-06');expect(cards).to_have_count(0);expect(more).to_have_count(0);dev.get_by_role('button',name='怪我の記録を読み直す').click();expect(cards).to_have_count(10);expect(dev.get_by_text('10 / 37件を表示',exact=True)).to_be_visible()
 if role!='athlete':
  picker=dev.get_by_label('育成記録の選手');picker.select_option('sibling' if role=='parent' else 'c');expect(cards).to_have_count(0);expect(more).to_have_count(0);expect(dev.get_by_text('未共有・未入力です。',exact=True)).to_be_visible();picker.select_option('a');expect(cards).to_have_count(10)
 if role=='parent':expect(dev.get_by_role('button',name='経過を記録')).to_have_count(0)
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close();print('PASS filters, additional history, scope, retry, logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for large in (False,True):run(b,role,large)
