"""An older displayed poll stays visible and verifies without re-sending."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import parent_polls_beta89_browser as fixture
Base=fixture.API
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.list_reads=[];self.old_mode='ok';self.fail_cursor=False;self.old_posts=[]
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/team_poll_list_052':
   d=r.request.post_data_json;self.list_reads.append(d.get('p_cursor'))
   if self.fail_cursor and d.get('p_cursor'):
    self.fail_cursor=False;return r.fulfill(status=503,json={})
  if u.path=='/rest/v1/rpc/team_poll_vote_052':
   d=r.request.post_data_json
   if d['p_poll'] in ('p-005','p-004','p-003','p-002'):
    assert d['p_team']=='fixture-team' and self.role in ('parent','athlete','coach')
    self.old_posts.append(d)
    self.choices[(d['p_team'],int(d['p_poll'][2:]))]=d['p_choices']
    return r.fulfill(status=503,json={}) if self.old_mode=='unknown' else r.fulfill(json=True)
  return super().respond(r)
fixture.API=API
candidate=any(f'team-notes-{v}.js' in (Path(sys.argv[1])/'index.html').read_text() for v in (238,239))
def test(b,role):
 p,a=fixture.mount(b,role);n=p.locator('#teamPolls052');cards=n.locator('article')
 more=n.get_by_role('button',name='続きの投票を表示')
 refresh=n.get_by_role('button',name='投票の状況を確認する' if role=='parent' else '投票を更新')
 expect(cards).to_have_count(30);more.click();expect(cards).to_have_count(60);more.click();expect(cards).to_have_count(65)
 first=n.locator('[data-poll-id=p-005]')
 first.get_by_text('土曜日',exact=True).click();reads=len(a.list_reads)
 first.get_by_role('button',name='回答を送信する',exact=True).click()
 if not candidate:
  expect(cards).to_have_count(30);expect(first).to_have_count(0);assert len(a.old_posts)==1
  expect(n.get_by_text('確認できていない操作があります。',exact=False)).to_be_visible()
  p.close();print('BASELINE confirmed older poll disappears after successful vote',role,flush=True);return
 expect(first.get_by_text('送信済みの回答：土曜日')).to_be_visible()
 expect(first.get_by_role('button',name='回答の変更を送信する')).to_be_enabled()
 expect(first.locator('h3')).to_be_focused();expect(cards).to_have_count(65)
 expect(n.get_by_text('回答を確認しました。',exact=True)).to_be_visible()
 assert a.list_reads[reads:]==[None,'p-036','p-006'],a.list_reads[reads:]
 assert len(a.old_posts)==1
 # Lost acknowledgement: user explicitly re-reads the same older target.
 second=n.locator('[data-poll-id=p-004]');a.old_mode='unknown'
 second.get_by_text('日曜日',exact=True).click();second.get_by_role('button',name='回答を送信する',exact=True).click()
 expect(second.get_by_text('回答が反映されたか確認できません。',exact=False)).to_be_visible()
 expect(second.get_by_role('button',name='回答を送信する',exact=True)).to_be_disabled()
 reads=len(a.list_reads);refresh.click();expect(second.get_by_text('送信済みの回答：日曜日')).to_be_visible()
 expect(second.locator('h3')).to_be_focused();assert a.list_reads[reads:]==[None,'p-036','p-006']
 assert len(a.old_posts)==2
 # Continuation failure clears displayed content and never replays a vote.
 third=n.locator('[data-poll-id=p-003]');a.old_mode='ok';a.fail_cursor=True
 third.get_by_text('土曜日',exact=True).click();third.get_by_role('button',name='回答を送信する',exact=True).click()
 expect(cards).to_have_count(0);expect(n.get_by_text('投票を読み込めませんでした。',exact=False)).to_be_visible()
 assert len(a.old_posts)==3
 refresh.click();expect(cards).to_have_count(30);more.click();expect(cards).to_have_count(60);more.click()
 expect(third.get_by_text('送信済みの回答：土曜日')).to_be_visible();assert len(a.old_posts)==3
 # With unanswered-only display, the now-answered older row is hidden
 # intentionally, but its readback is clearly reported and focus returns to filter.
 filter=n.get_by_label('表示する投票');filter.select_option('unanswered')
 fourth=n.locator('[data-poll-id=p-002]');fourth.get_by_text('土曜日',exact=True).click()
 fourth.get_by_role('button',name='回答を送信する',exact=True).click()
 expect(n.get_by_text('回答を確認しました。',exact=True)).to_be_visible()
 expect(fourth).to_be_hidden();expect(filter).to_be_focused()
 filter.select_option('answered');expect(fourth.get_by_text('送信済みの回答：土曜日')).to_be_visible()
 assert len(a.old_posts)==4
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(cards).to_have_count(0)
 assert not a.posts and not a.creates and not a.closes
 p.close();print('PASS older verified vote and lost ACK, bounded scoped page read, failed continuation clears, no resend/logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('parent','athlete','coach'):test(b,role)
