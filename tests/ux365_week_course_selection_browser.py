"""Synthetic three-role course switching: no server changes until explicit save."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import beta185_week_choice_receipt_browser as family
import beta254_coach_week_browser as coach
BASE='--baseline' in sys.argv
def mask(panel):
 return panel.locator('fieldset input:checked').evaluate_all("(rows)=>rows.reduce((m,b)=>m|Number(b.value),0)")
def open_panel(b,role,free=False):
 if role=='coach':
  p,a,cal=coach.mount(b);a.plan=({'course':'free','days':9,'revision':'r1'} if free else a.plan)
  cal.get_by_label('選手の表示').select_option('a');w=cal.locator('[data-coach-week254]')
  expect(w.locator('summary')).to_contain_text('フリー' if free else '週1')
  w.locator('summary').tap();return p,a,cal,w,'通い方','通う曜日を保存',1,8
 store={'row':dict(team_id='fixture-team',athlete_id='a',course='free' if free else 'weekly',days=36 if free else 4,age_band='elementary',revision='initial')}
 p,a,cal,w=family.mount(b,role,store=store)
 return p,a,cal,w,'通い方（必須）','曜日を保存',4,32
def exercise(b,role,width,scale):
 p,a,cal,w,label,save,first,second=open_panel(b,role)
 p.set_viewport_size({'width':width,'height':780});p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
 field=w.get_by_label(label,exact=True);reads=a.reads254 if role=='coach' else a.week_reads
 expect(field).to_have_value('weekly');assert mask(w)==first
 field.select_option('free');assert mask(w)==(0 if BASE else first)
 # Old UI requires checking first again; candidate carries the existing day.
 w.locator(f'input[value="{first}"]').check();w.locator(f'input[value="{second}"]').check();assert mask(w)==first|second
 field.select_option('weekly');assert mask(w)==first
 field.select_option('free');assert mask(w)==(0 if BASE else first|second)
 assert len(a.writes)==0
 assert (a.reads254 if role=='coach' else a.week_reads)==reads
 if BASE:
  print('BASELINE',role,width,scale,'weekly->free drops one day; free round trip drops both',flush=True);p.close();return
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role!='coach':
  expect(w.get_by_label('対象区分')).to_have_value('elementary');expect(w.locator('[data-week-draft261]')).to_be_visible();a.mode='success'
 w.get_by_role('button',name=save,exact=True).click()
 expect(w.locator('summary')).to_contain_text('フリー')
 assert len(a.writes)==1
 row=a.plan if role=='coach' else a.shared
 assert row['course']=='free' and row['days']==first|second
 if role!='coach':assert row['age_band']=='elementary'
 p.locator('#logout20').click();expect(w).to_have_count(0);p.close()
 print('PASS',role,width,scale,'carry day, restore draft, write once, age/scope/logout',flush=True)
def multi(b,role):
 p,a,cal,w,label,save,first,second=open_panel(b,role,True)
 field=w.get_by_label(label,exact=True);expect(field).to_have_value('free');assert mask(w)==first|second
 field.select_option('weekly');assert mask(w)==0
 w.get_by_role('button',name=save,exact=True).click();assert len(a.writes)==0
 field.select_option('free');assert mask(w)==first|second # old returns saved too
 if not BASE:
  # Change free draft to one day, then go through a mode with no prior selection.
  w.locator(f'input[value="{second}"]').uncheck()
  field.select_option('weekly')
  # Earlier explicit empty weekly draft remains empty, avoiding a guess;
  # choose one, then free retains its own draft.
  assert mask(w)==0
  w.locator(f'input[value="{first}"]').check()
  field.select_option('free');assert mask(w)==first
  field.select_option('');field.select_option('free');assert mask(w)==first
  assert len(a.writes)==0
 p.close();print('PASS multi-to-weekly never chooses an arbitrary day',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for width,scale in ((320,125),(390,200)):exercise(b,role,width,scale)
    multi(b,role)
