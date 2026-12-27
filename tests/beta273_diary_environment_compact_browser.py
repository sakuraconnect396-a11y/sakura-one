"""Intercepted synthetic diary: compact optional fields never hide invalid/entered data."""
import os
from playwright.sync_api import sync_playwright,expect
import beta181_diary_ack_browser as ack
from beta132_coach_diary_review_browser import Coach,mount as coach_mount,open_diary

def test_athlete(b):
 p,a,n,f=ack.mount(b)
 env=f.locator('.diary-env036');advanced=env.locator('.diary-environment-detail273');summary=advanced.locator('summary')
 expect(summary).to_contain_text('走路・気温・風など（任意）')
 expect(env.get_by_role('button',name='晴れ',exact=True)).to_be_visible()
 expect(env.get_by_label('実際の練習拠点')).to_be_visible()
 expect(env.get_by_label('気温（℃）')).to_be_hidden()
 p.set_viewport_size({'width':390,'height':844});p.evaluate("document.documentElement.style.fontSize='100%'")
 assert env.evaluate('x=>x.getBoundingClientRect().height')<300
 ack.training(f).fill('架空ジョグ');env.get_by_role('button',name='晴れ',exact=True).click()
 env.get_by_label('実際の練習拠点').select_option('place:トラック')
 summary.click()
 env.get_by_label('走路の種類').select_option('track')
 env.get_by_label('気温（℃）').fill('-2.5')
 env.get_by_label('湿度（％）').fill('0')
 env.get_by_label('風向き').select_option('NW')
 env.get_by_label('風速（m/s）').fill('151')
 expect(summary).to_contain_text('5項目入力済み')
 summary.click()
 # Invalid hidden control must reopen and block actual save.
 ack.save(f).click();expect(advanced).to_have_attribute('open','');assert not a.creates
 expect(env.get_by_label('風速（m/s）')).to_be_visible()
 env.get_by_label('風速（m/s）').fill('3.2')
 summary.click();expect(summary).to_contain_text('5項目入力済み')
 for w,scale in [(320,125),(390,200)]:
  p.set_viewport_size({'width':w,'height':844});p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  assert summary.evaluate('x=>x.getBoundingClientRect().height')>=44
  summary.click();expect(env.get_by_label('湿度（％）')).to_have_value('0');summary.click()
 a.mode='lost';a.read_mode='fail';ack.save(f).click()
 expect(ack.status(f)).to_contain_text('保存状況を確認できません')
 assert len(a.creates)==1
 wanted={'weather':'sunny','surface':'track','wind_direction':'NW','temperature':-2.5,'humidity':0,'wind_speed':3.2}
 assert a.creates[0]['p_environment']==wanted
 assert a.creates[0]['p_detail']=='【練習場所：トラック】\n架空ジョグ'
 expect(summary).to_contain_text('5項目入力済み')
 a.read_mode='normal';ack.receipt(f).click();expect(ack.retry(f)).to_be_visible()
 a.mode='success';ack.retry(f).click();expect(ack.status(f)).to_contain_text('保存しました')
 assert len(a.creates)==2 and a.creates[0]==a.creates[1]
 expect(summary).to_contain_text('（任意）')
 assert not advanced.evaluate('x=>x.open')
 # Existing historical edit shows saved values, including numeric zero, by default.
 row=a.history_rows[0];row['environment']=wanted
 n.get_by_role('button',name='日誌を再取得').click();card=n.locator('.family-diary-card-v1').first
 card.locator('.diary-sheet-toggle134').click()
 card.get_by_role('button',name='編集',exact=True).click();editor=card.locator('form.diary-history-edit-v1')
 old=editor.locator('.diary-environment-detail273')
 expect(old).to_have_attribute('open','')
 expect(editor.get_by_label('湿度（％）')).to_have_value('0')
 expect(editor.get_by_label('風速（m/s）')).to_have_value('3.2')
 old.locator('summary').click();expect(old.locator('summary')).to_contain_text('5項目入力済み')
 editor.get_by_role('button',name='変更を保存').click();assert len(a.edits)==1 and a.edits[0]['p_environment']==wanted
 ack.logout(p);print('PASS compact env, valid/invalid collapsed, exact lost-ACK retry, historic retained environment',flush=True)

def other_roles(b):
 p,a,n,f=ack.mount(b,'parent');expect(n.locator('.diary-environment-detail273')).to_have_count(0);expect(f).to_have_count(0);expect(n.locator('.family-diary-card-v1')).to_have_count(30);ack.logout(p)
 a=Coach();p=coach_mount(b,a);open_diary(p);d=p.locator('#diary39');d.get_by_label('日誌を確認する選手').select_option('a');expect(d.locator('.coach-diary-history-card-v1').first).to_be_visible()
 expect(p.locator('.diary-environment-detail273')).to_have_count(0)
 for w,scale in [(320,125),(390,200)]:
  p.set_viewport_size({'width':w,'height':844});p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS parent and coach review unchanged',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   test_athlete(b);other_roles(b)
