"""Closed polls with an uncertain vote: fictional Auth/REST only; no real writes."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import parent_polls_beta89_browser as suite
candidate=(Path(sys.argv[1])/'team-notes-221.js').exists()
def run(b,role):
 p,a=suite.mount(b,role);n=p.locator('#teamPolls052');first=n.locator('[data-poll-id=p-065]')
 refresh=n.get_by_role('button',name='投票の状況を確認する' if role=='parent' else '投票を更新')
 send=first.get_by_role('button',name='回答を送信する',exact=True)
 expect(n.locator('article')).to_have_count(30);first.get_by_role('checkbox',name='土曜日',exact=True).check();send.click();expect(send).to_be_disabled()
 expect(first.locator('[data-poll-pending]')).to_contain_text('回答が反映されたか確認できません')
 a.closed=True;refresh.click();expect(first.get_by_text('締め切りました')).to_be_visible();expect(send).to_have_count(0)
 if not candidate:
  expect(first.locator('[data-poll-pending]')).to_contain_text('一覧を更新して確認してください')
  refresh.click();expect(first.locator('[data-poll-pending]')).to_contain_text('一覧を更新して確認してください')
  assert len(a.posts)==1;p.close();print('BASELINE closed poll still demands repeated refresh',role,flush=True);return
 expect(first.get_by_text('現在の回答：未回答',exact=True)).to_be_visible()
 expect(first.locator('[data-poll-pending]')).to_contain_text('締切済み')
 forget=first.get_by_role('button',name='確認を終了する',exact=True);expect(forget).to_be_enabled()
 # A different team with the same ID cannot dismiss the pending receipt.
 other=[x for x in a.athletes if x!='fixture-team'][0];sel=p.locator('#teamNotes052 select').first
 sel.select_option(other);expect(n.locator('article')).to_have_count(1);expect(forget).to_have_count(0)
 sel.select_option('fixture-team');expect(forget).to_be_enabled()
 a.read_fail=503;refresh.click();expect(n.locator('article')).to_have_count(0);expect(forget).to_have_count(0)
 refresh.click();expect(forget).to_be_enabled()
 # Another current answer is presented as current, not a fabricated successful receipt.
 a.choices[('fixture-team',65)]=[2];refresh.click();expect(first.get_by_text('送信済みの回答：日曜日')).to_be_visible()
 expect(first.locator('[data-poll-pending]')).to_contain_text('以前の送信結果は確定できません')
 p.once('dialog',lambda d:d.dismiss());forget.click();expect(forget).to_be_enabled()
 p.once('dialog',lambda d:d.accept());forget.click();expect(forget).to_have_count(0)
 expect(first.locator('[data-poll-pending]')).to_have_text('')
 expect(n.get_by_text('確認できていない操作があります。',exact=False)).to_have_count(0)
 refresh.click();expect(forget).to_have_count(0);expect(first.get_by_text('送信済みの回答：日曜日')).to_be_visible()
 assert len(a.posts)==1 and not a.closes and not a.creates
 p.locator('#logout20').click();expect(n.locator('article')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS closed receipt current answer, explicit local dismissal, other team/error/cancel/refresh/logout, no resend',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('athlete','parent','coach'):run(b,role)
