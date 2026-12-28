"""Poll deadline labels reflect exact JST cutoff, fictional roles only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import parent_polls_beta89_browser as f
ROOT=Path(sys.argv[1]).resolve();f.root=ROOT
BASE='--baseline' in sys.argv
class API(f.API):
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/team_poll_list_052':
   d=r.request.post_data_json;assert d['p_team'] in self.athletes
   data=[('all-day','2026-12-23T15:00:00Z',False),('morning','2026-12-24T00:00:00Z',False),
         ('evening','2026-12-24T18:30:00+09:00',True),('seconds','2026-12-24T01:15:30Z',False),
         ('fraction','2026-12-23T15:00:00.000001Z',True),('year-end','2026-12-31T15:00:00Z',False)]
   return r.fulfill(json=[dict(id=id,title='架空 '+id,deadline=due,createdAt='2026-12-18T01:05:'+str(59-i).zfill(2)+'Z',closed=closed,multiple=False,myChoices=[],options=['朝','夕'],totals=None) for i,(id,due,closed) in enumerate(data)])
  return super().respond(r)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block')
 a=API(role)
 def intercept(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==f.base:
   path=ROOT/(u.path.lstrip('/') or 'index.html')
   if path.is_file() and path.parent==ROOT:return r.fulfill(path=path,content_type='text/javascript' if path.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',intercept);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 p.goto(f.base);f.login(p);p.locator('#contactTab49').click()
 n=p.locator('#teamPolls052');cards=n.locator('[data-poll-id]');expect(cards).to_have_count(6)
 def label(id):return n.locator('[data-poll-id='+id+']').get_by_text('回答期限：',exact=False)
 if BASE:
  expect(label('morning')).to_have_text('回答期限：2026年12月24日（日本時間） ／ 匿名')
  expect(label('all-day')).to_have_text('回答期限：2026年12月23日（日本時間） ／ 匿名')
  expect(label('fraction')).to_have_text('回答期限：2026年12月23日（日本時間） ／ 匿名')
  print('BASELINE exact morning cutoff missing, microsecond date incorrect',role,flush=True);p.close();return
 for id,value in [('all-day','2026年12月23日中'),('morning','2026年12月24日 09:00'),('evening','2026年12月24日 18:30'),('seconds','2026年12月24日 10:15:30'),('fraction','2026年12月24日 00:00:00.000001'),('year-end','2026年12月31日中')]:
  expect(label(id)).to_have_text('回答期限：'+value+'（日本時間） ／ 匿名')
  assert label(id).evaluate('e=>e.scrollWidth<=e.clientWidth+1')
 expect(n.locator('[data-poll-id=evening]').get_by_text('締め切りました',exact=True)).to_be_visible()
 expect(n.locator('[data-poll-id=evening]').get_by_role('button',name='回答を送信する')).to_have_count(0)
 expect(n.locator('[data-poll-id=morning]').get_by_role('button',name='回答を送信する')).to_be_enabled()
 expect(n.get_by_text('新しい投票を作る',exact=True)).to_have_count(1 if role=='coach' else 0)
 n.get_by_role('button',name='投票の状況を確認する' if role=='parent' else '投票を更新').click()
 expect(label('morning')).to_have_text('回答期限：2026年12月24日 09:00（日本時間） ／ 匿名')
 assert not a.posts and not a.closes and not a.creates and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close();print('PASS exact JST cutoff, midnight, offsets, seconds, fraction, year edge, roles',role,390 if large else 320,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for large in ((False,) if BASE else (False,True)):run(b,role,large)
