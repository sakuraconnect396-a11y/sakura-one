"""Past rest day editor; intercept every request, never contact live Auth/DB."""
import os,sys
from playwright.sync_api import sync_playwright,expect
import diary_history_v1_browser as member
from urllib.parse import urlsplit,parse_qs
class API(member.API):
 metrics_fail=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_metric_definitions' and 'event_scope' in q.get('select',[''])[0]:
   if self.metrics_fail:return r.fulfill(status=503,json={})
   return r.fulfill(json=[dict(id='duration',label='練習時間',unit='分',event_scope=[])])
  return super().respond(r)
member.API=API
def test(b):
 p,a,n=member.mount(b,'athlete')
 card=n.locator('.family-diary-card-v1').first
 card.locator('.diary-sheet-toggle134').click()
 card.get_by_role('button',name='編集',exact=True).click()
 form=card.locator('form.diary-history-edit-v1')
 save=form.get_by_role('button',name='変更を保存')
 expect(save).to_be_enabled()
 slot=form.get_by_label('練習の時間帯')
 kind=form.get_by_label('練習種別（任意）')
 detail=form.get_by_label('練習内容',exact=True)
 distance=form.get_by_label('実走距離（km）')
 intensity=form.locator('fieldset').filter(has_text='練習強度（任意）').get_by_role('button',name='5',exact=True)
 slot.select_option('rest');distance.fill('4')
 if '--baseline' in sys.argv:
  save.click()
  expect(form).to_have_count(0)
  assert len(a.edits)==1 and a.edits[0]['p_session_kind']=='rest' and a.edits[0]['p_scores']['distance_km']==4 and 'ジョグ' in a.edits[0]['p_detail']
  print('BASELINE: previous diary edit sends conflicting rest + jog + nonzero distance')
 else:
  save.click()
  expect(form.locator('p[role=status]')).to_contain_text('休養日は')
  assert not a.edits
  expect(distance).to_have_value('4');expect(kind).to_have_value('ジョグ')
  slot.select_option('morning');assert detail.evaluate('e=>e.required')
  slot.select_option('rest');assert not detail.evaluate('e=>e.required')
  kind.select_option('');distance.fill('');intensity.click();detail.fill('')
  save.click();expect(form).to_have_count(0)
  assert len(a.edits)==1 and a.edits[0]['p_request_id']=='log-065' and a.edits[0]['p_edit']
  assert a.edits[0]['p_session_kind']=='rest' and a.edits[0]['p_duration']==0 and a.edits[0]['p_scores']['distance_km'] is None and a.edits[0]['p_scores']['intensity'] is None
  assert a.edits[0]['p_detail'].startswith('【練習種別：休養】\n休養日')
  # A failed metric fetch must not silently turn an old nonzero duration into zero.
  card=n.locator('.family-diary-card-v1').nth(2);a.metrics_fail=True
  card.locator('.diary-sheet-toggle134').click();card.get_by_role('button',name='編集',exact=True).click()
  form=card.locator('form.diary-history-edit-v1');save=form.get_by_role('button',name='変更を保存')
  expect(form.get_by_role('button',name='追加項目を再取得')).to_be_visible();expect(save).to_be_enabled()
  form.get_by_label('練習の時間帯').select_option('rest');form.get_by_label('練習種別（任意）').select_option('')
  form.get_by_label('実走距離（km）').fill('');form.locator('fieldset').filter(has_text='練習強度（任意）').get_by_role('button',name='5',exact=True).click()
  save.click();expect(form.locator('p[role=status]')).to_contain_text('元の練習時間を編集できません');assert len(a.edits)==1
  a.metrics_fail=False;form.get_by_role('button',name='追加項目を再取得').click();expect(save).to_be_enabled()
  m=form.get_by_label('練習時間（分）');expect(m).to_have_value('30')
  save.click();expect(form.locator('p[role=status]')).to_contain_text('休養日は');assert len(a.edits)==1
  form.get_by_role('button',name='取消',exact=True).click();expect(form).to_have_count(0);assert len(a.edits)==1
  print('PASS: conflicting old diary edit rejected; blank rest safely saved; original ID retained; unavailable old duration preserved and cancellation safe')
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:test(b)
