"""Actual coach/athlete diary-period entry: distinguish year boundaries and historical months."""
import os,sys
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta143_coach_diary_trend_browser import API as CoachAPI
from beta144_athlete_diary_trend_browser import API as AthleteAPI
from training_planner_browser import login
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def run(b,role,w,scale):
 api=(CoachAPI if role=='coach' else AthleteAPI)(role)
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block',timezone_id='Pacific/Honolulu')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 seen=[];writes=[]
 def route(r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.hostname and u.hostname.endswith('.supabase.co'):
   if r.request.method in ('PATCH','DELETE','PUT') or (r.request.method=='POST' and '/rpc/' not in u.path and not u.path.startswith('/auth/')):writes.append(u.path)
   if u.path=='/rest/v1/training_logs' and q.get('select')==['id,team_id,athlete_id,log_date,distance_km']:seen.append(q['and'][0])
   return api.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route)
 p.clock.set_fixed_time(datetime(2027,1,3,1,0,tzinfo=timezone.utc));p.goto(ORIGIN);login(p);p.locator('#recordsTab49').click()
 if role=='coach':
  p.locator('#diary39 > summary').click();picker=p.locator('#diaryAthlete39');expect(picker.locator('option')).to_have_count(3);picker.select_option('a')
 else:
  diary=p.locator('.family-diary-v1').first;diary.locator(':scope>summary').click();stats=diary.locator('.family-diary-summary-v1');stats.locator(':scope>summary').click()
  if role=='parent':
   expect(stats.get_by_label('集計期間')).to_be_visible();expect(stats.locator('.trend143')).to_have_count(0);assert not seen and not writes;p.close();print('PASS parent consent-scoped existing filter; no private trend',w,scale,flush=True);return
 trend=p.locator('.trend143');label=trend.locator('.trend143-date');status=trend.locator('[role=status]').first
 def check(start,end,old,new):
  expect(status).to_have_text('記録済みの内容')
  assert seen[-1]==f'(log_date.gte.{start},log_date.lte.{end})',seen[-1]
  expect(label).to_have_text(old if BASE else new)
  if not BASE:
   assert label.evaluate("""e=>{const r=e.getBoundingClientRect();const buttons=[...e.parentElement.querySelectorAll('button')];return e.scrollWidth<=e.clientWidth+1&&buttons.every(b=>{const x=b.getBoundingClientRect();return x.width>=44&&x.height>=44&&(x.right<=r.left+1||x.left>=r.right-1||x.top>=r.bottom-1||x.bottom<=r.top+1)})}""")
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  return label.inner_text()
 first=check('2026-12-28','2027-01-03','12/28〜01/03','2026/12/28 〜 2027/01/03')
 if os.environ.get('SAKURA_UX344_SHOT') and role=='coach':
  period=trend.locator('.trend143-period');period.evaluate("x=>x.scrollIntoView({block:'center'})");p.wait_for_timeout(150);period.screenshot(path=os.environ['SAKURA_UX344_SHOT'])
 trend.get_by_role('button',name='月間').click()
 check('2027-01-01','2027-01-03','01/01〜01/03','2027年 01/01〜01/03')
 trend.get_by_role('button',name='前の期間').click()
 dec=check('2026-12-01','2026-12-31','12/01〜12/31','2026年 12/01〜12/31')
 expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible()
 # Twelve prior months, including another December with the exact same dates.
 for _ in range(12):
  before=len(seen);trend.get_by_role('button',name='前の期間').click();expect(status).to_have_text('記録済みの内容');assert len(seen)==before+1
 earlier=check('2025-12-01','2025-12-31','12/01〜12/31','2025年 12/01〜12/31')
 assert (dec==earlier)==BASE
 assert len(seen)==15 and not writes
 trend.get_by_role('button',name='次の期間').click()
 check('2026-01-01','2026-01-31','01/01〜01/31','2026年 01/01〜01/31')
 trend.get_by_role('button',name='今月へ').click()
 check('2027-01-01','2027-01-03','01/01〜01/03','2027年 01/01〜01/03')
 trend.get_by_role('button',name='週間').click()
 check('2026-12-28','2027-01-03','12/28〜01/03','2026/12/28 〜 2027/01/03')
 assert len(seen)==18 and not writes
 # Scope revoked; visible period remains accurate, stale data absent.
 setattr(api,'revoke' if role=='coach' else 'reject',True)
 trend.get_by_role('button',name='集計を更新').click()
 expect(status).to_contain_text('集計を取得できませんでした');expect(trend.locator('.trend143-cards')).to_have_count(0);assert len(seen)==18
 p.locator('#logout20').click();expect(p.locator('.trend143')).to_have_count(0)
 p.close();print(('BASE duplicate December labels / ambiguous cross-year' if BASE else 'PASS full year / year boundary / 18 unchanged scoped reads / no writes'),role,w,scale,repr(first),repr(dec),repr(earlier),flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,scale in ((320,100),(320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,scale)
