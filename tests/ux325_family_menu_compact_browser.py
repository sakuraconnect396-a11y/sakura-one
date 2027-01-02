"""Synthetic long family menu month: brief default, full exact menu on tap."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.menu_reads=[];self.fail_menu=0;self.hold_menu=False;self.held_menu=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_targets' and 'training_menus.and' in q:
   assert self.role in ('parent','athlete') and r.request.method=='GET' and q['team_id']==['eq.fixture-team'] and q['training_menus.draft']==['eq.false']
   child=q['athlete_id'][0][3:];assert child in ('a','sibling')
   lo,hi=[part.split('.')[-1] for part in q['training_menus.and'][0].strip('()').split(',')]
   self.menu_reads.append((child,lo,hi))
   if self.fail_menu:return r.fulfill(status=self.fail_menu,json={'code':'42501' if self.fail_menu==403 else '503'})
   def row(i,day,*,title=None,athlete=child,team='fixture-team',draft=False):
    title=title or f'架空メニュー{i:02}'
    return dict(team_id='fixture-team',athlete_id=athlete,training_menus=dict(id=f'm{i}',team_id=team,training_date=day,detail=title+'\n'+'練習詳細架空'+str(i)+'。'*18+'\n'+'補足説明。'*12,notes='架空備考'+str(i),draft=draft))
   rows=[row(i,f'2026-12-{i:02}') for i in range(1,17)] if child=='a' else [row(80,'2026-12-12',title='きょうだい専用')]
   if child=='a':
    rows += [row(17,'2026-12-11'),row(90,'2027-01-05',title='翌月短いメニュー'),row(91,'2026-11-25',title='先月短いメニュー')]
    rows += [row(92,'2026-12-12',title='非表示下書き',draft=True),row(93,'2026-12-12',title='非表示別選手',athlete='wrong'),row(94,'2026-12-12',title='非表示別チーム',team='other')]
   rows=[v for v in rows if lo<=v['training_menus']['training_date']<hi]
   if self.hold_menu and child=='a' and lo=='2026-12-01':self.hold_menu=False;self.held_menu=(r,rows);return
   return r.fulfill(json=rows)
  return super().respond(r)

def run(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);fixture(p,a,ROOT,True);section=p.locator('#member22 details.family-attendance-v1').first
 if role=='coach':
  expect(section).to_have_count(0)
  assert not a.menu_reads
  p.close();print('PASS coach no family-only menu panel',w,scale,flush=True);return
 section.locator(':scope>summary').click();menu=section.locator('.family-menu-v1')
 cards=menu.locator('details');opened=menu.locator('details[open]');expect(cards).to_have_count(17)
 expect(opened).to_have_count(17 if BASE else 2)
 print('BASE' if BASE else 'CANDIDATE',role,w,scale,'menu panel height',round(menu.evaluate('e=>e.getBoundingClientRect().height')),'open',opened.count(),flush=True)
 if BASE:p.close();return
 expect(opened.locator('summary')).to_have_text(['2026年12月11日 ／ 架空メニュー11','2026年12月11日 ／ 架空メニュー17'])
 expect(menu.get_by_text('非表示下書き',exact=False)).to_have_count(0);expect(menu.get_by_text('非表示別選手',exact=False)).to_have_count(0);expect(menu.get_by_text('非表示別チーム',exact=False)).to_have_count(0)
 target=cards.filter(has_text='2026年12月5日 ／ 架空メニュー05')
 expect(target).not_to_have_attribute('open','')
 count=len(a.menu_reads);target.locator('summary').click();expect(target).to_have_attribute('open','')
 expect(target.locator('p')).to_contain_text('架空備考5');expect(target.locator('p')).to_contain_text('練習詳細架空5')
 if role=='athlete':expect(target.get_by_role('button',name='このメニューで日誌を書く')).to_be_visible()
 else:expect(target.get_by_role('button',name='このメニューで日誌を書く')).to_have_count(0)
 # Filtering attendance locally keeps the same menu's manual disclosure and does not re-fetch menus.
 section.get_by_role('button',name='欠席 0件',exact=True).click();expect(target).to_have_attribute('open','')
 section.get_by_role('button',name='すべて 2件',exact=True).click();expect(target).to_have_attribute('open','')
 assert len(a.menu_reads)==count
 # Explicit day opens full menu, even for an older date.
 section.locator('[data-family-day="2026-12-05"]').click();expect(cards).to_have_count(1);expect(target).to_have_attribute('open','')
 section.get_by_role('button',name='期間内をすべて表示').click();expect(cards).to_have_count(17);expect(opened).to_have_count(2)
 # Switching to next month retains original full display for short lists.
 section.get_by_role('button',name='次の月').click();expect(cards).to_have_count(1);expect(opened).to_have_count(1);expect(cards.first.locator('summary')).to_contain_text('翌月短いメニュー')
 a.fail_menu=503;section.get_by_role('button',name='前の月').click();expect(menu.get_by_role('button',name='練習メニューを再取得')).to_be_visible();expect(cards).to_have_count(0)
 # Failed menu request never destroys attendance controls.
 expect(section.locator('form[data-attendance-event199=e1]')).to_be_visible()
 a.fail_menu=403;menu.get_by_role('button',name='練習メニューを再取得').click();expect(menu.get_by_role('button',name='練習メニューを再取得')).to_be_visible();expect(cards).to_have_count(0)
 a.fail_menu=0;menu.get_by_role('button',name='練習メニューを再取得').click();expect(cards).to_have_count(17);expect(opened).to_have_count(2)
 # Old month response discarded when switching child or closing.
 section.get_by_role('button',name='次の月').click();expect(cards).to_have_count(1)
 a.hold_menu=True;section.get_by_role('button',name='前の月').click()
 for _ in range(100):
  if a.held_menu:break
  p.wait_for_timeout(25)
 assert a.held_menu
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(menu).to_have_count(0);section.locator(':scope>summary').click();expect(cards).to_have_count(1);expect(opened).to_have_count(1)
  expect(cards.first.locator('summary')).to_contain_text('きょうだい専用')
 else:section.locator(':scope>summary').click();expect(menu).to_have_count(0)
 old,rows=a.held_menu;old.fulfill(json=rows);p.wait_for_timeout(100)
 if role=='parent':expect(cards).to_have_count(1);expect(cards.first.locator('summary')).to_contain_text('きょうだい専用')
 else:
  expect(menu).to_have_count(0)
  section.locator(':scope>summary').click();expect(cards).to_have_count(17)
  target.locator('summary').click();target.get_by_role('button',name='このメニューで日誌を書く').click()
  diary=p.locator('.family-diary-v1')
  expect(diary.get_by_label('練習日',exact=True)).to_have_value('2026-12-05')
  expect(diary.get_by_label('練習内容')).to_have_value('架空メニュー05\n'+'練習詳細架空5'+'。'*18+'\n'+'補足説明。'*12)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1') and not a.writes
 p.locator('#logout20').click();expect(section).to_have_count(0);p.close()
 print('PASS nearest full menu, detail notes/diary access, same-scope filter, date/month, 503/403, sibling/close/logout',role,w,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in (('parent','athlete') if BASE else ('parent','athlete','coach')):run(b,role,w,s)
