"""Measure only calendar cell replacements, preserving menus and scoped attendance."""
import os,sys,re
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
 section.locator(':scope>summary').click()
 menu=section.locator('.family-menu-v1');cards=menu.locator('details');expect(cards).to_have_count(201)
 grid=section.locator('.family-calendar-grid-v1');buttons=grid.locator('button[data-family-day]');expect(buttons).to_have_count(31)
 day=lambda d:grid.locator(f'[data-family-day="{d}"]')
 target=day('2026-12-11');other=day('2026-12-12')
 expect(target).to_have_attribute('aria-label',re.compile(r'^2026年12月11日 金曜日、出欠対象2件、練習メニュー9件 ／ 予定：'))
 identity=target.element_handle();label=target.get_attribute('aria-label')
 grid.evaluate("""g=>{window.ux366={added:0,removed:0};new MutationObserver(ms=>{for(const x of ms){
 window.ux366.added += [...x.addedNodes].filter(n=>n.nodeName==='BUTTON').length;
 window.ux366.removed += [...x.removedNodes].filter(n=>n.nodeName==='BUTTON').length;
 }}).observe(g,{childList:true});}""")
 before=len(a.menu_reads)
 form=section.locator('form[data-attendance-event199=e1]')
 form.get_by_label('出欠',exact=True).select_option('absent')
 form.get_by_label('欠席理由',exact=True).select_option('学校行事')
 form.get_by_label('欠席理由の補足').fill('未送信の架空理由')
 section.get_by_role('button',name='欠席 0件',exact=True).click();expect(form).to_be_hidden()
 section.get_by_role('button',name='すべて 2件',exact=True).click();expect(form).to_be_visible()
 target.click();expect(target).to_have_attribute('aria-pressed','true');expect(cards).to_have_count(9)
 other.click();expect(other).to_have_attribute('aria-pressed','true');expect(target).to_have_attribute('aria-pressed','false')
 other.click();expect(other).to_have_attribute('aria-pressed','false');expect(cards).to_have_count(201)
 expect(target).to_have_attribute('aria-label',label)
 expect(form.get_by_label('欠席理由の補足')).to_have_value('未送信の架空理由')
 counts=p.evaluate('window.ux366');connected=identity.evaluate('e=>e.isConnected')
 print('BASE' if OLD else 'NEW',role,w,s,'5 local operations',counts,'same node',connected,'menu reads',len(a.menu_reads)-before,flush=True)
 assert counts==({'added':155,'removed':155} if OLD else {'added':0,'removed':0}),counts
 assert connected is not OLD and len(a.menu_reads)==before and not a.writes
 if OLD:p.close();return
 scope=section.get_by_label('出欠の拠点',exact=True)
 scope.select_option('世田谷')
 expect(target).to_have_attribute('aria-label',re.compile(r'^2026年12月11日 金曜日、出欠対象0件、練習メニュー9件'))
 expect(form).to_be_hidden()
 scope.select_option('unassigned');expect(target).to_have_attribute('aria-label',label);expect(form).to_be_visible()
 # Scope and date navigation genuinely rebuild, while selected state remains correct.
 assert not identity.evaluate('e=>e.isConnected')
 scope.select_option('');expect(target).to_have_attribute('aria-label',label)
 section.get_by_role('button',name='週間一覧',exact=True).click();expect(buttons).to_have_count(7)
 section.get_by_role('button',name='今後',exact=True).click();expect(grid).to_be_hidden()
 section.get_by_role('button',name='月間一覧',exact=True).click();expect(buttons).to_have_count(31);expect(cards).to_have_count(201)
 expect(target).to_have_attribute('aria-label',label)
 section.get_by_role('button',name='次の月').click();expect(cards).to_have_count(1)
 expect(day('2027-01-05')).to_have_attribute('aria-label',re.compile(r'練習メニュー1件'))
 expect(day('2027-01-01')).to_contain_text('元日')
 a.case='503';section.get_by_role('button',name='前の月').click()
 retry=menu.get_by_role('button',name='練習メニューを再取得');expect(retry).to_be_visible()
 expect(cards).to_have_count(0);assert '練習メニュー' not in target.get_attribute('aria-label')
 a.case='normal';retry.click();expect(cards).to_have_count(201);expect(target).to_have_attribute('aria-label',label)
 target.click();expect(cards).to_have_count(9)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(menu).to_have_count(0);section.locator(':scope>summary').click();expect(cards).to_have_count(1)
  expect(cards.first).to_contain_text('兄弟だけの練習')
  expect(target).to_have_attribute('aria-label',re.compile(r'練習メニュー1件'))
 assert not a.writes
 p.locator('#logout20').click();expect(section).to_have_count(0);p.close()
 print('PASS actual month, holiday, site, scoped data reload, 503/retry, sibling, no write/logout',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('athlete','parent','coach'):run(b,role,w,s)
