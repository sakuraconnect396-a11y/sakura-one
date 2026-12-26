"""Exact public beta180 regression and isolated beta181; no real Auth/DB or writes."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import diary_history_v1_browser as member

base=member.API
class API(base):
 def __init__(self,role):
  super().__init__(role);self.creates=[];self.receipts=[];self.saved={};self.mode='committed';self.read_mode='normal';self.held=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/save_training_session_039' and not r.request.post_data_json['p_edit']:
   d=r.request.post_data_json;assert self.role=='athlete' and d['p_team_id']=='fixture-team' and d['p_athlete_id']=='a'
   self.creates.append(d);id=d['p_request_id']
   if self.mode=='reject':return r.fulfill(status=400,json={'code':'22023'})
   if self.mode in ('committed','success'):
    self.saved[id]=dict(id=id,team_id=d['p_team_id'],athlete_id=d['p_athlete_id'],log_date=d['p_log_date'])
   return r.fulfill(json=id) if self.mode=='success' else r.fulfill(status=503,json={})
  if u.path=='/rest/v1/training_logs' and q.get('select')==['id,team_id,athlete_id,log_date']:
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['limit']==['2'] and r.request.method=='GET'
   id=q['id'][0].removeprefix('eq.');self.receipts.append(id)
   if self.read_mode=='fail':return r.fulfill(status=503,json={})
   if self.read_mode=='wrong':return r.fulfill(json=[dict(id=id,team_id='other-team',athlete_id='a',log_date='2026-12-11')])
   if self.read_mode=='hold':self.held=(r,[self.saved[id]] if id in self.saved else []);return
   return r.fulfill(json=[self.saved[id]] if id in self.saved else [])
  return super().respond(r)
member.API=API

def mount(b,role='athlete'):
 p,a,n=member.mount(b,role)
 f=n.locator('form.diary-form036:not(.diary-history-edit-v1)')
 if role=='athlete':expect(f.get_by_role('button',name='日誌を保存')).to_be_enabled()
 return p,a,n,f
def training(f):return f.get_by_label('練習内容',exact=True)
def save(f):return f.get_by_role('button',name='日誌を保存')
def status(f):return f.get_by_role('status')
def receipt(f):return f.get_by_role('button',name='保存状況を確認')
def retry(f):return f.get_by_role('button',name='同じ内容で再試行')
def logout(p):
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
def test_baseline(b):
 p,a,n,f=mount(b)
 training(f).fill('元の日誌');save(f).click();expect(status(f)).to_contain_text('保存結果を確認できませんでした')
 expect(save(f)).to_be_enabled();training(f).fill('元の日誌を修正');a.mode='success';save(f).click();expect(status(f)).to_contain_text('保存しました')
 assert len(a.creates)==2 and a.creates[0]['p_request_id']!=a.creates[1]['p_request_id'] and len(a.saved)==2
 logout(p);print('BASELINE reproduced duplicate diary after committed write + lost ACK + changed text',flush=True)
def tests(b):
 p,a,n,f=mount(b)
 training(f).fill('元の日誌');save(f).click();expect(status(f)).to_contain_text('保存しました')
 assert len(a.creates)==len(a.saved)==len(a.receipts)==1 and a.receipts[0]==a.creates[0]['p_request_id']
 expect(training(f)).to_have_value('');expect(save(f)).to_be_enabled();expect(receipt(f)).to_be_hidden()
 a.mode='success';training(f).fill('次の練習');save(f).click();expect(status(f)).to_contain_text('保存しました')
 assert len(a.creates)==2 and a.creates[0]['p_request_id']!=a.creates[1]['p_request_id']
 logout(p)
 # Unknown result, wrong scope, communication failure, then exact missing:
 # only the original payload + ID can be retried; changed draft remains.
 p,a,n,f=mount(b);a.mode='lost';a.read_mode='fail';training(f).fill('元の日誌');save(f).click()
 expect(status(f)).to_contain_text('保存状況を確認できません');expect(save(f)).to_be_disabled();expect(retry(f)).to_be_hidden()
 training(f).fill('編集した内容');assert len(a.creates)==1
 a.read_mode='wrong';receipt(f).click();expect(status(f)).to_contain_text('保存状況を確認できません');expect(retry(f)).to_be_hidden();assert len(a.creates)==1
 a.read_mode='normal';receipt(f).click();expect(retry(f)).to_be_visible();expect(save(f)).to_be_disabled()
 a.mode='success';retry(f).click();expect(status(f)).to_contain_text('先ほどの日誌は保存済み');expect(training(f)).to_have_value('編集した内容');expect(save(f)).to_be_enabled()
 assert len(a.creates)==2 and a.creates[0]==a.creates[1] and len(a.saved)==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 logout(p)
 # A committed diary may become readable only after reconnecting. Confirm
 # the original ID without resending, even after navigating away and back.
 p,a,n,f=mount(b);a.read_mode='fail';training(f).fill('保存された日誌');save(f).click()
 expect(status(f)).to_contain_text('保存状況を確認できません');training(f).fill('次の下書き')
 p.locator('#homeTab45').click();p.locator('#recordsTab49').click();
 if not n.evaluate('x=>x.open'):n.locator(':scope > summary').click()
 expect(training(f)).to_have_value('次の下書き')
 a.read_mode='normal';receipt(f).click();expect(status(f)).to_contain_text('先ほどの日誌は保存済み')
 expect(training(f)).to_have_value('次の下書き');assert len(a.creates)==len(a.saved)==1;expect(save(f)).to_be_enabled()
 logout(p)
 # Explicit rejection before an ambiguous response: input can be corrected.
 p,a,n,f=mount(b);a.mode='reject';training(f).fill('入力エラー');save(f).click();expect(status(f)).to_contain_text('日誌を保存できませんでした')
 expect(save(f)).to_be_enabled();expect(receipt(f)).to_be_hidden();assert not a.receipts
 a.mode='success';training(f).fill('訂正した入力');save(f).click();expect(status(f)).to_contain_text('保存しました');assert len(a.creates)==2 and len(a.saved)==1
 logout(p)
 # Delayed receipt after sign-out cannot bring private state back.
 p,a,n,f=mount(b);a.read_mode='hold';training(f).fill('保護された内容');save(f).click()
 p.wait_for_function("document.querySelector('form.diary-form036').inert")
 for _ in range(50):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty()
 r,rows=a.held;r.fulfill(json=rows);expect(p.locator('#member22')).to_be_empty();assert len(a.creates)==1;p.close()
 # Parent has no writer/retry actions.
 p,a,n,f=mount(b,'parent');expect(f).to_have_count(0);expect(n.get_by_role('button',name='保存状況を確認')).to_have_count(0);assert not a.creates;logout(p)
 print('PASS exact receipt recovery, same-ID retry, changed draft retention, invalid scope, explicit rejection, logout, parent read-only',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   (test_baseline if '--baseline' in sys.argv else tests)(b)
