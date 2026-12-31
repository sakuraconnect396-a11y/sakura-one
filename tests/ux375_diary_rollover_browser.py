"""Existing mounted diary view follows JST on explicit refresh, not a page reload."""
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
def utc(m,d,h=15,minute=1,year=2026):return datetime(year,m,d,h,minute,tzinfo=timezone.utc)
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
 p.route('**/*',route);p.clock.set_fixed_time(utc(12,25,14,59));p.goto(ORIGIN);login(p);p.locator('#recordsTab49').click()
 if role=='coach':
  p.locator('#diary39 > summary').click();picker=p.locator('#diaryAthlete39');expect(picker.locator('option')).to_have_count(3);picker.select_option('a')
 else:
  diary=p.locator('.family-diary-v1').first;diary.locator(':scope>summary').click();stats=diary.locator('.family-diary-summary-v1');stats.locator(':scope>summary').click()
  if role=='parent':
   expect(stats.get_by_label('集計期間')).to_be_visible();expect(stats.locator('.trend143')).to_have_count(0);assert not seen and not writes;p.close();print('PASS parent existing consent-scoped filter, no private trend',w,scale,flush=True);return
 trend=p.locator('.trend143');label=trend.locator('.trend143-date');status=trend.locator('[role=status]').first
 def check(start,end,text):
  expect(status).to_have_text('記録済みの内容')
  assert seen[-1]==f'(log_date.gte.{start},log_date.lte.{end})',seen[-1]
  expect(label).to_have_text(text)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 def click(name):trend.get_by_role('button',name=name,exact=True).click()
 check('2026-12-21','2026-12-25','2026年 12/21〜12/25')
 click('月間');check('2026-12-01','2026-12-25','2026年 12/01〜12/25')
 expect(trend.locator('[data-trend-today265]')).to_have_attribute('data-trend-day','2026-12-25')
 p.clock.set_fixed_time(utc(12,25));before=len(seen)
 click('今日へ')
 if BASE:
  check('2026-12-01','2026-12-25','2026年 12/01〜12/25');assert len(seen)==before
  expect(trend.locator('[data-trend-today265]')).to_have_attribute('data-trend-day','2026-12-25')
 else:
  check('2026-12-01','2026-12-26','2026年 12/01〜12/26');assert len(seen)==before+1
  expect(trend.locator('[data-trend-today265]')).to_have_attribute('data-trend-day','2026-12-26')
 click('前の期間');check('2026-11-01','2026-11-30','2026年 11/01〜11/30')
 p.clock.set_fixed_time(utc(12,31));before=len(seen);click('集計を更新')
 check('2026-11-01','2026-11-30','2026年 11/01〜11/30');assert len(seen)==before+1
 click('次の期間')
 if BASE:check('2026-12-01','2026-12-25','2026年 12/01〜12/25')
 else:
  check('2026-12-01','2026-12-31','2026年 12/01〜12/31')
  click('今月へ');check('2027-01-01','2027-01-01','2027年 01/01〜01/01')
  expect(trend.locator('[data-trend-today265]')).to_have_attribute('data-trend-day','2027-01-01')
 click('週間')
 if BASE:check('2026-12-21','2026-12-25','2026年 12/21〜12/25')
 else:check('2026-12-28','2027-01-01','2026/12/28 〜 2027/01/01')
 p.clock.set_fixed_time(utc(1,3,year=2027));before=len(seen);click('集計を更新')
 if BASE:check('2026-12-21','2026-12-25','2026年 12/21〜12/25')
 else:check('2027-01-04','2027-01-04','2027年 01/04〜01/04')
 assert len(seen)==before+1 and not writes
 setattr(api,'revoke' if role=='coach' else 'reject',True);before=len(seen);click('集計を更新')
 expect(status).to_contain_text('集計を取得できませんでした');expect(trend.locator('.trend143-cards')).to_have_count(0);assert len(seen)==before
 p.locator('#logout20').click();expect(p.locator('.trend143')).to_have_count(0)
 p.close();print(('BASE today stale Dec25 after Dec26/Jan1/Jan4' if BASE else 'PASS active view JST day/month/week rollover, historical month unchanged, scoped refresh no writes'),role,w,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,scale in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,scale)
