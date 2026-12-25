"""Synthetic REST only, new and historical diary fields on metadata failure."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import diary_history_v1_browser as member
base=member.API
class API(base):
 def __init__(self,role):
  super().__init__(role);self.mode='fail';self.calls=[];self.created=[];self.held=None
  self.history_rows[0]['training_metric_values']=[dict(metric_id='old',value=3,training_metric_definitions=dict(label='過去の指標',unit='回')),dict(metric_id='shared',value=2,training_metric_definitions=dict(label='共通指標',unit='回'))]
  self.history_rows[0]['duration_minutes']=20
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_metric_definitions' and 'event_scope' in q.get('select',[''])[0]:
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team'] and q['active']==['eq.true'] and self.role=='athlete'
   self.calls.append(self.mode)
   if self.mode=='fail':return r.fulfill(status=503,json={})
   if self.mode=='forbidden':return r.fulfill(status=403,json={'code':'42501'})
   rows=[dict(id='shared',label='共通指標',unit='回',event_scope=[]),dict(id='new',label='追加指標',unit='回',event_scope=['短距離']),dict(id='else',label='別種目',unit='回',event_scope=['長距離']),dict(id='duration',label='練習時間',unit='分',event_scope=[])]
   if self.mode=='duplicate':rows.append(dict(rows[0]))
   if self.mode=='hold':self.held=(r,rows);return
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/save_training_session_039' and not r.request.post_data_json['p_edit']:
   d=r.request.post_data_json;assert self.role=='athlete' and d['p_team_id']=='fixture-team' and d['p_athlete_id']=='a';self.created.append(d);return r.fulfill(json=d['p_request_id'])
  return super().respond(r)
member.API=API
def mount(b,role='athlete'):
 p,a,n=member.mount(b,role)
 f=n.locator('form.diary-form036:not(.diary-history-edit-v1)')
 return p,a,n,f
def test_baseline(b):
 p,a,n,f=mount(b)
 expect(f.get_by_role('status')).to_contain_text('集計項目を取得できませんでした')
 expect(f.get_by_role('button',name='日誌を保存')).to_be_disabled()
 expect(f.get_by_role('button',name='集計項目を再取得')).to_have_count(0)
 f.get_by_label('練習内容',exact=True).fill('入力した日誌')
 assert a.calls==['fail'] and not a.created
 p.close();print('BASELINE reproduced blocked save and no retry control after metric metadata failure',flush=True)
def test_candidate(b):
 p,a,n,f=mount(b)
 status=f.locator('.diary-metric-status182');retry=f.get_by_role('button',name='集計項目を再取得');save=f.get_by_role('button',name='日誌を保存')
 expect(status).to_contain_text('入力内容はそのまま');expect(retry).to_be_visible();expect(save).to_be_disabled()
 f.get_by_label('練習内容',exact=True).fill('入力した日誌')
 f.get_by_label('練習の時間帯').select_option('morning');f.get_by_label('実走距離（km）').fill('5.5')
 a.mode='duplicate';retry.click();expect(status).to_contain_text('入力内容はそのまま');expect(f.locator('input[data-metric-id]')).to_have_count(0);expect(save).to_be_disabled()
 a.mode='normal';retry.click();expect(save).to_be_enabled();expect(status).to_be_hidden();expect(retry).to_be_hidden()
 for key in ['shared','new','duration']:expect(f.locator(f'input[data-metric-id={key}]')).to_have_count(1)
 expect(f.locator('input[data-metric-id=else]')).to_have_count(0)
 expect(f.get_by_label('練習内容',exact=True)).to_have_value('入力した日誌');expect(f.get_by_label('実走距離（km）')).to_have_value('5.5');expect(f.get_by_label('練習の時間帯')).to_have_value('morning')
 f.locator('input[data-metric-id=shared]').fill('0');f.locator('input[data-metric-id=new]').fill('2');f.locator('input[data-metric-id=duration]').fill('30')
 save.click();expect(f.get_by_role('status')).to_contain_text('保存しました')
 assert len(a.created)==1 and a.created[0]['p_metrics']=={'shared':0,'new':2,'duration':30} and a.created[0]['p_duration']==30 and a.created[0]['p_scores']['distance_km']==5.5
 # History: existing values remain after failure/403 and malformed retry, then
 # exactly one additional control appears. Unchanged values are not resubmitted.
 a.mode='forbidden';card=n.locator('.family-diary-card-v1').first;card.locator('.diary-sheet-toggle134').click();card.get_by_role('button',name='編集',exact=True).click()
 editor=card.locator('form.diary-history-edit-v1');retry2=editor.get_by_role('button',name='追加項目を再取得');es=editor.locator('.diary-metric-status182');sv=editor.get_by_role('button',name='変更を保存')
 expect(es).to_contain_text('閲覧権限を確認できません');expect(sv).to_be_disabled();editor.get_by_label('練習内容',exact=True).fill('修正する日誌')
 expect(editor.locator('input[data-metric-id=old]')).to_have_value('3');expect(editor.locator('input[data-metric-id=shared]')).to_have_value('2')
 a.mode='fail';retry2.click();expect(es).to_contain_text('記録済みの項目は編集できます');expect(sv).to_be_enabled()
 a.mode='normal';retry2.click();expect(retry2).to_be_hidden();expect(sv).to_be_enabled()
 expect(editor.locator('input[data-metric-id=shared]')).to_have_count(1);expect(editor.locator('input[data-metric-id=old]')).to_have_value('3')
 expect(editor.locator('input[data-metric-id=duration]')).to_have_value('20')
 expect(editor.locator('input[data-metric-id=else]')).to_have_count(0)
 expect(editor.get_by_label('練習内容',exact=True)).to_have_value('修正する日誌')
 editor.locator('input[data-metric-id=new]').fill('4');sv.click();expect(editor).to_have_count(0)
 assert len(a.edits)==1 and a.edits[0]['p_request_id']=='log-065' and a.edits[0]['p_metrics']=={'new':4}
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 # Canceled editor cannot receive late metric definitions, and logout
 # removes the new form even while its read response is held.
 p,a,n,f=mount(b);expect(f.get_by_role('button',name='集計項目を再取得')).to_be_visible()
 a.mode='hold';card=n.locator('.family-diary-card-v1').first
 card.locator('.diary-sheet-toggle134').click();card.get_by_role('button',name='編集',exact=True).click()
 editor=card.locator('form.diary-history-edit-v1');expect(editor.get_by_role('button',name='変更を保存')).to_be_disabled()
 for _ in range(50):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 editor.get_by_role('button',name='取消',exact=True).click();expect(editor).to_have_count(0)
 r,rows=a.held;r.fulfill(json=rows);expect(editor).to_have_count(0)
 a.held=None
 f.get_by_role('button',name='集計項目を再取得').click()
 for _ in range(50):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty()
 r,rows=a.held;r.fulfill(json=rows);expect(p.locator('#member22')).to_be_empty();assert not a.created and not a.edits;p.close()
 # Parent has no editable controls or requests for new definitions.
 p,a,n,f=mount(b,'parent');expect(f).to_have_count(0);assert not a.calls
 p.close()
 print('PASS new draft retry and invalid metadata, exact field values + save, historical 403/retry/retention, parent read-only',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   (test_baseline if '--baseline' in sys.argv else test_candidate)(b)
