"""Fictional history weather is not silently retained with no selected option."""
import os,sys
from playwright.sync_api import sync_playwright,expect
import beta181_diary_ack_browser as ack
from beta132_coach_diary_review_browser import Coach,mount as coach_mount,open_diary

baseline='--baseline' in sys.argv
def athlete(b):
 p,a,n,f=ack.mount(b)
 expect(f.locator('.diary-weather036 button')).to_have_count(4)
 a.history_rows[0]['environment']={'weather':'other','humidity':0}
 n.get_by_role('button',name='日誌を再取得').click()
 card=n.locator('.family-diary-card-v1').first
 card.locator('.diary-sheet-toggle134').click()
 card.get_by_text('強度・練習環境など',exact=True).click()
 expect(card.get_by_text('その他 ／ 湿度 0 ％',exact=True)).to_be_visible()
 card.get_by_role('button',name='編集',exact=True).click()
 editor=card.locator('form.diary-history-edit-v1')
 weather=editor.get_by_role('group',name='天気')
 other=weather.get_by_role('button',name='その他',exact=True)
 if baseline:
  expect(other).to_have_count(0)
  expect(weather.locator('[aria-pressed=true]')).to_have_count(0)
  editor.get_by_role('button',name='変更を保存').click()
  assert a.edits[0]['p_environment']=={'weather':'other','humidity':0}
  print('BASELINE existing nonempty weather retained invisibly; no selected control',flush=True)
 else:
  expect(other).to_have_attribute('aria-pressed','true')
  for w,scale in [(320,125),(390,200)]:
   p.set_viewport_size({'width':w,'height':844})
   p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   assert other.evaluate('x=>x.getBoundingClientRect().height')>=44
   assert other.evaluate('x=>x.scrollWidth<=x.clientWidth+1')
   assert weather.locator('button').evaluate_all('''buttons=>buttons.every(b=>{
    const node=[...b.childNodes].find(n=>n.nodeType===3);const r=document.createRange();r.selectNodeContents(node);
    return r.getClientRects().length===1;
   })''')
  weather.evaluate("x=>x.scrollIntoView({block:'center'})")
  p.wait_for_timeout(200)
  weather.screenshot(path='/tmp/ux362-'+os.environ.get('SAKURA_TEST_ENGINE','chromium')+'.png')
  other.click();expect(other).to_have_attribute('aria-pressed','false')
  assert len(a.edits)==0
  editor.get_by_role('button',name='変更を保存').click()
  expect(editor).to_have_count(0)
  assert len(a.edits)==1 and a.edits[0]['p_environment']=={'humidity':0}
  # A second explicit edit can choose a known condition instead, while
  # leaving the other optional field exactly as it was.
  card=n.locator('.family-diary-card-v1').first
  card.locator('.diary-sheet-toggle134').click()
  card.get_by_role('button',name='編集',exact=True).click()
  editor=card.locator('form.diary-history-edit-v1')
  weather=editor.get_by_role('group',name='天気')
  weather.get_by_role('button',name='晴れ',exact=True).click()
  expect(weather.get_by_role('button',name='その他',exact=True)).to_have_attribute('aria-pressed','false')
  editor.get_by_role('button',name='変更を保存').click()
  assert len(a.edits)==2 and a.edits[1]['p_environment']=={'weather':'sunny','humidity':0}
  print('PASS visible legacy other selection, clear and replace, humidity0 retained, 4-choice new diary, 2 widths, writes only on save',flush=True)
 ack.logout(p)

def other_roles(b):
 p,a,n,f=ack.mount(b,'parent')
 a.history_rows[0]['environment']={'weather':'other','humidity':0}
 n.get_by_role('button',name='日誌を再取得').click()
 card=n.locator('.family-diary-card-v1').first
 card.locator('.diary-sheet-toggle134').click();card.get_by_text('強度・練習環境など',exact=True).click()
 expect(card.get_by_text('その他 ／ 湿度 0 ％',exact=True)).to_be_visible()
 expect(n.locator('.diary-weather036')).to_have_count(0)
 assert not a.edits and not a.creates;ack.logout(p)
 a=Coach();p=coach_mount(b,a);open_diary(p)
 d=p.locator('#diary39');d.get_by_label('日誌を確認する選手').select_option('a')
 expect(d.locator('.coach-diary-history-card-v1').first).to_be_visible()
 expect(d.locator('.diary-weather036')).to_have_count(0)
 assert not a.posts;p.locator('#logout20').click();p.close()
 print('PASS parent saved weather read-only; coach review unchanged; logout',flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   athlete(b);other_roles(b)
