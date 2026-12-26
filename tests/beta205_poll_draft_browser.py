"""Poll choices are kept locally in-session without submitting them (fictional Auth/REST)."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import parent_polls_beta89_browser as suite
ROOT=Path(sys.argv[1]).resolve()
CANDIDATE=(ROOT/'team-notes-205.js').exists()
class API(suite.API):
 def __init__(self,role):
  super().__init__(role);self.change_options=False;self.held_list=None;self.hold_list=False
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/team_poll_list_052' and (self.change_options or self.hold_list):
   d=r.request.post_data_json;team=d['p_team'];assert team=='fixture-team'
   rows=[dict(id='p-065',title='架空投票 65',deadline='2026-12-23T15:00:00Z',createdAt='2026-12-18T01:05:00.000003Z',closed=False,multiple=True,myChoices=[],options=['別の選択肢','日曜日','新しい選択肢'] if self.change_options else ['土曜日','日曜日','長い選択肢'+'LongText'*30],totals=None)]
   if self.hold_list:self.hold_list=False;self.held_list=(r,rows);return
   return r.fulfill(json=rows)
  return super().respond(r)
suite.API=API
def run(b,role):
 p,a=suite.mount(b,role);n=p.locator('#teamPolls052');first=n.locator('[data-poll-id=p-065]');cards=n.locator('article')
 refresh=n.get_by_role('button',name='投票の状況を確認する' if role=='parent' else '投票を更新')
 select=p.locator('#teamNotes052 select').first
 saturday=lambda:first.get_by_role('checkbox',name='土曜日',exact=True)
 sunday=lambda:first.get_by_role('checkbox',name='日曜日',exact=True)
 expect(cards).to_have_count(30);saturday().check();expect(first.get_by_text('この選択はまだ送信されていません。')).to_be_visible()
 refresh.click();expect(cards).to_have_count(30)
 if not CANDIDATE:
  expect(saturday()).not_to_be_checked();assert not a.posts;p.close();print('BASELINE unsent choice lost on refresh',role,flush=True);return
 expect(saturday()).to_be_checked();expect(first.get_by_text('この選択はまだ送信されていません。')).to_be_visible()
 # A draft on a later page remains discoverable after refreshing the first page.
 more=n.get_by_role('button',name='続きの投票を表示');more.click();expect(cards).to_have_count(60)
 older=n.locator('[data-poll-id=p-035]');older.get_by_role('radio',name='日曜日',exact=True).check()
 refresh.click();expect(cards).to_have_count(30);expect(n.get_by_text('以前の投票に未送信の回答が1件あります。',exact=False)).to_be_visible()
 more.click();expect(older.get_by_role('radio',name='日曜日',exact=True)).to_be_checked()
 expect(n.get_by_text('以前の投票に未送信の回答が1件あります。',exact=False)).to_have_count(0)
 # Recover a transient read failure without submitting.
 a.read_fail=503;refresh.click();expect(cards).to_have_count(0)
 refresh.click();expect(saturday()).to_be_checked()
 p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(saturday()).to_be_checked()
 # Same poll ID in another team never borrows the previous draft.
 other=[t for t in a.athletes if t!='fixture-team'][0]
 select.select_option(other);expect(cards).to_have_count(1);expect(saturday()).not_to_be_checked();sunday().check()
 select.select_option('fixture-team');expect(saturday()).to_be_checked();expect(sunday()).not_to_be_checked()
 select.select_option(other);expect(sunday()).to_be_checked();expect(saturday()).not_to_be_checked()
 select.select_option('fixture-team');expect(saturday()).to_be_checked()
 # Changed server answer is not silently replaced by the cached choice.
 a.choices[('fixture-team',65)]=[2];refresh.click();expect(saturday()).not_to_be_checked();expect(sunday()).to_be_checked();expect(first.locator('[data-poll-draft-notice205]')).to_contain_text('最新の回答')
 # Exact prompt/options change prevents restoring a stale index.
 saturday().check();a.change_options=True;refresh.click();expect(first.get_by_role('checkbox',name='別の選択肢')).not_to_be_checked();expect(first.locator('[data-poll-draft-notice205]')).to_contain_text('投票の内容')
 a.change_options=False;a.choices[('fixture-team',65)]=[];refresh.click();expect(saturday()).not_to_be_checked()
 # Closed poll discards its unsent choice.
 saturday().check();a.closed=True;refresh.click();expect(first.get_by_text('締め切りました')).to_be_visible();expect(first.locator('[data-poll-draft-notice205]')).to_contain_text('締切')
 a.closed=False;refresh.click();expect(saturday()).not_to_be_checked()
 # Access rejection clears current team's private choices (other team isolated).
 saturday().check();a.read_fail=403;refresh.click();expect(cards).to_have_count(0)
 refresh.click();expect(saturday()).not_to_be_checked()
 select.select_option(other);expect(sunday()).to_be_checked();select.select_option('fixture-team')
 # Unknown write keeps the existing lock and does not trigger a retry.
 saturday().check();first.get_by_role('button',name='回答を送信する').click()
 expect(first.get_by_role('button',name='回答を送信する')).to_be_disabled();assert len(a.posts)==1
 expect(first.get_by_text('この選択はまだ送信されていません。')).to_have_count(0)
 refresh.click();expect(first.get_by_role('button',name='回答を送信する')).to_be_disabled();assert len(a.posts)==1
 a.choices[('fixture-team',65)]=[1];refresh.click();expect(first.get_by_text('送信済みの回答：土曜日')).to_be_visible()
 # Logout clears draft (even delayed read from prior session).
 sunday().check();a.hold_list=True;refresh.click()
 for _ in range(50):
  if a.held_list:break
  p.wait_for_timeout(50)
 assert a.held_list
 r,rows=a.held_list;p.locator('#logout20').click();r.fulfill(json=rows);expect(cards).to_have_count(0)
 suite.login(p);p.locator('#contactTab49').click();expect(saturday()).to_be_checked();expect(sunday()).not_to_be_checked()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert len(a.posts)==1;p.close();print('PASS unsent refresh/error/tab/team, changed vote/options/close, denied, pending and logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('athlete','parent','coach'):run(b,role)
