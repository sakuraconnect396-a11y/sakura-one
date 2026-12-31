"""Actual calendar, athlete entry, and coach dashboard; all fictional."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta186_event_roster_browser as team
import beta202_athlete_race_home_browser as athlete
from staff_visibility_browser import StaffApi,fixture

ROOT=Path(sys.argv[1]).resolve()
baseline='--baseline' in sys.argv
def check_options(p,box):
 expect(box.get_by_label('800m',exact=True)).to_be_visible()
 if baseline:
  expect(box.get_by_label('100m',exact=True)).to_have_count(0)
  expect(box.get_by_label('200m',exact=True)).to_have_count(0)
  return
 extra=box.locator('.raceExtraUx364')
 expect(extra).not_to_have_attribute('open','')
 extra.locator(':scope > summary').click()
 for name in ('100m','200m','400m'):
  expect(box.get_by_label(name,exact=True)).to_be_visible()
 box.get_by_label('100m',exact=True).check()
 box.get_by_label('200m',exact=True).check()
 expect(extra.locator(':scope > summary')).to_contain_text('2種目選択中')
 extra.locator(':scope > summary').click()
 expect(extra).not_to_have_attribute('open','')
 expect(box.get_by_label('100m',exact=True)).to_be_hidden()
 expect(extra.locator(':scope > summary')).to_contain_text('2種目選択中')
 extra.locator(':scope > summary').click()
 for w,scale in [(320,125),(390,200)]:
  p.set_viewport_size({'width':w,'height':844})
  p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  assert extra.locator(':scope > summary').evaluate('x=>x.getBoundingClientRect().height')>=44
  assert box.get_by_label('100m',exact=True).evaluate('x=>x.closest("label").getBoundingClientRect().height')>=44
  assert box.get_by_label('100m',exact=True).evaluate('x=>parseFloat(getComputedStyle(x.closest("label")).fontSize)')>= (18 if scale==125 else 30)
 extra.evaluate("x=>x.scrollIntoView({block:'start'})")
 p.wait_for_timeout(100)
 extra.screenshot(path='/tmp/ux364-'+os.environ.get('SAKURA_TEST_ENGINE','chromium')+'.png')
 # Real checkbox click path, not directly setting the form's value.
 # Selecting many existing events must not exceed the server's length limit.
 box.evaluate('''node=>{const outer=node.querySelector('.raceExtraUx364');outer.open=true;
 for(const part of outer.querySelectorAll('details'))part.open=true;
 for(const input of node.querySelectorAll('input[type=checkbox]:not(:checked)'))input.click();}''')
 expect(box.get_by_role('status')).to_contain_text('合計120文字まで')
 assert box.locator('input:checked').evaluate_all("xs=>[...xs.map(x=>x.value).join('、')].length")<=120
 box.evaluate('''node=>{for(const input of node.querySelectorAll('input:checked'))if(!['100m','200m'].includes(input.value))input.click();}''')
 expect(box.get_by_role('status')).to_be_hidden()
 expect(extra.locator(':scope > summary')).to_contain_text('2種目選択中')
 extra.locator(':scope > summary').click()

def coach(b):
 s=team.Store();p,a,cal=team.mount(b,'coach',s)
 f=team.create(cal,'架空小学生大会');box=f.locator('.raceChoices040')
 check_options(p,box)
 assert not s.posts and not s.calls
 if baseline:
  p.close();print('BASELINE coach calendar lacks existing sprint events',flush=True);return
 team.pick(f);f.get_by_role('button',name='保存して公開する',exact=True).click()
 expect(cal.get_by_text('大会を登録し、出場選手 2人を参加予定にしました。',exact=True)).to_be_visible()
 assert len(s.posts)==len(s.calls)==1
 assert s.posts[0]['calendar_discipline']=='100m、200m'
 p.close()
 # The same stored scheduled discipline is visible in the authorized family
 # views; no change to participant registration or permission.
 for role in ('athlete','parent'):
  p,a,cal=team.mount(b,role,s)
  event=cal.locator('.athlete-meets-v1 [data-meet-event]').filter(has_text='架空小学生大会')
  expect(event.locator('summary')).to_contain_text('100m、200m')
  expect(cal.locator('form.schedule-editor037 .raceChoices040')).to_have_count(0)
  if role=='parent':
   p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
   expect(cal.locator('.upcoming97').get_by_role('button',name='架空小学生大会',exact=False)).to_have_count(0)
  p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 print('PASS coach calendar sprint selection saved using existing field, athlete/parent display, scope',flush=True)


def legacy(b):
 if baseline:return
 s=team.Store();p,a,cal=team.mount(b,'coach',s)
 panel=p.locator('#eventCreate47');panel.locator(':scope>summary').click()
 f=p.locator('#eventForm47');box=f.locator('.raceChoices040')
 expect(box.locator('.raceExtraUx364')).to_be_visible()
 box.locator('.raceExtraUx364 > summary').click()
 box.get_by_label('100m',exact=True).check()
 box.get_by_label('200m',exact=True).check()
 team.pick(f);f.locator('[name=title]').fill('架空の従来大会');f.locator('[name=date]').fill('2026-12-18')
 f.get_by_role('button',name='予定を登録',exact=True).click()
 expect(p.locator('#eventStatus47')).to_contain_text('出場選手 2人を参加予定にしました。')
 assert len(s.posts)==len(s.calls)==1 and s.posts[0]['calendar_discipline']=='100m、200m'
 p.close()
 # Reopen the actual persisted event via the existing legacy attendance
 # editor; do not use an injected JS application seam.
 class EditAPI(team.API):
  def respond(self,r):
   u=urlsplit(r.request.url);q=parse_qs(u.query)
   if u.path=='/rest/v1/team_events' and r.request.method=='PATCH':
    assert self.role=='coach' and q['team_id']==['eq.fixture-team']
    id=q['id'][0][3:];patch=r.request.post_data_json
    self.store.patches.append(patch);self.store.events[id].update(patch)
    return r.fulfill(json=[dict(id=id)])
   return super().respond(r)
 base=team.API;team.API=EditAPI
 s.patches=[];event_id=s.posts[0]['id']
 for raw,known in [('100m.200m',True),('100m、旧種目の記録',False)]:
  s.events[event_id]['calendar_discipline']=raw
  p,a,cal=team.mount(b,'coach',s)
  # The real existing competition row has a legacy edit form.
  card=p.locator('#eventsList46 details[data-competition-event190]').filter(has_text='架空の従来大会')
  expect(card).to_have_count(1)
  if not card.evaluate('x=>x.open'):card.locator(':scope > summary').click()
  edit=card.locator('form:has(.raceChoices040)')
  box=edit.locator('.raceChoices040')
  expect(box).to_be_visible()
  if known:
   expect(box.get_by_label('100m',exact=True)).to_be_checked()
   expect(box.get_by_label('200m',exact=True)).to_be_checked()
   expect(box.locator('.raceExtraUx364')).to_have_attribute('open','')
   box.get_by_label('400m',exact=True).check();box.get_by_label('400m',exact=True).uncheck()
  else:expect(box.get_by_label(raw,exact=True)).to_be_checked()
  before=len(s.patches);edit.get_by_role('button',name='変更を保存',exact=True).click()
  expect(edit.get_by_text('変更はありません。',exact=True)).to_be_visible()
  assert len(s.patches)==before
  edit.get_by_label('会場',exact=True).fill('架空会場'+('1' if known else '2'))
  edit.get_by_role('button',name='変更を保存',exact=True).click()
  for _ in range(50):
   if len(s.patches)>before and s.patches[-1]['calendar_discipline']==raw:break
   p.wait_for_timeout(50)
  assert s.patches[-1]['calendar_discipline']==raw
  p.close()
 team.API=base
 assert len(s.patches)==2
 print('PASS legacy registration and unchanged stored exact known/unknown text',flush=True)

def self_entry(b):
 a=athlete.API();p=athlete.mount(b,a);p.locator('[data-home-action=race]').click()
 p.locator('[data-race-home-picker202] [data-race-choice202]').last.click()
 forms=p.locator('#seasonSchedule037 form.schedule-editor037')
 box=forms.locator('.raceChoices040');check_options(p,box)
 assert not a.writes
 if baseline:
  p.close();print('BASELINE personal race lacks existing sprint events',flush=True);return
 forms.get_by_label('予定名',exact=True).fill('架空個人大会')
 forms.get_by_label('開始日',exact=True).fill('2026-12-20')
 forms.get_by_role('button',name='予定を保存',exact=True).click()
 expect(forms).to_have_count(0)
 assert len(a.writes)==1 and a.writes[0]['discipline']=='100m、200m'
 p.locator('#logout20').click();p.close();print('PASS athlete personal schedule exact two events, existing scope',flush=True)

class Dashboard(StaffApi):
 def __init__(self):
  super().__init__('coach')
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/staff_workspace_040':return r.fulfill(json=[dict(team_id='fixture-team',label='架空チーム')])
  if u.path=='/rest/v1/rpc/staff_dashboard_040':
   rows=[dict(id='a',name='架空短距離',event='100m、200m',locations=['横浜']),dict(id='c',name='架空長距離',event='1500m',locations=['世田谷'])]
   return r.fulfill(json=dict(athletes=rows,health={},records=[],logs=[],meets=[],goals=[],reviews=[],standards=[]))
  return super().respond(r)
def dashboard(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 a=Dashboard();fixture(p,a,ROOT,True);p.locator('#adminTab51').click()
 panel=p.locator('#staffDashboard040');panel.locator(':scope > summary').click()
 cards=panel.locator('.staff-cards040 h4');expect(cards).to_have_count(2)
 box=panel.locator('.raceChoices040')
 if baseline:
  expect(box.get_by_label('100m',exact=True)).to_have_count(0);p.close();print('BASELINE dashboard sprint filter absent',flush=True);return
 box.locator('.raceExtraUx364 > summary').click()
 box.get_by_label('100m',exact=True).check();expect(cards).to_have_text(['架空短距離'])
 box.get_by_role('button',name='種目をすべて解除').click();expect(cards).to_have_count(2)
 box.get_by_label('1500m',exact=True).check();expect(cards).to_have_text(['架空長距離'])
 p.locator('#logout20').click();expect(panel).to_be_hidden();p.close()
 print('PASS coach dashboard filter existing sprint/long-distance and clear',flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   coach(b);self_entry(b);dashboard(b);legacy(b)
