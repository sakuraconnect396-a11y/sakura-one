"""Synthetic app entry: privacy flags, read/write uncertainty, stale scope, local demo."""
import sys,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'beta' in str(root) else 'https://example.invalid'
keys=('monthly','annual','competition','camp')
class API(DiaryCalendarAPI):
 def __init__(self):
  super().__init__('athlete');self.privacy_rows={};self.mode='ok';self.readmode='ok';self.writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);p=u.path
  if p.endswith('/reflection_records_052'):return r.fulfill(json=[])
  if p.endswith('/reflection_privacy_052'):
   t=q['team_id'][0][3:];a=q['athlete_id'][0][3:];assert q['select']==['team_id,athlete_id,monthly,annual,competition,camp']
   if self.readmode=='empty':return r.fulfill(json=[])
   if self.readmode=='denied':return r.fulfill(status=403,json={'code':'42501'})
   if self.readmode=='offline':return r.fulfill(status=503,json={})
   row=dict(team_id=t,athlete_id=a,**self.privacy_rows.get((t,a),dict.fromkeys(keys,False)))
   if self.readmode=='wrong':return r.fulfill(json=[dict(row,athlete_id='wrong')])
   if self.readmode=='malformed':return r.fulfill(json=[dict(row,annual=None)])
   if self.readmode=='multiple':return r.fulfill(json=[row,row])
   return r.fulfill(json=[row] if (t,a) in self.privacy_rows else [])
  if p.endswith('/reflection_privacy_save_052'):
   d=r.request.post_data_json;t=d['p_team'];a=d['p_athlete'];assert (t,a)==('fixture-team','a')
   flags={k:d['p_'+k] for k in keys};assert all(type(v) is bool for v in flags.values());self.writes.append(flags)
   if self.mode=='missing':return r.fulfill(status=503,json={})
   if self.mode=='conflict':self.privacy_rows[(t,a)]=dict(monthly=False,annual=True,competition=False,camp=False);return r.fulfill(status=503,json={})
   self.privacy_rows[(t,a)]=flags
   if self.mode=='lost_read':self.readmode='offline';return r.fulfill(status=503,json={})
   if self.mode=='lost':return r.fulfill(status=503,json={})
   return r.fulfill(json=True)
  return super().respond(r)
