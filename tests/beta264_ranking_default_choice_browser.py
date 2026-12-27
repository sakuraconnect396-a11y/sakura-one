"""Isolated UI for default team ranking visibility, explicit initial choices and privacy."""
import os,sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import ranking_share_cutover_browser as rank
BaseAPI=rank.API
class API(BaseAPI):
 def __init__(self,role):
  super().__init__(role);self.choice_calls=[];self.choices={};self.support=True;self.mode264='success';self.held=None
 def respond(self,r):
  path=urlsplit(r.request.url).path
  if path.endswith('ranking_own_choice_v2'):
   d=r.request.post_data_json;assert self.role in ('athlete','parent') and d['t']=='fixture-team' and d['a'] in (['a','sibling'] if self.role=='parent' else ['a']) and d['k'] in ('distance','competition')
   if not self.support:return r.fulfill(status=404,json={'code':'PGRST202'})
   self.choice_calls.append(d);key=(d['a'],d['k']);current=self.choices.get(key);enabled=next(x['enabled'] for x in rank.settings if x['ranking_key']==d['k'])
   if d['v'] is not None:
    assert type(d['v']) is bool;self.writes.append(d)
    if current!=d['expected']:return r.fulfill(status=409,json={'code':'40001'})
    if d['v'] and not enabled:return r.fulfill(status=403,json={'code':'42501'})
    if self.mode264!='missing':self.choices[key]=d['v'];self.allowed[key]=d['v'];current=d['v']
    if self.mode264=='lost':return r.fulfill(status=503,json={})
    if self.mode264=='hold':self.held=(r,dict(decided=True,allowed=d['v'],enabled=enabled));return
   return r.fulfill(json=dict(decided=current is not None,allowed=bool(current),enabled=enabled))
  return super().respond(r)
rank.API=API
def preferences(p,panel,role):
 if role=='athlete':
  panel=p.locator('#athleteRankingHub167 [data-athlete-ranking167=settings]').first
  panel.locator(':scope>summary').click()
 return panel
def test(b,role):
 for x in rank.settings:x['enabled']=x['ranking_key'] in ('distance','competition')
 p,a,panel=rank.get(b,role)
 if role=='coach':
  expect(rank.setting(panel,'走行距離').locator('p')).to_have_text('選手に公開中');expect(rank.setting(panel,'競技記録').locator('p')).to_have_text('選手に公開中');expect(rank.setting(panel,'投てき回数').locator('p')).to_have_text('コーチのみ')
  assert not a.choice_calls and not a.writes;p.close();return
 if role=='athlete':expect(panel.get_by_label('ランキング',exact=True)).to_be_visible()
 else:expect(panel.get_by_role('button',name='ランキングを表示')).to_have_count(0)
 panel=preferences(p,panel,role);s=rank.setting(panel,'走行距離');c=rank.setting(panel,'競技記録')
 expect(s.locator('p')).to_contain_text('初回設定（未保存）');expect(s.locator('select')).to_have_value('true');expect(c.locator('select')).to_have_value('true');assert not a.writes
 # Initial opt-out is an explicit saved decision, not an absent row.
 s.locator('select').select_option('false');s.get_by_role('button',name='変更を保存').click();expect(s.locator('p')).to_have_text('同意していません')
 assert a.choices[('a','distance')] is False and a.writes[-1]['expected'] is None
 rank.reload(panel);expect(s.locator('select')).to_have_value('false');expect(s.get_by_role('button',name='変更を保存')).to_be_disabled()
 # Confirm initial default manually; lost ACK reconciles without a duplicate.
 a.mode264='lost';c.get_by_role('button',name='変更を保存').click();expect(c.locator('p')).to_have_text('同意済み');assert len(a.writes)==2
 # Opt out again, preserving an explicit choice (comparison uses true).
 a.mode264='success';c.locator('select').select_option('false');c.get_by_role('button',name='変更を保存').click();expect(c.locator('p')).to_have_text('同意していません');assert a.writes[-1]['expected'] is True
 if role=='parent':
  p.get_by_label('表示するお子さん').select_option('sibling');panel.locator(':scope>summary').click();expect(s.locator('p')).to_contain_text('初回設定（未保存）');expect(s.locator('select')).to_have_value('true')
  assert not any(x['a']=='sibling' for x in a.writes)
  p.get_by_label('表示するお子さん').select_option('a');panel.locator(':scope>summary').click();expect(s.locator('select')).to_have_value('false')
 assert len(a.writes)==3
 # Old backend / temporary lack of v2: no invented decisions and no writes.
 a.support=False;rank.reload(panel);expect(s.locator('p')).to_have_text('同意していません');expect(s.locator('select')).to_have_value('false');assert len(a.writes)==3
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(panel.locator('.rank-v1-setting')).to_have_count(0);p.close()
 print('PASS default proposed, explicit opt-out persist, initial consent save, lost ACK no resend, sibling/older backend, scope',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):test(b,role)
