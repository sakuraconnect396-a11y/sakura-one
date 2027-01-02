"""Actual family menu/attendance entry; synthetic offset overlap only."""
import os,sys,re
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.case='overlap';self.menu_reads=[];self.held_menu=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_targets' and 'training_menus.and' in q:
   assert self.role in ('athlete','parent') and r.request.method=='GET' and q['team_id']==['eq.fixture-team'] and q['training_menus.draft']==['eq.false']
   child=q['athlete_id'][0][3:];lo,hi=[part.split('.')[-1] for part in q['training_menus.and'][0].strip('()').split(',')]
   off=int(q['offset'][0]);assert q['limit']==['200'] and q['order']==['menu_id'];self.menu_reads.append((child,lo,off))
   def row(i,day,title=None,**scope):
    return dict(team_id=scope.get('outer_team','fixture-team'),athlete_id=scope.get('child',child),training_menus=dict(id=f'm{i:03}',team_id=scope.get('team','fixture-team'),training_date=day,detail=(title or f'架空メニュー{i:03}')+'\n架空の詳細'+str(i),notes='架空備考'+str(i),draft=scope.get('draft',False)))
   if child=='sibling':return r.fulfill(json=[row(700,'2026-12-11','兄弟だけの練習')] if lo<='2026-12-11'<hi else [])
   if lo<='2027-01-05'<hi:return r.fulfill(json=[row(800,'2027-01-05','翌月だけの練習')])
   if not lo<='2026-12-11'<hi:return r.fulfill(json=[])
   if self.case=='403':return r.fulfill(status=403,json={'code':'42501'})
   if self.case=='503' and off==200:return r.fulfill(status=503,json={})
   rows=[row(i,'2026-12-11' if i in (199,200) else f'2026-12-{1+i%31:02}') for i in range(201)]
   rows=[v for v in rows if lo<=v['training_menus']['training_date']<hi]
   if self.case=='overlap' and off==200:rows[200]=row(199,'2026-12-11','誤った改変メニュー')
   if self.case=='identical' and off==200:rows[200]=rows[199]
   if self.case=='first' and off==0:rows[1]=rows[0]
   if self.case=='missing' and off==0:rows[1]['training_menus'].pop('id')
   if self.case=='blank' and off==0:rows[1]['training_menus']['id']=' '
   # Existing audience and unpublished filtering remains intact.
   if self.case=='normal':rows.extend([row(900,'2026-12-11','対象外選手',child='other'),row(901,'2026-12-11','対象外チーム',team='other'),row(902,'2026-12-11','未公開下書き',draft=True)])
   page=rows[off:off+200]
   if self.case=='hold' and off==0:self.held_menu=(r,page);return
   return r.fulfill(json=page)
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);section=p.locator('#member22 details.family-attendance-v1').first
 if role=='coach':
  expect(section).to_have_count(0);assert not a.menu_reads;p.close();return
 section.locator(':scope>summary').click();menu=section.locator('.family-menu-v1');cards=menu.locator('details')
 retry=menu.get_by_role('button',name='練習メニューを再取得');status=menu.get_by_role('status')
 if '--baseline' in sys.argv:
  expect(cards).to_have_count(200);expect(menu).to_contain_text('誤った改変メニュー');expect(menu).not_to_contain_text('架空メニュー200')
  section.locator('[data-family-day="2026-12-11"]').click()
  wrong=cards.filter(has_text='誤った改変メニュー');expect(wrong).to_be_visible()
  if role=='athlete':
   wrong.get_by_role('button',name='このメニューで日誌を書く').click()
   expect(p.locator('.family-diary-v1').get_by_label('練習内容')).to_have_value('誤った改変メニュー\n架空の詳細199')
  print('BASE wrong later revision, 201 response rows -> 200 visible; wrong diary transfer '+str(role=='athlete'),role,w,s,flush=True);p.close();return
 expect(status).to_contain_text('取得中に内容が変わった可能性');expect(cards).to_have_count(0);expect(retry).to_be_visible()
 expect(menu.get_by_role('button',name='このメニューで日誌を書く')).to_have_count(0)
 day=section.locator('[data-family-day="2026-12-11"]')
 expect(day).to_have_attribute('aria-label',re.compile(r'^2026年12月11日 金曜日、出欠対象2件 ／ 予定：'));assert '練習メニュー' not in day.get_attribute('aria-label')
 event=section.locator('form[data-attendance-event199=e1]');expect(event).to_be_visible()
 event.get_by_label('出欠',exact=True).select_option('absent');event.get_by_label('欠席理由',exact=True).select_option('学校行事');event.get_by_label('欠席理由の補足').fill('まだ送信しない架空の入力')
 save=event.get_by_role('button',name='出欠を保存');expect(save).to_be_enabled()
 for case in ('identical','first','missing','blank','403','503'):
  a.case=case;retry.click()
  expect(status).to_contain_text('出欠はそのまま回答できます。')
  if case not in ('403','503'):expect(status).to_contain_text('取得中に内容が変わった可能性')
  else:expect(status).to_contain_text('取得できませんでした')
  expect(cards).to_have_count(0);expect(retry).to_be_visible();expect(event.get_by_label('欠席理由の補足')).to_have_value('まだ送信しない架空の入力');expect(save).to_be_enabled()
 a.case='normal';retry.click();expect(cards).to_have_count(201);expect(retry).to_be_hidden()
 expect(day).to_have_attribute('aria-label',re.compile(r'^2026年12月11日 金曜日、出欠対象2件、練習メニュー9件 ／ 予定：'))
 expect(menu).not_to_contain_text('誤った改変メニュー');expect(menu).not_to_contain_text('対象外選手');expect(menu).not_to_contain_text('対象外チーム');expect(menu).not_to_contain_text('未公開下書き')
 expect(event.get_by_label('欠席理由の補足')).to_have_value('まだ送信しない架空の入力');expect(save).to_be_enabled()
 section.locator('[data-family-day="2026-12-11"]').click()
 row=cards.filter(has_text='架空メニュー199');expect(row).to_be_visible();expect(row).to_contain_text('架空備考199')
 expect(cards.filter(has_text='架空メニュー200')).to_be_visible()
 # Leave and return during a held page; no stale second page.
 section.get_by_role('button',name='次の月').click();expect(cards).to_have_count(1)
 a.case='hold';section.get_by_role('button',name='前の月').click()
 for _ in range(100):
  if a.held_menu:break
  p.wait_for_timeout(25)
 assert a.held_menu;old,rows=a.held_menu;a.case='normal'
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling');expect(menu).to_have_count(0)
  section.locator(':scope>summary').click();expect(cards).to_have_count(1);expect(cards.first).to_contain_text('兄弟だけの練習')
 else:
  section.get_by_role('button',name='次の月').click();expect(cards).to_have_count(1);expect(cards.first).to_contain_text('翌月だけの練習')
 total=len(a.menu_reads);old.fulfill(json=rows);p.wait_for_timeout(150);assert len(a.menu_reads)==total
 if role=='parent':
  expect(cards).to_have_count(1);expect(cards.first).to_contain_text('兄弟だけの練習');expect(menu.get_by_role('button',name='このメニューで日誌を書く')).to_have_count(0)
 else:
  expect(cards).to_have_count(1);expect(cards.first).to_contain_text('翌月だけの練習')
  section.get_by_role('button',name='前の月').click();expect(cards).to_have_count(201)
  section.locator('[data-family-day="2026-12-11"]').click();cards.filter(has_text='架空メニュー199').get_by_role('button',name='このメニューで日誌を書く').click()
  diary=p.locator('.family-diary-v1');expect(diary.get_by_label('練習日',exact=True)).to_have_value('2026-12-11')
  expect(diary.get_by_label('練習内容')).to_have_value('架空メニュー199\n架空の詳細199')
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(section).to_have_count(0)
 p.close();print('PASS overlap/identical/first/missing/blank/403/503/retry, 201 exact, unsent attendance retained, day/child/stale/logout, writes0',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('athlete','parent','coach'):run(b,role,w,s)