def run(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API()
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  f=root/(u.path.lstrip('/') or 'index.html')
  if f.is_file() and f.parent==root and f'{u.scheme}://{u.netloc}'==base:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.set_default_timeout(10000);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#recordsTab49').click()
 n=p.locator('[data-reflection052]').first;n.locator(':scope > summary').click()
 toggle=n.get_by_text('保護者への共有設定',exact=True);toggle.click()
 monthly=n.get_by_label('月間振り返りを保護者に共有');annual=n.get_by_label('年間振り返りを保護者に共有');save=n.get_by_role('button',name='共有設定を保存');read=n.get_by_role('button',name='共有設定を読み直す')
 expect(monthly).not_to_be_checked();expect(save).to_be_disabled();monthly.check();toggle.click();toggle.click();expect(monthly).to_be_checked();assert not a.writes
 a.mode='missing';save.click();expect(n.get_by_text('共有設定の保存結果は未確認です。',exact=False)).to_be_visible();assert len(a.writes)==1
 read.click();expect(n.get_by_text('現在の共有設定は変更前と一致しています。',exact=False)).to_be_visible()
 n.get_by_role('button',name='保持した選択を戻して編集').click();expect(monthly).to_be_checked()
 a.mode='lost_read';save.click();expect(read).to_be_visible();expect(n.get_by_text('共有設定の保存結果は未確認です。',exact=False)).to_be_visible();assert len(a.writes)==2
 for mode in ('denied','wrong','malformed','multiple'):
  a.readmode=mode;read.click();expect(n.get_by_text('現在の共有状態は不明です。',exact=False)).to_be_visible();expect(monthly).to_have_count(0)
 a.readmode='ok';read.click();expect(n.get_by_text('現在の共有設定が選択内容と一致していることを確認しました。')).to_be_visible();expect(monthly).to_be_checked();assert len(a.writes)==2
 monthly.uncheck();a.mode='conflict';save.click();expect(n.get_by_text('共有設定の保存結果は未確認です。',exact=False)).to_be_visible();read.click();expect(n.get_by_text('別の設定が見つかりました。',exact=False)).to_be_visible();expect(n.get_by_role('button',name='保持した選択を戻して編集')).to_have_count(0)
 n.get_by_role('button',name='保持した選択を破棄').click();expect(annual).to_be_checked();expect(monthly).not_to_be_checked()
 # Another device changes settings before our write. No POST is allowed.
 monthly.check();a.privacy_rows[('fixture-team','a')]['camp']=True;save.click();expect(n.get_by_text('共有設定の保存結果は未確認です。',exact=False)).to_be_visible();assert len(a.writes)==3
 read.click();expect(n.get_by_text('別の設定が見つかりました。',exact=False)).to_be_visible();n.get_by_role('button',name='保持した選択を破棄').click()
 a.mode='ok';annual.uncheck();save.click();expect(n.get_by_text('共有設定を保存しました。')).to_be_visible();expect(annual).not_to_be_checked();assert len(a.writes)==4
 # Empty RLS result cannot confirm a requested revocation.
 n.get_by_label('合宿振り返りを保護者に共有').uncheck();a.mode='lost_read';save.click();expect(n.get_by_text('共有設定の保存結果は未確認です。',exact=False)).to_be_visible();a.readmode='empty';read.click();expect(n.get_by_text('別の設定が見つかりました。',exact=False)).to_be_visible();assert len(a.writes)==5
 a.readmode='ok';read.click();expect(n.get_by_text('現在の共有設定が選択内容と一致していることを確認しました。')).to_be_visible()
 monthly.check();p.locator('#homeTab45').click();p.locator('#recordsTab49').click();n.locator(':scope > summary').click();toggle.click();expect(monthly).to_be_checked()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();p.locator('#email20').wait_for();login(p);p.locator('#recordsTab49').click();n.locator(':scope > summary').click();toggle.click();expect(monthly).not_to_be_checked();assert len(a.writes)==5
 p.close();print('PASS athlete actual entry: default no sharing, 5 writes, no duplicate, unknown revoke, conflict/preflight, scope/403/malformed, tab/logout 320px125%')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def route(r):
  u=urlsplit(r.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort();raise AssertionError('External network from demo')
 p.route('**/*',route);p.goto('https://fixture.invalid/demo-reflection-privacy-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 p.get_by_label('月間振り返りを保護者に共有').check();p.locator('#outcome').select_option('lost');p.get_by_role('button',name='共有設定を保存').click();expect(p.locator('#visible')).to_contain_text('月間の提出済み振り返り');expect(p.get_by_text('現在の共有設定が選択内容と一致していることを確認しました。')).to_be_visible();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');# Directly exercise simultaneous mounts with the shared session map and isolated scopes.
 p.evaluate('''async()=>{const {mountConfirmedReflectionPrivacy: mount}=await import('./reflection-privacy-view-052.mjs');const pending=new Map();const flags={monthly:false,annual:false,competition:false,camp:false};for(const name of ['scope-a','scope-b']){let node=document.createElement('section');node.id=name;document.querySelector('main').append(node);mount(node,{current:()=>true,read:async()=>({...flags}),write:async()=>{throw Error('No write expected');},pending,key:name});}}''')
 p.locator('#scope-a').get_by_label('月間振り返りを保護者に共有').check();expect(p.locator('#scope-b').get_by_label('月間振り返りを保護者に共有')).not_to_be_checked();expect(p.locator('#scope-b').get_by_role('button',name='共有設定を保存')).to_be_disabled()
 p.close();print('PASS demo no external network and independent scope mounts')
with sync_playwright() as playwright:
 b=playwright.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox','--disable-dev-shm-usage']);run(b);demo(b);b.close()
