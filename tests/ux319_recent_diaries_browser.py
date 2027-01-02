"""Long coach recent-diary button previews, exact authorized diary jump, no write."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from datetime import datetime,timezone
import os,sys
from playwright.sync_api import sync_playwright,expect
from coach_diary_history_v1_browser import API as CoachAPI
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
ROOT=Path(sys.argv[1]).resolve();BASELINE='--baseline' in sys.argv
BASE='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
LONG='架空練習内容：'+('ウォーミングアップとペース走の設定を確認。'*12)+'全文の末尾'
class API(CoachAPI):
 def __init__(self):
  super().__init__('coach');self.bad=False;self.failed=0;self.recent=[];self.counts=[]
  for i,row in enumerate(self.rows_history[:11]):
   if i==1:continue # keep one real short preview
   row['detail']='【練習種別：ジョグ】\n'+LONG+f'{i}\n\n【選手の感想】\n架空感想{i}'
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/staff_workspace_040':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/staff_permissions_040':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/get_chat_unread_total_v1':return r.fulfill(json=5)
  if u.path=='/rest/v1/rpc/coach_regular_practice_counts_v1':
   self.counts.append(r.request.post_data_json);return r.fulfill(json=[])
  if u.path=='/rest/v1/makeup_requests' and q.get('select')==['id,team_id,status']:
   team=q['team_id'][0][3:];return r.fulfill(json=[dict(id='pending',team_id=team,status='pending')])
  if u.path=='/rest/v1/training_logs' and 'athletes!training_logs_team_id_athlete_id_fkey!inner' in q.get('select',[''])[0]:
   assert r.request.method=='GET'
   team=q['team_id'][0][3:];self.recent.append(team)
   assert q['athletes.status']==['eq.active'] and q['limit']==['11']
   if self.failed:return r.fulfill(status=self.failed,json={})
   rows=[]
   for row in self.rows_history[:11] if team=='fixture-team' else self.rows_history[:1]:
    x=dict(row,team_id='other' if self.bad else team,athlete_id='a' if team=='fixture-team' else 'd')
    x['athletes']=dict(id=x['athlete_id'],name='架空選手' if team=='fixture-team' else '別チーム選手',status='active')
    rows.append(x)
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,event,grade,status']:
   return r.fulfill(json=[a for a in self.athletes[q['team_id'][0][3:]] if a['status']=='active'])
  return super().respond(r)
def mount(b,api,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return api.respond(r)
  if f'{u.scheme}://{u.netloc}'==BASE:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route)
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 p.clock.set_fixed_time(datetime(2026,12,24,12,tzinfo=timezone.utc));p.goto(BASE);login(p);return p
def run(b,role,width,scale):
 a=API() if role=='coach' else DiaryCalendarAPI(role)
 p=mount(b,a,width,scale)
 if role!='coach':
  p.locator('#recordsTab49').click();expect(p.locator('#coachDaily136')).to_be_hidden();expect(p.locator('#coachDaily136 button')).to_have_count(0);p.close();print('PASS hidden',role,width,scale,flush=True);return
 p.locator('#adminTab51').click()
 panel=p.locator('#staffDashboard040');panel.locator(':scope>summary').click()
 box=panel.locator('#coachDaily136');expect(box.get_by_role('heading',name='最近の練習日誌')).to_be_visible()
 listing=box.locator('.coach-recent-diary136');buttons=listing.locator('button');expect(buttons).to_have_count(10)
 expect(box.get_by_text('確認待ち 1件')).to_be_visible();expect(box.get_by_text('未読 5件')).to_be_visible()
 expect(listing.get_by_text('以前の日誌は記録タブから確認できます。')).to_be_visible()
 long=buttons.first.locator('.recent-diary-menu136');short=buttons.nth(1).locator('.recent-diary-menu136')
 expect(long).to_contain_text('架空練習内容');expect(short).to_contain_text('架空メニュー64')
 # Preview first line was already capped at 80 characters in baseline. Measure visual lines.
 lines=lambda element:element.evaluate('e=>e.getBoundingClientRect().height/(parseFloat(getComputedStyle(e).lineHeight)||parseFloat(getComputedStyle(e).fontSize)*1.2)')
 print('BASELINE' if BASELINE else 'CANDIDATE',width,scale,'list height',listing.evaluate('e=>Math.round(e.getBoundingClientRect().height)'), 'long lines',lines(long),'short lines',lines(short),flush=True)
 if BASELINE:
  assert lines(long)>2.1;p.close();return
 assert lines(long)<=2.05 and lines(short)<=2.05
 assert long.evaluate('e=>getComputedStyle(e).webkitLineClamp')=='2'
 # All entries, labels and actual destination retained, no extra list API.
 assert buttons.evaluate_all('es=>es.every(e=>e.getBoundingClientRect().height>=44)')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 count=len(a.recent);buttons.first.click()
 expect(p.locator('#diary39').get_by_label('日誌を確認する選手')).to_have_value('a')
 item=p.locator('#diary39 [data-coach-diary-id=log-065]')
 expect(item).to_have_attribute('open','');expect(item.get_by_text('全文の末尾0',exact=False)).to_be_visible();expect(item.get_by_text('架空感想0',exact=True)).to_be_visible()
 assert len(a.recent)==count and not a.posts
 p.locator('#adminTab51').click();panel.locator(':scope>summary').click();expect(buttons).to_have_count(10)
 a.bad=True;box.get_by_role('button',name='今日の確認を更新').click()
 expect(box.get_by_text('日誌を取得できませんでした。',exact=False)).to_be_visible();expect(buttons).to_have_count(0)
 a.bad=False
 for status in (403,503):
  a.failed=status;before=len(a.recent);box.get_by_role('button',name='今日の確認を更新').click()
  expect(box.get_by_text('日誌を取得できませんでした。',exact=False)).to_be_visible();expect(buttons).to_have_count(0)
  assert len(a.recent)>before
 a.failed=0;box.get_by_role('button',name='今日の確認を更新').click();expect(buttons).to_have_count(10)
 p.locator('#team21').select_option('fixture-other-team');expect(box.get_by_role('button',name='別チーム選手',exact=False)).to_be_visible();expect(box.get_by_role('button',name='架空選手',exact=False)).to_have_count(0)
 p.locator('#logout20').click();expect(box).to_be_hidden();expect(box.locator('button')).to_have_count(0);assert not a.posts
 p.close();print('PASS full diary / wrong scope / 403 / 503 / team / logout',width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for width,scale in ((320,125),(390,200)):
    for role in (('coach',) if BASELINE else ('coach','athlete','parent')):run(b,role,width,scale)
