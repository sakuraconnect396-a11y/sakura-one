"""Exact public beta roles, intercepted synthetic Auth/REST; no live requests."""
import os,sys
from playwright.sync_api import sync_playwright,expect
import parent_reflections_beta91_browser as family
import reflection_history_beta98_browser as history
baseline='--baseline' in sys.argv

def parent(b):
 p,a,n,picker=family.mount(b);n.get_by_role('button',name='一覧を読み直す').click()
 title=n.locator(':scope > summary');guide='お子さんが提出し、保護者への共有を許可した振り返りだけを読めます。保護者の記入・提出は不要です。メモや下書きは表示されません。'
 expect(title).to_have_text('共有された振り返り' if baseline else 'お子さんが共有した振り返り')
 if not baseline:expect(n.get_by_text(guide,exact=True)).to_be_visible()
 a.body_mode='ok';n.get_by_text('月間：2009年1月',exact=True).click();expect(n.get_by_text('架空の記録 a 2009-01',exact=False)).to_be_visible()
 a.sibling_shared=False;picker.select_option('sibling');n.locator(':scope > summary').click()
 expect(n.get_by_text('お子さんから共有された振り返りはまだありません。')).to_be_visible();expect(n.locator('[data-history-id]')).to_have_count(0);expect(n.locator('article,textarea,input')).to_have_count(0)
 expect(n.get_by_text('架空の記録 a',exact=False)).to_have_count(0);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close()
 print('PASS guardian view-only, non-shared sibling empty, previous body removed')

def coach(b):
 p,a,n=history.mount(b,'coach');month=n.get_by_text('月間：2020年2月',exact=True);month.click()
 field=n.get_by_label('コーチコメント',exact=True);field.fill('未送信の架空コメント');before=a.list_reads;refresh=n.get_by_role('button',name='履歴を読み直す')
 dialogs=[]
 def cancel(d):dialogs.append(d.message);d.dismiss()
 p.on('dialog',cancel);refresh.click()
 if baseline:
  expect(field).to_have_count(0);assert a.list_reads>before and not dialogs
  print('BASELINE: refresh silently discards unsent coach comment')
 else:
  assert len(dialogs)==1;expect(field).to_have_value('未送信の架空コメント');assert a.list_reads==before and not a.writes
  p.remove_listener('dialog',cancel);p.once('dialog',lambda d:d.accept());refresh.click();expect(field).to_have_count(0);assert not a.writes
  month.click();expect(field).to_have_value('');print('PASS coach cancel preserves unsent comment, accept refresh no submit')
 p.close()

def athlete(b):
 p,a,n=history.mount(b,'athlete');expect(n.locator(':scope > summary')).to_have_text('振り返り');expect(n.get_by_text('提出済みの振り返りと保存済みメモを確認できます。')).to_be_visible();n.get_by_role('button',name='履歴を読み直す').click();expect(n.locator('[data-history-id]')).to_have_count(30);assert not a.writes;p.close();print('PASS athlete history unchanged')
if __name__=="__main__":
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:parent(b);coach(b);athlete(b)
