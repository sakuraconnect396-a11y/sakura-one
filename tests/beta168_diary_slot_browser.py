"""Exact beta, synthetic Auth/REST: new time choice excludes other, old records are not rewritten."""
import os
from playwright.sync_api import sync_playwright,expect
from diary_history_v1_browser import mount
VALUES=['','early','morning','afternoon','evening','rest']
LABELS=['指定なし','朝練','午前練習','午後練習','夜練習','休養日']
def check_options(select,legacy=False):
 vals=select.locator('option').evaluate_all('xs=>xs.map(x=>x.value)')
 labels=select.locator('option').all_text_contents()
 if legacy:
  assert vals==VALUES[:-1]+['other','rest'],vals
  assert labels==LABELS[:-1]+['その他（過去の記録）','休養日'],labels
 else:
  assert vals==VALUES,vals
  assert labels==LABELS,labels
def athlete(b):
 p,a,n=mount(b,'athlete')
 new=n.locator('form.diary-form036:not(.diary-history-edit-v1)')
 slot=new.get_by_label('練習の時間帯');expect(slot).to_be_visible();check_options(slot)
 slot.select_option('rest');expect(slot).to_have_value('rest');slot.select_option('')
 a.history_rows[0]['session_kind']='other'
 n.get_by_role('button',name='日誌を再取得').click()
 first=n.locator('.family-diary-card-v1').first;expect(first).to_contain_text('その他')
 first.locator('.diary-sheet-toggle134').click();first.get_by_role('button',name='編集',exact=True).click()
 editor=first.locator('form.diary-history-edit-v1');old=editor.get_by_label('練習の時間帯')
 expect(old).to_have_value('other');check_options(old,True)
 editor.locator('textarea').first.fill('過去の時間帯を変えずに訂正')
 editor.get_by_role('button',name='変更を保存').click()
 expect(first).to_contain_text('過去の時間帯を変えずに訂正')
 assert len(a.edits)==1 and a.edits[0]['p_request_id']=='log-065' and a.edits[0]['p_session_kind']=='other',a.edits
 expect(first).to_contain_text('その他')
 second=n.locator('.family-diary-card-v1').nth(1);second.locator('.diary-sheet-toggle134').click();second.get_by_role('button',name='編集',exact=True).click()
 editor=second.locator('form.diary-history-edit-v1');check_options(editor.get_by_label('練習の時間帯'))
 editor.get_by_role('button',name='取消',exact=True).click()
 check_options(new.get_by_label('練習の時間帯'))
 p.locator('#scheduleTab49').click()
 cal=p.locator('#seasonSchedule037');cal.locator('[data-log-date="2026-12-11"]').click()
 cal.get_by_role('button',name='練習日誌を書く',exact=True).click()
 expect(cal.locator('[data-entry]')).to_be_visible()
 check_options(cal.get_by_label('練習の時間帯'))
 p.locator('#recordsTab49').click();expect(new).to_be_visible();check_options(new.get_by_label('練習の時間帯'))
 assert len(a.edits)==1 and not a.deletes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS athlete new and calendar time choices, legacy edit retains other, normal edit excludes other',flush=True)
def parent(b):
 p,a,n=mount(b,'parent');a.history_rows[0]['session_kind']='other'
 n.get_by_role('button',name='日誌を再取得').click()
 first=n.locator('.family-diary-card-v1').first;expect(first).to_contain_text('その他')
 expect(n.get_by_label('練習の時間帯')).to_have_count(0)
 expect(n.get_by_role('button',name='編集',exact=True)).to_have_count(0)
 assert not a.edits and not a.deletes;p.close();print('PASS parent historical Other label remains read-only',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   athlete(b);parent(b)
