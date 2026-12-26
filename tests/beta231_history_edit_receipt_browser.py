"""Synthetic intercepted requests only. Exercise lost historical edit acknowledgement."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import diary_history_v1_browser as member
class API(member.API):
 def __init__(self,role):
  super().__init__(role);self.edit_error=503;self.commits=True;self.check_shape='ok';self.checks=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/save_training_session_039':
   d=r.request.post_data_json
   assert self.role=='athlete' and d['p_edit'] is True and d['p_team_id']=='fixture-team' and d['p_athlete_id']=='a'
   self.edits.append(d)
   row=next(row for row in self.history_rows if row['id']==d['p_request_id'])
   if self.commits:
    row.update(detail=d['p_detail'],log_date=d['p_log_date'],session_kind=d['p_session_kind'],duration_minutes=d['p_duration'],distance_km=d['p_scores']['distance_km'],intensity=d['p_scores']['intensity'])
   if self.edit_error:return r.fulfill(status=self.edit_error,json={'code':'22023' if self.edit_error==400 else '503'})
   return r.fulfill(json=row['id'])
  if u.path=='/rest/v1/training_logs' and q.get('limit')==['2']:
   assert r.request.method=='GET' and self.role=='athlete'
   assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['id']==['eq.log-065'] and 'log_date' not in q
   self.checks+=1
   row=dict(self.history_rows[0]);shape=self.check_shape
   if shape=='forbidden':return r.fulfill(status=403,json={'code':'42501'})
   if shape=='timeout':return r.fulfill(status=503,json={})
   if shape=='scope':row['athlete_id']='other';row['detail']='OTHER PRIVATE'
   if shape=='team':row['team_id']='other';row['detail']='OTHER PRIVATE'
   if shape=='id':row['id']='other';row['detail']='OTHER PRIVATE'
   if shape=='empty':return r.fulfill(json=[])
   if shape=='duplicate':return r.fulfill(json=[row,row])
   return r.fulfill(json=[row])
  return super().respond(r)
member.API=API
def editor(p,n):
 card=n.locator('.family-diary-card-v1').first
 card.locator('.diary-sheet-toggle134').click()
 card.get_by_role('button',name='編集',exact=True).click()
 form=card.locator('form.diary-history-edit-v1')
 save=form.get_by_role('button',name='変更を保存')
 expect(save).to_be_enabled()
 return form,save
def lost(b):
 p,a,n=member.mount(b,'athlete');form,save=editor(p,n)
 detail=form.get_by_label('練習内容',exact=True);detail.fill('架空通信切断後の編集')
 save.click()
 expect(form.locator('p[role=status]')).to_contain_text('確認できません')
 assert len(a.edits)==1;expect(detail).to_have_value('架空通信切断後の編集')
 if '--baseline' in sys.argv:
  expect(save).to_be_enabled()
  detail.fill('意図しない二度目の送信');save.click();assert len(a.edits)==2
  print('BASELINE: committed edit returned 503; second write allowed')
  p.close();return
 check=form.get_by_role('button',name='保存状況を確認する');actual=form.locator('.diary-receipt231')
 expect(save).to_be_disabled();expect(form.get_by_role('button',name='日誌を削除')).to_be_disabled();expect(check).to_be_visible()
 expect(n.get_by_role('button',name='日誌を再取得',exact=True)).to_be_disabled()
 form.evaluate('f=>f.dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}))');assert len(a.edits)==1
 check.click();expect(actual).to_contain_text('架空通信切断後の編集');expect(actual).to_be_visible();assert a.checks==1;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 # A concurrent edit is shown accurately, never overwritten by retry.
 a.history_rows[0]['detail']='別の端末で更新した架空日誌';a.history_rows[0]['log_date']='2026-12-21'
 check.click();expect(actual).to_contain_text('別の端末で更新した架空日誌');expect(actual).to_contain_text('12月21日');expect(detail).to_have_value('架空通信切断後の編集')
 for shape in ['scope','team','id','empty','duplicate','forbidden','timeout']:
  a.check_shape=shape;check.click();expect(form.locator('p[role=status]')).to_contain_text('現在の日誌を確認できませんでした');expect(actual).to_be_hidden();expect(actual).not_to_contain_text('OTHER PRIVATE');expect(save).to_be_disabled()
 a.check_shape='ok';check.click();expect(actual).to_contain_text('別の端末で更新した架空日誌')
 close=form.get_by_role('button',name='編集を閉じて日誌を再取得')
 p.once('dialog',lambda d:d.dismiss());close.click();expect(detail).to_have_value('架空通信切断後の編集')
 p.locator('#homeTab45').click();p.locator('#recordsTab49').click();expect(detail).to_have_value('架空通信切断後の編集');expect(save).to_be_disabled()
 p.once('dialog',lambda d:d.accept());close.click();expect(form).to_have_count(0);expect(n.locator('.family-diary-card-v1').first).to_contain_text('別の端末で更新した架空日誌');assert len(a.edits)==1 and not a.deletes
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 print('PASS lost committed response: no duplicate or deletion, exact read, concurrent update and scoped denial, explicit refresh, draft retained across tab')
def rejected(b):
 p,a,n=member.mount(b,'athlete');a.commits=False;a.edit_error=400;form,save=editor(p,n)
 form.get_by_label('練習内容',exact=True).fill('架空入力修正');save.click();expect(form.locator('p[role=status]')).to_contain_text('変更を保存できませんでした');expect(save).to_be_enabled()
 a.edit_error=0;a.commits=True;save.click();expect(form).to_have_count(0);assert len(a.edits)==2;p.close()
 p,a,n=member.mount(b,'athlete');a.commits=False;form,save=editor(p,n)
 form.get_by_label('練習内容',exact=True).fill('未保存の架空下書き');save.click();expect(save).to_be_disabled()
 form.get_by_role('button',name='保存状況を確認する').click();expect(form.locator('.diary-receipt231')).to_contain_text('架空メニュー65')
 expect(form.get_by_label('練習内容',exact=True)).to_have_value('未保存の架空下書き');assert len(a.edits)==1
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 print('PASS confirmed validation failure retry; unknown uncommitted response shows old record, no automatic resend')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   lost(b)
   if '--baseline' not in sys.argv:
    rejected(b);member.parent(b)
