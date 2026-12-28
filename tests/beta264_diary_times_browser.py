"""Optional lap-time note persists through the existing atomic diary save."""
import os,sys
from playwright.sync_api import sync_playwright,expect
import beta181_diary_ack_browser as ack
from diary_calendar_browser import DiaryCalendarAPI,fixture
from pathlib import Path
ROOT=Path(sys.argv[1])
DIV='\n\n【練習タイム】\n'
FEEL='\n\n【選手の感想】\n'
def test_new(b):
 p,a,n,f=ack.mount(b);timing=f.get_by_label('タイム',exact=True)
 expect(timing).to_be_visible();expect(timing).to_have_value('')
 if os.environ.get('SAKURA_TIME_SHOT'):
  timing.evaluate("x=>x.scrollIntoView({block:'center'})");p.screenshot(path=os.environ['SAKURA_TIME_SHOT'])
 ack.training(f).fill('1000m×3');timing.fill('3:20、3:18、3:15');f.get_by_label('練習の感想',exact=True).fill('余裕があった')
 # Unknown result: retain timing and original payload; do not duplicate.
 a.mode='lost';a.read_mode='fail';ack.save(f).click();expect(ack.status(f)).to_contain_text('保存状況を確認できません')
 assert len(a.creates)==1 and a.creates[0]['p_detail']=='1000m×3'+DIV+'3:20、3:18、3:15'+FEEL+'余裕があった'
 expect(timing).to_have_value('3:20、3:18、3:15')
 a.read_mode='normal';ack.receipt(f).click();expect(ack.retry(f)).to_be_visible()
 a.mode='success';ack.retry(f).click();expect(ack.status(f)).to_contain_text('保存しました');expect(timing).to_have_value('')
 assert len(a.creates)==2 and a.creates[0]==a.creates[1]
 # Optional field can be empty; old save format is unchanged.
 ack.training(f).fill('ジョグ');ack.save(f).click()
 for _ in range(100):
  if len(a.creates)==3:break
  p.wait_for_timeout(30)
 assert len(a.creates)==3 and a.creates[-1]['p_detail']=='ジョグ'
 expect(ack.status(f)).to_contain_text('保存しました')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS new optional timing, exact payload and lost-ACK same id, clear and empty fallback',flush=True)
def test_history(b,role):
 p,a,n,f=ack.mount(b,role);cards=n.locator('.family-diary-card-v1');expect(cards).to_have_count(30)
 row=a.history_rows[0];row['detail']='【練習種別：ジョグ】\n1000m×3'+DIV+'3:20、3:18'+FEEL+'架空感想';row['times']='旧タイム 3:30'
 n.get_by_role('button',name='日誌を再取得').click();expect(cards.first).to_contain_text('3:20、3:18')
 cards.first.locator('.diary-sheet-toggle134').click();expect(cards.first.locator('.diary-times264')).to_contain_text('旧タイム 3:30');expect(cards.first.locator('.diary-times264')).to_contain_text('3:20、3:18')
 expect(cards.first.locator('.family-diary-text-v1')).to_contain_text('1000m×3');expect(cards.first.locator('.family-diary-text-v1')).not_to_contain_text('3:20')
 expect(cards.first.locator('.diary-feeling115')).to_contain_text('架空感想')
 if role=='athlete':
  cards.first.get_by_role('button',name='編集',exact=True).click();edit=cards.first.locator('form.diary-history-edit-v1')
  expect(edit.get_by_label('タイム',exact=True)).to_have_value('3:20、3:18');expect(edit.get_by_label('練習内容',exact=True)).to_have_value('1000m×3')
  expect(edit.get_by_text('以前のタイム（保持）：旧タイム 3:30')).to_be_visible()
  edit.get_by_label('タイム',exact=True).fill('3:19、3:17');edit.get_by_role('button',name='変更を保存').click()
  expect(cards.first).to_contain_text('3:19、3:17');assert len(a.edits)==1 and DIV+'3:19、3:17'+FEEL in a.edits[0]['p_detail'];assert row['times']=='旧タイム 3:30'
 else:expect(cards.first.get_by_role('button',name='編集',exact=True)).to_have_count(0);assert not a.edits
 p.close();print('PASS history time display, original column preserved, edit only own, parent read only',role,flush=True)
def test_coach(b):
 from beta132_coach_diary_review_browser import Coach,mount,open_diary
 a=Coach();row=a.rows_history[0];row['detail']='1000m×3'+DIV+'新タイム 3:20'+FEEL+'架空感想';row['times']='旧タイム 3:30'
 p=mount(b,a);open_diary(p);d=p.locator('#diary39');d.get_by_label('日誌を確認する選手').select_option('a');card=d.locator('.coach-diary-history-card-v1').first
 expect(card).to_contain_text('新タイム 3:20');card.locator(':scope > summary').click();expect(card).to_contain_text('旧タイム 3:30')
 card.get_by_role('button',name='記録を修正').click();form=card.locator('form[data-coach-correction-v1]')
 expect(form.get_by_label('タイム',exact=True)).to_have_value('新タイム 3:20');expect(form.get_by_label('以前のタイム',exact=True)).to_have_value('旧タイム 3:30')
 expect(form.get_by_label('練習内容')).to_have_value('1000m×3'+FEEL+'架空感想')
 form.get_by_label('タイム',exact=True).fill('修正タイム 3:19');a.fail_write=False
 form.get_by_role('button',name='修正を保存').click();expect(card).to_contain_text('修正タイム 3:19')
 assert len(a.posts)==1 and a.posts[0]['p_detail']=='1000m×3'+DIV+'修正タイム 3:19'+FEEL+'架空感想' and a.posts[0]['p_times']=='旧タイム 3:30'
 p.close();print('PASS coach correction separates timing, retains legacy and feeling, exact original CAS',flush=True)
def test_calendar(b):
 class API(DiaryCalendarAPI):
  def respond(self,r):
   from urllib.parse import urlsplit,parse_qs
   u=urlsplit(r.request.url);q=parse_qs(u.query)
   if u.path=='/rest/v1/training_logs' and q.get('select',[''])[0].startswith('id,athlete_id,log_date,detail,session_kind'):
    detailed='distance_km' in q['select'][0]
    row=dict(id='jog',athlete_id='a',log_date='2026-12-11',detail='【練習種別：ジョグ】\n1000m×3'+DIV+'3:20、3:18'+FEEL+'架空感想',session_kind='morning')
    if detailed:row.update(distance_km=3,times='旧タイム 3:30')
    return r.fulfill(json=[row])
   return super().respond(r)
 for role in ('coach','athlete','parent'):
  p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API(role);a.parent_shared=True
  p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
  cal=fixture(p,a,ROOT,True)
  if role=='coach':cal.get_by_label('選手の表示').select_option('a')
  listing=cal.get_by_role('region',name='月の日別練習日誌');entry=listing.locator('[data-diary-calendar-entry="jog"]')
  expect(entry).to_contain_text('3:20、3:18');entry.locator('summary').click();expect(entry).to_contain_text('架空感想');expect(entry).to_contain_text('3:20、3:18')
  expect(entry.locator('p').first).to_have_text('1000m×3')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  p.close()
 print('PASS calendar details and compact time all roles',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   test_new(b)
   for role in ('athlete','parent'):test_history(b,role)
   test_coach(b)
   test_calendar(b)
