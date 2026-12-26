"""Verify the actual login tabs/group with fictional records and intercepted REST."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve()
html=(root/'index.html').read_text();candidate='id="rankingShareCoachV1"' in html;closed_initial='id="recordsChatFix162"' in html
for role in ['coach','athlete','parent']:
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
   p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
   p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
   a=DiaryCalendarAPI(role);fixture(p,a,root,True);p.locator('#recordsTab49').click()
   group=p.locator('#rankingMenuV1')
   if role!='coach':
    expect(group).to_be_hidden()
   else:
    expect(group).to_be_visible();expect(group.locator(':scope > summary')).to_have_text('チームランキング')
    if closed_initial:
     expect(group).not_to_have_attribute('open','');expect(group.locator('#teamRanking68')).to_be_hidden();group.locator(':scope > summary').click()
    for k in ('teamRanking68','ranking41','historicalRanking68'):
     expect(group.locator('#'+k)).to_be_visible();expect(p.locator('#'+k)).to_have_count(1)
    expect(p.locator('#competition56')).to_be_visible();expect(p.locator('#diary39')).to_be_visible()
    if not candidate:expect(group.get_by_text('選手への公開設定：接続準備中。',exact=False)).to_be_visible()
    else:expect(group.locator('#rankingShareCoachV1')).to_be_visible()
    group.locator('#historicalRanking68 > summary').click()
    if closed_initial: expect(group.locator('#historicalRanking68')).to_have_attribute('open','')
    else:expect(group.locator('#historicalRanking68 p')).to_be_visible()
    group.locator(':scope > summary').click()
    if not closed_initial:expect(group.locator('#historicalRanking68 p')).to_be_hidden()
    expect(group.locator('#historicalRanking68')).not_to_have_attribute('open','')
    p.locator('#scheduleTab49').click();expect(group).to_be_hidden()
    p.locator('#recordsTab49').click()
    if closed_initial:
     expect(group).not_to_have_attribute('open','');expect(group.locator('#teamRanking68')).to_be_hidden();group.locator(':scope > summary').click()
    expect(group.locator('#teamRanking68')).to_be_visible()
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   p.locator('#logout20').click();expect(group).to_be_hidden()
   p.close()
   print('PASS grouped menu',role,flush=True)
