"""First-page scoped poll vote/cancel/close confirmation with active filter."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import parent_polls_beta89_browser as f
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(f.API):
 def __init__(self,role):
  super().__init__(role);self.poll_reads=[]
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/team_poll_list_052':
   self.poll_reads.append(r.request.post_data_json)
  return super().respond(r)
def mount(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API(role)
 p.set_default_timeout(10000)
 def intercept(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==f.base:
   path=ROOT/(u.path.lstrip('/') or 'index.html')
   if path.is_file() and path.parent==ROOT:return r.fulfill(path=path,content_type='text/javascript' if path.suffix in ('.js','.mjs') else None)
  r.abort()
 p.route('**/*',intercept);p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 p.on('dialog',lambda d:d.accept());p.goto(f.base);f.login(p);p.locator('#contactTab49').click()
 return p,a,p.locator('#teamPolls052')
def run(b,role,width,scale):
 p,a,n=mount(b,role,width,scale);cards=n.locator('[data-poll-id]')
 expect(cards).to_have_count(30);first=n.locator('[data-poll-id=p-065]');filter=n.get_by_label('表示する投票')
 refresh=n.get_by_role('button',name='投票の状況を確認する' if role=='parent' else '投票を更新')
 status=n.locator('p.contactStatus156').first
 def reads_one(before):
  expect(refresh).to_be_enabled();assert len(a.poll_reads)==before+1,a.poll_reads[before:]
  assert not a.poll_reads[-1].get('p_cursor') and a.poll_reads[-1]['p_team']=='fixture-team'
 def confirmed(hidden=True,close=False):
  expect(status).to_have_text('締切を確認しました。' if close else '回答を確認しました。')
  if hidden:expect(first).to_be_hidden();expect(filter).to_be_focused()
  else:expect(first).to_be_visible();expect(first.locator('h3')).to_be_focused()
 # Success from unanswered: row hides as intended, but confirmation is visible.
 filter.select_option('unanswered');first.get_by_text('土曜日',exact=True).click();a.mode='ok';before=len(a.poll_reads)
 first.get_by_role('button',name='回答を送信する',exact=True).click();expect(first).to_be_hidden();reads_one(before)
 if BASE:
  expect(status).to_have_text('');assert len(a.posts)==1
  print('BASELINE',role,width,scale,'hidden verified answer, empty status, 1 write/1 read',flush=True);p.close();return
 confirmed();filter.select_option('answered');expect(first.get_by_text('送信済みの回答：土曜日')).to_be_visible()
 # Cancellation from answered hides row and should be confirmed, too.
 before=len(a.poll_reads);first.get_by_role('button',name='回答を取り消す').click();expect(first).to_be_hidden();reads_one(before);confirmed()
 # Unknown acknowledgement: still visible/locked; mismatched readback never says confirmed.
 filter.select_option('unanswered');a.mode='unknown';first.get_by_text('日曜日',exact=True).click()
 send=first.get_by_role('button',name='回答を送信する',exact=True);send.click()
 expect(first.get_by_text('回答が反映されたか確認できません。',exact=False)).to_be_visible();expect(send).to_be_disabled()
 before=len(a.poll_reads);refresh.click();reads_one(before);expect(first).to_be_visible();expect(send).to_be_disabled()
 expect(status).to_contain_text('確認できていない操作があります。')
 a.choices[('fixture-team',65)]=[2];before=len(a.poll_reads);refresh.click();expect(first).to_be_hidden();reads_one(before);confirmed()
 # Same operation under all filter confirms and restores visible heading.
 filter.select_option('all');a.mode='ok';first.get_by_text('土曜日',exact=True).click()
 before=len(a.poll_reads);first.get_by_role('button',name='回答の変更を送信する').click();reads_one(before);confirmed(False)
 assert len(a.posts)==4
 if role=='coach':
  filter.select_option('open');a.close_mode='ok';before=len(a.poll_reads);first.get_by_role('button',name='投票を締め切る').click()
  expect(first).to_be_hidden();reads_one(before);confirmed(close=True);assert len(a.closes)==1
  filter.select_option('closed');expect(first.get_by_text('締め切りました')).to_be_visible()
 else:assert not a.closes
 # Scope rejection remains fail-closed, status cannot falsely confirm.
 a.bad_scope=True;refresh.click();expect(cards).to_have_count(0);expect(status).to_contain_text('投票を読み込めませんでした。')
 assert len(a.posts)==4 and not a.creates and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close()
 print('PASS',role,width,scale,'verified vote/cancel/change/close, failed read not confirmed, one fresh list per operation',flush=True)
if __name__=='__main__':
 with sync_playwright() as w:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');options={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(w,engine).launch(**options) as b:
   for role in ('parent','athlete','coach'):
    for width,scale in ((320,125),(390,200)):run(b,role,width,scale)
