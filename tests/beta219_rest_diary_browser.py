"""Rest day can be recorded without fabricated free text; intercepted fixture only."""
import os,sys
from playwright.sync_api import sync_playwright,expect
import beta181_diary_ack_browser as ack
from urllib.parse import urlsplit,parse_qs
class API(ack.API):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_metric_definitions' and 'event_scope' in q.get('select',[''])[0]:
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team']
   return r.fulfill(json=[dict(id='duration',label='練習時間',unit='分',event_scope=[])])
  return super().respond(r)
ack.member.API=API

def test(b):
 p,a,n,f=ack.mount(b)
 slot=f.get_by_label('練習の時間帯');kind=f.get_by_label('練習種別（任意）')
 body=ack.training(f);save=ack.save(f);a.mode='success'
 slot.select_option('rest')
 if '--baseline' in sys.argv:
  assert body.evaluate('x=>x.required')
  save.click();assert not a.creates
  ack.logout(p);print('BASELINE rest without text blocked');return
 expect(body).to_have_value('');assert not body.evaluate('x=>x.required')
 expect(f.get_by_text('休養日は練習内容を空欄のまま保存できます。',exact=False)).to_be_visible()
 # Conflicting values are never erased or sent; a user may change their mind.
 kind.select_option('ジョグ');f.get_by_label('実走距離（km）').fill('3');f.locator('input[data-metric-id=duration]').fill('20')
 f.locator('fieldset').filter(has_text='練習強度（任意）').get_by_role('button',name='5',exact=True).click()
 save.click();expect(ack.status(f)).to_contain_text('休養日は')
 assert not a.creates;expect(kind).to_have_value('ジョグ');expect(f.get_by_label('実走距離（km）')).to_have_value('3')
 slot.select_option('morning');assert body.evaluate('x=>x.required');expect(f.get_by_label('実走距離（km）')).to_have_value('3')
 save.click();assert not a.creates
 slot.select_option('rest');kind.select_option('');f.get_by_label('実走距離（km）').fill('')
 f.locator('fieldset').filter(has_text='練習強度（任意）').get_by_role('button',name='5',exact=True).click()
 save.click();expect(ack.status(f)).to_contain_text('休養日は');assert not a.creates
 expect(f.locator('input[data-metric-id=duration]')).to_have_value('20')
 f.locator('input[data-metric-id=duration]').fill('')
 f.get_by_label('練習の感想',exact=True).fill('明日に向けて休む')
 save.click();expect(ack.status(f)).to_contain_text('保存しました')
 d=a.creates[0];assert d['p_session_kind']=='rest' and d['p_duration']==0 and d['p_detail']=='【練習種別：休養】\n休養日\n\n【選手の感想】\n明日に向けて休む'
 assert d['p_scores']['distance_km'] is None and d['p_scores']['intensity'] is None
 expect(slot).to_have_value('');assert body.evaluate('x=>x.required')
 # Keep usual second-session save and never silently resubmit an uncertain rest.
 slot.select_option('evening');body.fill('夕方の練習');save.click();expect(ack.status(f)).to_contain_text('保存しました')
 assert a.creates[1]['p_session_kind']=='evening' and a.creates[1]['p_detail']=='夕方の練習'
 a.mode='lost';a.read_mode='fail';slot.select_option('rest');save.click();expect(ack.receipt(f)).to_be_visible();expect(save).to_be_disabled()
 expect(f.get_by_role('button',name='入力を取り消す')).to_be_hidden()
 a.read_mode='normal';ack.receipt(f).click();expect(ack.retry(f)).to_be_visible();a.mode='success';ack.retry(f).click();expect(ack.status(f)).to_contain_text('保存しました')
 assert a.creates[2]==a.creates[3] and a.creates[2]['p_detail']=='【練習種別：休養】\n休養日'
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 ack.logout(p)
 p,a,n,f=ack.mount(b,'parent');expect(f).to_have_count(0);assert not a.creates;ack.logout(p)
 print('PASS rest blank, conflicting inputs retained, normal session, exact ACK retry, guardian read-only')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:test(b)
