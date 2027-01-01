"""Regression for beta257 against strict current pagination scope; synthetic only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright,expect
import beta257_coach_registered_practice_browser as mod
Old=mod.API
class API(Old):
 foreign=True
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if not self.foreign and u.path=='/rest/v1/event_attendance' and q.get('status') in (['eq.attending'],['in.(attending,undecided)']) and q.get('select')==['team_id,event_id,athlete_id,status']:
   assert self.role=='coach' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a']
   assert q['event_id'][0].startswith('in.(')
   ids=q['event_id'][0][4:-1].split(',');self.roster_calls.append(ids)
   assert 'competition' not in ids
   return r.fulfill(json=[dict(team_id='fixture-team',event_id=i,athlete_id='a',status='attending') for i in ids])
  return super().respond(r)
mod.API=API
engine=os.environ['SAKURA_TEST_ENGINE']
with sync_playwright() as pw:
 with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for w,z in [(320,125),(390,200)]:
   class Proxy:
    def new_page(self,*args,**kwargs):
     kwargs['viewport']={'width':w,'height':844};p=b.new_page(*args,**kwargs)
     class PageProxy:
      def __getattr__(self,k):return getattr(p,k)
      def add_init_script(self,script):return p.add_init_script(script.replace("125%",str(z)+"%"))
     return PageProxy()
   # Retain the old test's intentionally malformed scope as a separate negative case.
   API.foreign=True
   p,a,c=mod.mount(Proxy());c.get_by_label('選手の表示').select_option('a')
   summary=c.locator('[data-calendar-week-summary256]')
   expect(summary).to_contain_text('登録済み練習を取得できません')
   for day in ('06','09','18'):
    expect(c.locator(f'.schedule-grid037 [data-log-date="2026-12-{day}"] [data-calendar-preview251]')).to_have_count(0)
   assert a.roster_calls and not a.writes
   a.foreign=False;summary.get_by_role('button',name='曜日設定を確認').tap()
   expect(summary).to_contain_text('登録済みの参加予定：2日')
   expect(c.locator('.schedule-grid037 [data-log-date="2026-12-06"] [data-preview-title251]')).to_contain_text('架空日曜練習')
   expect(c.locator('.schedule-grid037 [data-log-date="2026-12-18"] [data-preview-title251]')).to_contain_text('承認済み振替')
   expect(c.locator('.schedule-grid037 [data-log-date="2026-12-09"] [data-calendar-preview251]')).to_have_count(0)
   assert not a.writes
   p.locator('#logout20').click();expect(c.locator('.schedule-grid037')).to_have_count(0);p.close()
   print('PASS foreign-scope response rejected, authorized retry recovered',w,z,engine,flush=True)
   API.foreign=False
   mod.run(Proxy())
   print('PASS original positive suite with only scoped fixture rows',w,z,engine,flush=True)
