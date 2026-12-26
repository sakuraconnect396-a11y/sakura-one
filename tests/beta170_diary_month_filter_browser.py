"""Exact beta 170, synthetic Auth and REST only; 3 roles, month boundary, pagination, edit lock."""
import os,re,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import coach_diary_history_v1_browser as coach
import diary_history_v1_browser as member

def month_api(base,attr):
 class API(base):
  def __init__(self,*a,**kw):
   super().__init__(*a,**kw)
   self.month_calls=[];self.bad_month=False
  def respond(self,route):
   q=parse_qs(urlsplit(route.request.url).query)
   if self.role=='coach' and urlsplit(route.request.url).path=='/rest/v1/athletes' and q.get('select')==['id,name,event,grade,status']:
    return route.fulfill(json=[a for a in self.athletes[q['team_id'][0][3:]] if a['status']=='active'])
   if urlsplit(route.request.url).path=='/rest/v1/training_logs' and q.get('select',[''])[0].startswith('id,team_id,athlete_id,log_date,detail,times') and 'and' in q:
    r=re.fullmatch(r'\(log_date.gte.(\d{4}-\d{2}-\d{2}),log_date.lt.(\d{4}-\d{2}-\d{2})\)',q['and'][0]);assert r,q
    self.month_calls.append((r[1],r[2],q.get('or')))
    old=getattr(self,attr)
    setattr(self,attr,old if self.bad_month else [x for x in old if r[1]<=x['log_date']<r[2]])
    try:return super().respond(route)
    finally:setattr(self,attr,old)
   return super().respond(route)
 return API
coach.API=month_api(coach.API,'rows_history')
member.API=month_api(member.API,'history_rows')
def run(b,role):
 if role=='coach':
  p,a=coach.mount(b);p.locator('#recordsTab49').click();n=p.locator('#diary39');n.locator(':scope>summary').click();n.locator('#diaryAthlete39').select_option('a');cards=n.locator('.coach-diary-history-card-v1')
 else:
  p,a,n=member.mount(b,role);cards=n.locator('.family-diary-card-v1')
 month=n.get_by_label('日誌の表示月',exact=True);bar=n.locator('.diary-month-filter170')
 refresh=n.get_by_role('button',name='日誌を再取得');more=n.get_by_role('button',name='以前の日誌を30件表示')
 expect(cards).to_have_count(30);expect(month).to_be_enabled();expect(bar).to_contain_text('表示：全期間')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 # Month with >30 sessions; page boundary stays within same month, no duplicate.
 month.fill('2026-12');month.dispatch_event('change');expect(bar).to_contain_text('2026年12月');expect(cards).to_have_count(30);expect(more).to_be_visible();more.click()
 expect(cards).to_have_count(39);expect(more).to_be_hidden()
 assert a.month_calls[-1][:2]==('2026-12-01','2027-01-01') and a.month_calls[-1][2]
 assert all(x.startswith('2026-12') for x in cards.locator('time').evaluate_all('nodes=>nodes.map(n=>n.dateTime)'))
 # Switch to earlier month and verify complete history, then open editing without losing chosen month.
 month.fill('2026-11');month.dispatch_event('change');expect(cards).to_have_count(26);expect(more).to_be_hidden();expect(bar).to_contain_text('2026年11月')
 assert a.month_calls[-1][:2]==('2026-11-01','2026-12-01')
 if role!='parent':
  first=cards.first
  if role=='coach':
   first.locator(':scope>summary').click();first.get_by_role('button',name='記録を修正').click();form=first.locator('form[data-coach-correction-v1]')
  else:
   first.locator('.diary-sheet-toggle134').click();first.get_by_role('button',name='編集',exact=True).click();form=first.locator('form.diary-history-edit-v1')
  form.locator('textarea').first.fill('架空の保存前入力')
  expect(month).to_be_disabled();expect(bar.get_by_role('button',name='全期間')).to_be_disabled();expect(bar.get_by_role('button',name='今月')).to_be_disabled()
  form.get_by_role('button',name='取消',exact=True).click();expect(month).to_be_enabled();expect(bar).to_contain_text('2026年11月')
 else:expect(n.get_by_role('button',name='編集',exact=True)).to_have_count(0)
 # Server returning rows outside the requested month is rejected.
 a.bad_month=True;refresh.click();expect(cards).to_have_count(0);expect(n.get_by_text('日誌を取得できませんでした。',exact=False)).to_be_visible()
 a.bad_month=False;refresh.click();expect(cards).to_have_count(26)
 month.fill('2027-01');month.dispatch_event('change');expect(cards).to_have_count(0);expect(n.get_by_text('この月',exact=False)).to_be_visible();expect(more).to_be_hidden()
 bar.get_by_role('button',name='今月').click();expect(month).to_have_value('2026-12');expect(cards).to_have_count(30);expect(bar).to_contain_text('2026年12月')
 bar.get_by_role('button',name='全期間').click();expect(cards).to_have_count(30);expect(bar).to_contain_text('表示：全期間');assert not month.input_value()
 assert not getattr(a,'posts',[]) and not getattr(a,'edits',[]) and not getattr(a,'deletes',[])
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close();print('PASS',role,'month boundary, 39/26/0, exact scope rejection, unchanged write auth, 320px125%',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ['coach','athlete','parent']:run(b,role)
