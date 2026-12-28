"""Fictional planner only: source scope, no-match, stale preview, exact draft payload."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta151_planner_filters_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);cal=fixture(p,a,ROOT,True);button=cal.get_by_role('button',name='予定をコピー',exact=True)
 if role!='coach':expect(button).to_have_count(0);assert not a.planner_writes;p.close();return
 button.click();panel=cal.locator('.panel120');run=panel.get_by_role('button',name='⑥ コピー内容をプレビュー');save=panel.get_by_role('button',name='⑦ 下書きとして保存')
 source=panel.get_by_label('コピー元の拠点');state=panel.get_by_label('コピー元の公開状態')
 source.select_option('世田谷');state.select_option('draft');panel.get_by_label('コピーの基準').select_option('date');run.click()
 expect(panel.get_by_text('1件を登録 ／ 0件を除外')).to_be_visible();expect(panel.locator('.pick120')).to_have_count(1);expect(panel.locator('.pick120')).to_contain_text('架空練習A');expect(panel.locator('.pick120')).to_contain_text('未公開');assert not a.planner_writes
 # Input changes must invalidate old preview and prevent stale saving.
 source.select_option('横浜');expect(save).to_have_count(0);state.select_option('published');run.click();expect(panel.get_by_text('条件に合うコピー元の予定がありません。',exact=False)).to_be_visible();expect(save).to_have_count(0)
 source.select_option('');panel.get_by_label('大会',exact=True).check();run.click();expect(panel.locator('.pick120')).to_have_count(1);expect(panel.locator('.pick120')).to_contain_text('架空大会C')
 source.select_option('世田谷');state.select_option('draft');panel.get_by_label('対象拠点').select_option('横浜');run.click();expect(panel.locator('.pick120')).to_have_count(1);expect(save).to_be_enabled();assert not a.planner_writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 save.click();expect(cal.get_by_text('1件を保存しました。',exact=True)).to_be_visible()
 assert len(a.planner_writes)==1
 changes=a.planner_writes[0]['changes'];assert len(changes)==1 and changes[0]['op']=='draft'
 q=changes[0]['payload'];assert q['title']=='架空練習A' and q['event_date']=='2027-01-12' and q['calendar_location_id']=='横浜'
 assert set(changes[0])=={'op','payload'} and not {'participants','attendance','athlete_id','training_logs'}&set(q)
 button.click();panel=cal.locator('.panel120');panel.get_by_label('① コピー単位').select_option('day');panel.get_by_label('② コピー元').fill('2026-12-15');panel.get_by_label('③ コピー先').fill('2026-12-23');panel.get_by_label('コピー元の公開状態').select_option('published');panel.get_by_role('button',name='⑥ コピー内容をプレビュー').click();expect(panel.locator('.pick120')).to_contain_text('架空練習D');expect(panel.locator('.pick120')).to_contain_text('2026-12-23');assert len(a.planner_writes)==1
 panel.get_by_label('③ コピー先').fill('2026-12-15');run.click();expect(panel.get_by_text('同じ予定あり',exact=False)).to_be_visible();expect(save).to_be_disabled()
 panel.get_by_label('① コピー単位').select_option('week');panel.get_by_label('② コピー元').fill('2026-12-12');panel.get_by_label('③ コピー先').fill('2026-12-19');run.click();expect(panel.locator('.pick120')).to_have_count(1);expect(panel.locator('.pick120')).to_contain_text('2026-12-22')
 panel.get_by_label('① コピー単位').select_option('month');panel.get_by_label('② コピー元').fill('2026-12');panel.get_by_label('③ コピー先').fill('2027-01');panel.get_by_label('コピーの基準').select_option('weekday');run.click();expect(panel.locator('.pick120')).to_have_count(1);expect(panel.locator('.pick120')).to_contain_text('2027-01-19');assert len(a.planner_writes)==1
 p.locator('#logout20').click();expect(panel).to_have_count(0);p.close();print('PASS coach source filters, no match, stale preview, exact synthetic draft, day, logout')
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role)
