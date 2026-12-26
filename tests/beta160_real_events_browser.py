"""Standard event presets with legacy dot cleanup and rare verified options."""
import sys,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta157_athlete_events_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1])
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);a.athletes['fixture-team'][0]['event']='800m.1500.、1500m';a.athletes['fixture-team'][1]['event']='1500.';a.athletes['fixture-team'][2]['event']='4×800mR、20km競歩'
 fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#athleteEventPicker157')).to_be_hidden();expect(p.locator('#adminTab51')).to_be_hidden();p.close();print('PASS role guard',role);return
 p.locator('#adminTab51').click();root=p.locator('#list21');editor=p.locator('#athleteEventPicker157')
 def card(i):return root.locator('.rosterCard158').filter(has_text=a.athletes['fixture-team'][i]['name']).first
 expect(card(0).locator('.rosterMeta158')).to_contain_text('800m・1500m')
 expect(card(1).locator('.rosterMeta158')).to_contain_text('1500m')
 card(0).get_by_role('button',name='編集',exact=True).click()
 expect(editor.locator('#athleteEventChosen157')).to_have_text('800m ・ 1500m')
 editor.locator('#athleteEventChoices157 > summary').click()
 expect(editor.get_by_role('checkbox',name='1500m',exact=True)).to_be_checked()
 expect(editor.locator('input[value="1500."]')).to_have_count(0)
 # No duplicate if the user types the old dot spelling in the additional event box.
 editor.locator('#athleteEventCustom157').fill('1500.');editor.locator('#athleteEventAdd157').click()
 expect(editor.locator('#athleteEventChosen157')).to_have_text('800m ・ 1500m')
 # Standard groups exclude rare/old presets; verified youth/short-track options still exist separately.
 middle=editor.locator('#athleteEventGroups157 > details').filter(has_text='中距離・長距離')
 expect(middle.locator('input')).to_have_count(5)
 for v in ('800m','1500m','3000m','5000m','10000m'):expect(middle.locator(f'input[value="{v}"]')).to_have_count(1)
 special=editor.locator('#athleteEventGroups157 > details').filter(has_text='小学生・U16・室内・地域大会等')
 expect(special).not_to_have_attribute('open','');expect(special.locator('input[value="600m"]')).to_have_count(1)
 for v in ('4×800mR','20km競歩','35km競歩'):expect(editor.locator(f'input[value="{v}"]')).to_have_count(0)
 assert len(editor.locator('#athleteEventGroups157 input').evaluate_all("xs=>[...new Set(xs.map(x=>x.value))]"))==editor.locator('#athleteEventGroups157 input').count()
 for v in ('ジャベリックボール投','ジャベリックスロー','コンバインドA','コンバインドB','ハーフマラソン競歩','マラソン競歩','男女混合4×400mR'):expect(editor.locator(f'input[value="{v}"]')).to_have_count(1)
 # Unrelated edit does not silently rewrite legacy exact DB metric scope.
 p.locator('#save21').click();expect(p.locator('#writeStatus21')).to_contain_text('変更を保存しました');assert a.writes[-1]['event']=='800m.1500.、1500m'
 # Removed preset existing athlete can still inspect/edit it safely.
 card(2).get_by_role('button',name='編集',exact=True).click()
 editor.locator('#athleteEventChoices157 > summary').click()
 expect(editor.get_by_role('checkbox',name='4×800mR',exact=True)).to_be_checked()
 expect(editor.get_by_role('checkbox',name='20km競歩',exact=True)).to_be_checked()
 p.locator('#cancel21').click()
 if p.locator('#form21').is_hidden():p.locator('#eventOpenAthleteRegistrationV1').click()
 editor.locator('#athleteEventChoices157 > summary').click()
 expect(editor.locator('input[value="4×800mR"]')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS dot canonicalization, all categories, optional verified local events, retired preset retention, role and mobile',role,flush=True)
with sync_playwright() as w:
 with w.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  for role in ('coach','athlete','parent'):run(b,role)
