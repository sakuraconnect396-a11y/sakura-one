"""Exact beta172 via synthetic authenticated login/REST, three roles and no live writes."""
import os,sys
from playwright.sync_api import sync_playwright,expect
from parent_polls_beta89_browser import mount
def test(b,role):
 p,a=mount(b,role);n=p.locator('#teamPolls052');cards=n.locator('article');visible=n.locator('article:not([hidden])')
 filter=n.get_by_label('表示する投票');status=n.locator('.pollFilter172 p');first=n.locator('[data-poll-id=p-065]')
 refresh=n.get_by_role('button',name='投票の状況を確認する' if role=='parent' else '投票を更新')
 more=n.get_by_role('button',name='続きの投票を表示')
 expect(cards).to_have_count(30);expect(filter).to_have_value('all');expect(visible).to_have_count(30)
 expect(status).to_contain_text('未回答 28件・回答済み 0件・締切済み 2件')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 if role=='coach':
  expect(filter.locator('option[value=open]')).to_have_count(1);filter.select_option('open');expect(visible).to_have_count(28);expect(n.get_by_text('新しい投票を作る',exact=True)).to_be_visible()
 else:
  expect(filter.locator('option[value=open]')).to_have_count(0);expect(n.get_by_text('新しい投票を作る',exact=True)).to_have_count(0)
 filter.select_option('closed');expect(visible).to_have_count(2);expect(status).to_contain_text('30件のうち 2件');expect(more).to_be_visible()
 assert n.locator('article:not([hidden])').evaluate_all("n=>n.every(x=>x.dataset.pollState172==='closed')")
 more.press('Enter');expect(cards).to_have_count(60);expect(visible).to_have_count(2);expect(more).to_be_focused();more.press('Enter');expect(cards).to_have_count(65);expect(visible).to_have_count(2);expect(filter).to_be_focused()
 expect(status).to_contain_text('65件のうち 2件')
 filter.select_option('unanswered');expect(visible).to_have_count(63);expect(first).to_be_visible();first.get_by_text('土曜日',exact=True).click()
 expect(first.get_by_text('この選択はまだ送信されていません。')).to_be_visible()
 filter.select_option('closed');expect(visible).to_have_count(3);expect(first).to_be_visible();expect(status).to_contain_text('確認待ち・入力中 1件も表示')
 send=first.get_by_role('button',name='回答を送信する',exact=True);send.click();expect(send).to_be_disabled();expect(first.get_by_text('回答が反映されたか確認できません。',exact=False)).to_be_visible()
 assert len(a.posts)==1
 refresh.click();expect(cards).to_have_count(30);expect(first).to_be_visible();expect(send).to_be_disabled();assert len(a.posts)==1
 a.choices[('fixture-team',65)]=[1];refresh.click();expect(first).to_be_hidden();expect(visible).to_have_count(2)
 filter.select_option('answered');expect(visible).to_have_count(1);expect(first.get_by_text('送信済みの回答：土曜日')).to_be_visible();expect(first.get_by_role('button',name='回答の変更を送信する')).to_be_enabled()
 filter.select_option('all');expect(visible).to_have_count(30);expect(status).to_contain_text('回答済み 1件')
 # Fail-closed scope mismatch clears all visible rows and counts.
 a.bad_scope=True;refresh.click();expect(cards).to_have_count(0);expect(status).to_have_text('');refresh.click();expect(cards).to_have_count(30)
 p.locator('#recordsTab49').click();expect(cards).to_have_count(0);p.locator('#contactTab49').click();expect(cards).to_have_count(30);expect(filter).to_have_value('all')
 assert len(a.posts)==1 and not a.closes and not a.creates
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close();print('PASS',role,'loaded counts, unanswered/answered/closed, draft/unknown write preserved, page focus, scope fail closed, logout, 320px125%',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ['coach','athlete','parent']:test(b,role)
