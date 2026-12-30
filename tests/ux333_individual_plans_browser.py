"""Actual coach management entry; synthetic data only, compare old 100-row cutoff."""
import os,sys
from datetime import date,timedelta
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from coach_diary_history_v1_browser import API as HistoryAPI,panel
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(HistoryAPI):
 def __init__(self,role):
  super().__init__(role);self.calls=[];self.mode='normal';self.held_plan=None;self.size=201
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_targets' and 'training_menus.training_date' in q:
   assert self.role=='coach' and r.request.method=='GET'
   team,ath=self.selected(q);off=int(q.get('offset',['0'])[0]);limit=int(q['limit'][0])
   assert q['training_menus.draft']==['eq.false']
   self.calls.append((team,ath,off,limit))
   if self.mode=='403':return r.fulfill(status=403,json={'code':'42501'})
   if self.mode=='503' and off==200:return r.fulfill(status=503,json={})
   if ath!='a' or team!='fixture-team':return r.fulfill(json=[])
   today=date.fromisoformat(q['training_menus.training_date'][0][4:])
   rows=[dict(team_id=team,athlete_id=ath,training_menus=dict(id=f'plan-{i:03}',team_id=team,training_date=str(today+timedelta(days=(201-i)//2)),detail=f'架空個別予定{i:03}\nタイム詳細{i:03}',notes=f'備考{i:03}',draft=False)) for i in range(1,self.size+1)]
   rows=rows[off:off+limit]
   if self.mode=='duplicate' and off==200:rows[0]['training_menus']['id']='plan-200'
   if self.mode=='scope' and rows:rows[0]['athlete_id']='other'
   if self.mode=='draft' and rows:rows[0]['training_menus']['draft']=True
   if self.mode=='foreign' and rows:rows[0]['training_menus']['team_id']='other-team'
   if self.mode=='hold' and off==0:self.held_plan=(r,rows);return
   if limit==200:assert q['order']==['menu_id'] and 'team_id,athlete_id,training_menus!inner' in q['select'][0]
   return r.fulfill(json=rows)
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#adminTab51')).to_be_hidden();assert not a.calls;p.close();return
 p.locator('#adminTab51').click();n=panel(p,'架空 Ａ')
 box=n.get_by_role('heading',name='個別練習予定',exact=True).locator('..')
 if '--baseline' in sys.argv:
  expect(box.locator('details')).to_have_count(100);expect(box).to_contain_text('最大100件')
  expect(box).not_to_contain_text('架空個別予定201')
  print('BASE',w,s,'nearest omitted, 100 rendered, height',box.bounding_box()['height'],flush=True);p.close();return
 cards=box.locator('[data-individual-plan-id-ux333]');status=box.get_by_role('status');retry=box.get_by_role('button',name='個別予定を再取得');more=box.get_by_role('button',name='さらに30件の個別予定を表示')
 expect(cards).to_have_count(10);expect(status).to_have_text('公開済みの個別予定 10 / 201件')
 expect(cards.first).to_contain_text('架空個別予定200');expect(cards.nth(1)).to_contain_text('架空個別予定201');expect(cards.first).not_to_contain_text('架空個別予定001')
 print('CANDIDATE',w,s,'10 rendered, all 201 available, height',box.bounding_box()['height'],flush=True)
 assert [x[2:] for x in a.calls]==[(0,200),(200,200)]
 cards.first.locator('summary').click();expect(cards.first.get_by_text('タイム詳細200',exact=False)).to_be_visible();expect(cards.first).to_contain_text('備考200')
 while more.is_visible():more.click()
 expect(cards).to_have_count(201);expect(status).to_have_text('公開済みの個別予定 201 / 201件')
 ids=cards.evaluate_all("els=>els.map(x=>x.dataset.individualPlanIdUx333)");assert len(set(ids))==201 and set(ids)=={f'plan-{i:03}' for i in range(1,202)}
 assert len(a.calls)==2
 # A separate unsaved diary correction is retained when leaving the management tab.
 first=n.locator('.coach-diary-history-card-v1').first
 first.locator(':scope>summary').click();first.get_by_role('button',name='記録を修正').click()
 form=first.locator('form[data-coach-correction-v1]');form.get_by_label('練習内容').fill('保存前の架空日誌')
 p.locator('#homeTab45').click();p.locator('#adminTab51').click()
 expect(form.get_by_label('練習内容')).to_have_value('保存前の架空日誌')
 expect(status).to_have_text('個別予定を再取得してください。');expect(cards).to_have_count(0);expect(retry).to_be_enabled()
 retry.click();expect(cards).to_have_count(10);expect(form.get_by_label('練習内容')).to_have_value('保存前の架空日誌')
 form.get_by_role('button',name='取消').click()
 for mode in ('403','503','duplicate','scope','draft','foreign'):
  a.mode=mode;retry.click();expect(status).to_contain_text('個別予定を取得できませんでした');expect(cards).to_have_count(0);expect(retry).to_be_enabled()
 a.mode='normal';a.size=2;retry.click();expect(status).to_have_text('公開済みの個別予定 2 / 2件');expect(cards).to_have_count(2);expect(more).to_be_hidden()
 a.size=0;retry.click();expect(status).to_have_text('公開済みの個別予定はありません。');expect(cards).to_have_count(0)
 a.size=201;a.mode='hold';retry.click()
 for _ in range(80):
  if a.held_plan:break
  p.wait_for_timeout(25)
 assert a.held_plan;old,rows=a.held_plan
 a.mode='normal';p.locator('#athleteNameFilter30').fill('架空C');other=panel(p,'架空C')
 expect(other.get_by_text('公開済みの個別予定はありません。')).to_be_visible()
 total=len(a.calls);old.fulfill(json=rows);p.wait_for_timeout(150);assert len(a.calls)==total
 expect(other.locator('[data-individual-plan-id-ux333]')).to_have_count(0)
 p.locator('#athleteFilterReset30').click();n=panel(p,'架空 Ａ');expect(n.locator('[data-individual-plan-id-ux333]')).to_have_count(10)
 def hold_current(n):
  a.held_plan=None;a.mode='hold';n.get_by_role('button',name='個別予定を再取得').click()
  for _ in range(80):
   if a.held_plan:break
   p.wait_for_timeout(25)
  assert a.held_plan
  a.mode='normal';return a.held_plan
 old,rows=hold_current(n)
 p.locator('#team21').select_option('fixture-other-team');other=panel(p,'別チーム選手')
 expect(other.get_by_text('公開済みの個別予定はありません。')).to_be_visible()
 total=len(a.calls);old.fulfill(json=rows);p.wait_for_timeout(150);assert len(a.calls)==total
 expect(other.locator('[data-individual-plan-id-ux333]')).to_have_count(0)
 p.locator('#team21').select_option('fixture-team');n=panel(p,'架空 Ａ');expect(n.locator('[data-individual-plan-id-ux333]')).to_have_count(10)
 assert not a.posts and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 old,rows=hold_current(n);p.locator('#logout20').click();expect(p.locator('[data-individual-plan-id-ux333]')).to_have_count(0)
 total=len(a.calls);old.fulfill(json=rows);p.wait_for_timeout(150);assert len(a.calls)==total
 p.close();print('PASS all 201, same day distinct IDs, notes, 403/503/overlap/scope/draft/retry/empty/short/stale athlete/team/logout, writes0',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w,s in ((320,125),(390,200)):run(b,role,w,s)
