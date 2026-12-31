"""Count menu-card DOM replacement on local attendance filters with 201 fictional menus."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from ux334_family_menu_identity_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
OLD='--baseline' in sys.argv
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);a.case='normal';fixture(p,a,ROOT,True)
 section=p.locator('#member22 details.family-attendance-v1').first
 if role=='coach':
  expect(section).to_have_count(0);assert not a.menu_reads;p.close();return
 section.locator(':scope>summary').click();menu=section.locator('.family-menu-v1');cards=menu.locator('details');expect(cards).to_have_count(201)
 target=cards.filter(has_text='架空メニュー005');expect(target).to_have_count(1);target.locator('summary').click();expect(target).to_have_attribute('open','')
 expect(target).to_contain_text('架空備考5')
 handle=target.element_handle()
 # Count only top-level menu cards, not unrelated attendance updates.
 menu.evaluate("""m=>{let body=m.lastElementChild;window.ux338={added:0,removed:0};
 new MutationObserver(ms=>{for(const x of ms){
 window.ux338.added += [...x.addedNodes].filter(n=>n.nodeName==='DETAILS').length;
 window.ux338.removed += [...x.removedNodes].filter(n=>n.nodeName==='DETAILS').length;
 }}).observe(body,{childList:true});}""")
 reads=len(a.menu_reads)
 form=section.locator('form[data-attendance-event199=e1]')
 form.get_by_label('出欠',exact=True).select_option('absent')
 form.get_by_label('欠席理由',exact=True).select_option('学校行事')
 form.get_by_label('欠席理由の補足').fill('保存前の架空理由')
 section.get_by_role('button',name='欠席 0件',exact=True).click();expect(form).to_be_hidden()
 section.get_by_role('button',name='すべて 2件',exact=True).click();expect(form).to_be_visible()
 scope=section.get_by_label('出欠の拠点',exact=True)
 scope.select_option('unassigned');scope.select_option('')
 expect(form.get_by_label('欠席理由の補足')).to_have_value('保存前の架空理由')
 expect(target).to_have_attribute('open','');expect(cards).to_have_count(201)
 data=p.evaluate('window.ux338');connected=handle.evaluate('e=>e.isConnected')
 print('BASE' if OLD else 'NEW',role,w,s,'four filters; top-level cards',data,'same node',connected,'additional menu reads',len(a.menu_reads)-reads,flush=True)
 assert data==({'added':804,'removed':804} if OLD else {'added':0,'removed':0}),data
 assert connected is not OLD and len(a.menu_reads)==reads and not a.writes
 # Actual date selection changes the content; retry/error and prior scope still update.
 section.locator('[data-family-day="2026-12-11"]').click();expect(cards).to_have_count(9)
 expect(cards.filter(has_text='架空メニュー199')).to_be_visible()
 if role=='athlete':
  cards.filter(has_text='架空メニュー199').get_by_role('button',name='このメニューで日誌を書く').click()
  expect(p.locator('.family-diary-v1').get_by_label('練習日',exact=True)).to_have_value('2026-12-11')
  expect(p.locator('.family-diary-v1').get_by_label('練習内容')).to_have_value('架空メニュー199\n架空の詳細199')
  # Return via the schedule tab; fixture's separate diary section remains read-only here.
  p.locator('#scheduleTab49').click()
  if not section.evaluate('e=>e.open'):section.locator(':scope>summary').click()
 else:expect(menu.get_by_role('button',name='このメニューで日誌を書く')).to_have_count(0)
 section.get_by_role('button',name='次の月').click();expect(cards).to_have_count(1);expect(cards.first).to_contain_text('翌月だけの練習')
 a.case='503';section.get_by_role('button',name='前の月').click()
 retry=menu.get_by_role('button',name='練習メニューを再取得')
 expect(retry).to_be_visible();expect(cards).to_have_count(0)
 a.case='normal';retry.click();expect(cards).to_have_count(201)
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(menu).to_have_count(0);section.locator(':scope>summary').click();expect(cards).to_have_count(1);expect(cards.first).to_contain_text('兄弟だけの練習')
 assert not a.writes
 p.locator('#logout20').click();expect(section).to_have_count(0);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('athlete','parent','coach'):run(b,role,w,s)
