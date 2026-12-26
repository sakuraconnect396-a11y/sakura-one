"""A missing readback is not an instruction to resend a competition result."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta203_athlete_best_home_browser import API as Base,mount,A,B

class API(Base):
 def __init__(self):
  super().__init__();self.visible=False;self.bad_read=False;self.receipts220=[];self.commit_on_retry=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/competition_records':
   if r.request.method=='POST':
    d=r.request.post_data_json
    assert self.role=='athlete' and d['team_id']==B and d['athlete_id']=='d' and d['approval_status']=='pending'
    self.record_writes.append(d)
    if self.commit_on_retry and len(self.record_writes)>1:
     assert d==self.record_writes[0];self.records[B]=[d];self.visible=True
     return r.fulfill(json=[{'id':d['id']}])
    self.records[B]=[d]
    return r.fulfill(status=503,json={})
   if q.get('select')==['id'] and 'id' in q:
    assert q['team_id']==['eq.'+B] and q['athlete_id']==['eq.d']
    id=q['id'][0][3:];self.receipts220.append(id)
    if self.bad_read:return r.fulfill(json=[{'id':'wrong-id'}])
    return r.fulfill(json=[{'id':d['id']} for d in self.records[B] if self.visible and d['id']==id])
   if q.get('order')==['competition_date.desc,id.desc'] and q.get('team_id')==['eq.'+B] and not self.visible:
    return r.fulfill(json=[])
  return super().respond(r)

def target(p):
 p.locator('#homeTab45').click()
 p.locator('#familyQuickV1 [data-home-action=best]').click()
 p.locator('[data-best-home-picker203] [data-best-choice203]').last.click()
 return p.locator('#member22 [data-member-competition169=athlete]').last

def setup(b):
 a=API();p=mount(b,a);d=target(p);f=d.locator('.competitionEntry165 form')
 f.locator('[name=name]').fill('架空の通信断大会');f.get_by_label('種目を選ぶ').select_option('1500m');f.locator('[name=result]').fill('4:30')
 f.locator('button[type=submit]').click();verify=f.get_by_role('button',name='登録状況を確認する')
 expect(verify).to_be_visible();verify.click();retry=f.get_by_role('button',name='同じ内容で登録する')
 expect(retry).to_be_enabled();expect(f.locator('[name=name]')).to_be_disabled()
 assert len(a.record_writes)==1 and len(set(a.receipts220))==1
 return p,a,d,f,verify,retry

def test(b):
 p,a,d,f,verify,retry=setup(b)
 if '--baseline' in sys.argv:
  expect(verify).to_be_hidden();p.close();print('BASELINE: only a resend button remains after first negative receipt');return
 expect(verify).to_be_visible();expect(verify).to_be_enabled()
 # Home back to the same team offers the safe read again, not a retry.
 target(p);expect(verify).to_be_focused();expect(f.locator('[name=result]')).to_have_value('4:30')
 a.bad_read=True;verify.click();expect(verify).to_be_enabled();expect(retry).to_have_count(0)
 assert len(a.record_writes)==1
 a.bad_read=False;verify.click();expect(retry).to_be_enabled();assert len(a.record_writes)==1
 # The initial POST becomes visible later. Do not send anything.
 a.visible=True;verify.click();expect(d).to_contain_text('架空の通信断大会');expect(f.locator('[name=name]')).to_have_value('')
 assert len(a.record_writes)==1 and len(set(a.receipts220))==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 # The athlete may explicitly retry the identical ID and payload instead.
 p,a,d,f,verify,retry=setup(b);a.commit_on_retry=True
 retry.click();expect(d).to_contain_text('架空の通信断大会');assert len(a.record_writes)==2 and a.record_writes[0]==a.record_writes[1]
 assert len(a.records[B])==1
 p.close();print('PASS delayed receipt read-only, wrong id, home/team scope, explicit same-ID retry, logout')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:test(b)
