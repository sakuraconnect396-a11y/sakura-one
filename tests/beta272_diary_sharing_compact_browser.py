"""Privacy disclosure is compact but all existing opt-in/withdrawal controls remain."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta181_diary_ack_browser as ack
import diary_history_v1_browser as history
from beta132_coach_diary_review_browser import Coach,mount as coach_mount,open_diary

class API(ack.API):
 def __init__(self,role):
  super().__init__(role);self.shared=False;self.grant_writes=[];self.fail_grant=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);method=r.request.method
  if u.path=='/rest/v1/diary_parent_grants' and self.role=='athlete':
   if method=='GET':
    assert q.get('team_id')==['eq.fixture-team'] and q.get('athlete_id')==['eq.a'] and q.get('owner_id')
    if self.fail_grant:return r.fulfill(status=503,json={})
    return r.fulfill(json=[{'athlete_id':'a'}] if self.shared else [])
   self.grant_writes.append(method)
   if method=='POST':
    assert r.request.post_data_json=={'team_id':'fixture-team','athlete_id':'a'}
    self.shared=True
   elif method=='DELETE':
    assert q.get('team_id')==['eq.fixture-team'] and q.get('athlete_id')==['eq.a'] and q.get('owner_id')
    self.shared=False
   else:raise AssertionError(method)
   return r.fulfill(status=204)
  return super().respond(r)
history.API=API

def dimensions(p,w,scale):
 p.set_viewport_size({'width':w,'height':844})
 p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")

def layout(p,n,f,expect_compact):
 n.locator(':scope > summary').evaluate("x=>x.scrollIntoView({block:'start'})")
 p.wait_for_timeout(100)
 pos=f.evaluate("x=>Math.round(x.getBoundingClientRect().top-x.closest('.family-diary-v1').getBoundingClientRect().top)")
 print('form begins',p.viewport_size['width'],pos,flush=True)
 if expect_compact and p.viewport_size['width']==390 and p.evaluate("document.documentElement.style.fontSize")=='100%':assert pos<300
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 return pos

def athlete(b):
 p,a,n,f=ack.mount(b)
 share=n.locator('.diary-sharing272');sum=share.locator(':scope>summary')
 expect(share).to_have_count(1);expect(sum).to_contain_text('保護者には非公開')
 assert not share.evaluate('x=>x.open')
 expect(share.get_by_role('button',name='保護者に共有する')).to_be_hidden()
 dimensions(p,390,100);pos=layout(p,n,f,True);assert pos<300
 if os.environ.get('SAKURA_DIARY272_SHOT'):p.screenshot(path=os.environ['SAKURA_DIARY272_SHOT'])
 ack.training(f).fill('架空ジョグ')
 sum.click();expect(share.get_by_text('初期設定は非公開です。',exact=False)).to_be_visible()
 assert not a.grant_writes
 # Cancel opt-in. No changes and original input stays.
 p.once('dialog',lambda d:(assertion('過去と今後' in d.message),d.dismiss()))
 share.get_by_role('button',name='保護者に共有する').click()
 assert not a.grant_writes
 expect(ack.training(f)).to_have_value('架空ジョグ')
 p.once('dialog',lambda d:d.accept())
 share.get_by_role('button',name='保護者に共有する').click()
 expect(sum).to_contain_text('保護者に公開中');assert a.grant_writes==['POST']
 sum.click();expect(sum).to_contain_text('保護者に公開中')
 sum.click();share.get_by_role('button',name='共有を解除する').click()
 expect(sum).to_contain_text('保護者には非公開');assert a.grant_writes==['POST','DELETE']
 # Reopen after a read failure: state stays unknown, not incorrectly private.
 a.fail_grant=True;n.locator(':scope>summary').click();n.locator(':scope>summary').click()
 expect(sum).to_contain_text('共有状態を確認できませんでした')
 if not share.evaluate('x=>x.open'):sum.click()
 expect(share.get_by_role('button',name='設定を再確認')).to_be_visible()
 a.fail_grant=False;share.get_by_role('button',name='設定を再確認').click()
 expect(sum).to_contain_text('保護者には非公開');assert a.grant_writes==['POST','DELETE']
 sum.click()
 for w,scale in [(320,125),(390,200)]:
  dimensions(p,w,scale);layout(p,n,f,True);assert sum.evaluate('x=>x.getBoundingClientRect().height')>=44
  sum.click();expect(share.get_by_role('button',name='保護者に共有する')).to_be_visible();sum.click()
 expect(ack.training(f)).to_have_value('架空ジョグ')
 a.mode='success';ack.save(f).click();expect(ack.status(f)).to_contain_text('保存しました')
 assert len(a.creates)==1 and a.creates[0]['p_detail']=='架空ジョグ'
 ack.logout(p)
 print('PASS athlete compact status, consent cancel/accept, revoke, fail-closed retry, draft and exact save',flush=True)

def assertion(v):assert v

def other_roles(b):
 p,a,n,f=ack.mount(b,'parent');expect(n.locator('.diary-sharing272')).to_have_count(0);expect(f).to_have_count(0)
 expect(n.locator('.family-diary-card-v1')).to_have_count(30)
 for w,scale in [(320,125),(390,200)]:
  dimensions(p,w,scale);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not a.grant_writes;ack.logout(p)
 a=Coach();p=coach_mount(b,a);open_diary(p);d=p.locator('#diary39')
 d.get_by_label('日誌を確認する選手').select_option('a');expect(d.locator('.coach-diary-history-card-v1').first).to_be_visible()
 expect(p.locator('.diary-sharing272')).to_have_count(0)
 for w,scale in [(320,125),(390,200)]:
  dimensions(p,w,scale);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS coach and linked parent existing history, no consent controls',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   athlete(b);other_roles(b)
