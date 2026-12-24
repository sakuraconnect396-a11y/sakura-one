"""Mock Auth/REST on actual login entry; check only exact target writes."""
import sys,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from reflection_deadline_beta102_browser import API as DeadlineAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'beta' in str(root) else 'https://example.invalid'
def aid(i):return f'21000000-0000-0000-0000-{i:012x}'
def cid(i):return f'22000000-0000-0000-0000-{i:012x}'
class API(DeadlineAPI):
 def __init__(self,role):
  super().__init__(role);self.states=set();self.writes=[];self.action='ok';self.roster_mode='ok';self.exact_mode='ok'
 def respond(self,r):
  p=urlsplit(r.request.url).path
  if p.endswith('/reflection_assignment_roster_052'):
   d=r.request.post_data_json
   if self.role!='coach':return r.fulfill(json=None)
   if d['p_team']!='fixture-team' or self.roster_mode=='null':return r.fulfill(json=None)
   if self.roster_mode=='denied':return r.fulfill(status=403,json={})
   a=d['p_athlete'];term=d['p_search']
   if not a:rows=[dict(id=aid(i),name='架空選手'+('同名' if i<3 else str(i))) for i in range(1,52)]
   else:
    rows=[dict(id=cid(i),name='架空コーチ'+('同名' if i<3 else str(i))+'（ID: '+cid(i)[-8:]+'）',assigned=(a,cid(i)) in self.states) for i in range(1,52)]
    rows.sort(key=lambda x:not x['assigned'])
   rows=[x for x in rows if term in x['name']]
   if a and len(term)==8 and term.isalnum():
    if self.exact_mode=='missing':rows=[]
    if self.exact_mode=='wrong':rows=[dict(id=cid(51),name='別のコーチ',assigned=False)]
   if self.roster_mode=='duplicate' and rows:rows=[rows[0],rows[0]]
   obj=dict(items=rows[:50],more=len(rows)>50)
   if self.roster_mode=='wrong':obj['team_id']='other'
   return r.fulfill(json=obj)
  if p.endswith('/reflection_assignment_save_052'):
   d=r.request.post_data_json;assert self.role=='coach' and d['p_team']=='fixture-team';self.writes.append(d);k=(d['p_athlete'],d['p_coach'])
   if self.action!='missing':
    if d['p_assigned']:self.states.add(k)
    else:self.states.discard(k)
   if self.action=='lost':self.exact_mode='missing';return r.fulfill(status=503,json={})
   if self.action=='missing':return r.fulfill(status=503,json={})
   return r.fulfill(json=True)
  return super().respond(r)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API(role)
 def route(r):
  u=urlsplit(r.request.url);f=root/(u.path.lstrip('/') or 'index.html')
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f.is_file() and f.parent==root and f'{u.scheme}://{u.netloc}'==base:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.set_default_timeout(10000);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#recordsTab49').click()
 n=p.locator('#reflectionCoach052' if role=='coach' else '[data-reflection052]').first;n.locator(':scope > summary').click()
 return p,a,n
def coach(b):
 p,a,n=mount(b,'coach');n.get_by_role('button',name='担当コーチを割り当てる').click()
 select=n.get_by_label('割当対象の選手');expect(n.get_by_text('50名を表示しています。選手名で絞り込んでください。')).to_be_visible()
 search=n.get_by_label('選手名で検索');find=n.get_by_role('button',name='選手を検索')
 search.fill('同名');find.click();expect(select.locator('option')).to_have_count(3);assert '00000001' in select.locator('option').nth(1).inner_text()
 select.select_option(aid(1));expect(n.get_by_text('50名を表示しています。氏名またはID末尾8桁で絞り込んでください。')).to_be_visible()
 cs=n.get_by_label('コーチ名またはID');cf=n.get_by_role('button',name='コーチを検索')
 cs.fill(cid(1)[-8:]);cf.click();add=n.get_by_role('button',name='担当に追加：架空コーチ同名（ID: 00000001）')
 expect(add).to_be_visible()
 a.exact_mode='wrong';add.click();expect(n.get_by_text('現在の担当設定を確認できません。保存せずに読み直します。')).to_be_visible();assert not a.writes
 a.exact_mode='ok';cf.click();add.click();expect(n.get_by_text('担当に追加しました。',exact=True)).to_be_visible();assert len(a.writes)==1 and a.writes[-1]['p_athlete']==aid(1)
 remove=n.get_by_role('button',name='担当から外す：架空コーチ同名（ID: 00000001）')
 a.action='lost';remove.click();expect(n.get_by_text('担当設定の保存結果を確認できません。',exact=False)).to_be_visible();assert len(a.writes)==2
 # Disappeared row cannot establish a successful removal.
 read=n.get_by_role('button',name='担当設定を読み直す');read.click();expect(n.get_by_text('担当設定を確認できませんでした。',exact=False)).to_be_visible()
 select.select_option(aid(2));expect(read).to_have_count(0);select.select_option(aid(1));expect(read).to_be_visible()
 p.locator('#homeTab45').click();p.locator('#recordsTab49').click();n.locator(':scope > summary').click();n.get_by_role('button',name='担当コーチを割り当てる').click();select.select_option(aid(1));expect(read).to_be_visible()
 a.exact_mode='ok';read.click();expect(n.get_by_text('現在の担当設定が選択内容と一致することを確認しました。')).to_be_visible();assert len(a.writes)==2
 cs.fill(cid(1)[-8:]);cf.click();a.action='missing';add.click();expect(n.get_by_text('担当設定の保存結果を確認できません。',exact=False)).to_be_visible()
 expect(add).to_be_disabled();read.click();expect(n.get_by_text('現在の担当設定は変更前と一致しています。',exact=False)).to_be_visible();expect(add).to_be_enabled();assert len(a.writes)==3
 for mode in ('denied','wrong','duplicate','null'):
  a.roster_mode=mode;cf.click();expect(add).to_have_count(0);expect(n.get_by_role('button',name='担当設定を読み直す')).to_have_count(0)
 a.roster_mode='ok';cf.click();expect(add).to_be_visible()
 # A new athlete search clears current selection even on failure.
 a.roster_mode='denied';find.click();expect(select).to_be_disabled();expect(add).to_have_count(0)
 a.roster_mode='ok';search.fill('同名');find.click();expect(select.locator('option')).to_have_count(3);expect(select).to_have_value('')
 select.select_option(aid(1));cs.fill(cid(1)[-8:]);cf.click();a.action='missing';add.click();expect(read).to_be_visible()
 p.locator('#manageTab45').click();p.locator('#logout20').click();p.locator('#email20').wait_for();login(p);p.locator('#recordsTab49').click();n.locator(':scope > summary').click();n.get_by_role('button',name='担当コーチを割り当てる').click();select.select_option(aid(1));expect(read).to_have_count(0);assert len(a.writes)==4
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS coach exact ID, 50/51 search, same names, committed/unknown removal, no resend, scope and failure')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def route(r):
  u=urlsplit(r.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort();raise AssertionError('external network')
 p.route('**/*',route);p.goto('https://fixture.invalid/demo-reflection-assignments-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 p.get_by_role('button',name='担当コーチを割り当てる').click();p.get_by_label('割当対象の選手').select_option(aid(1));p.get_by_role('button',name='担当に追加：架空コーチA（ID: 00000001）').click();expect(p.get_by_text('担当に追加しました。')).to_be_visible();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS disconnected demo')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']);coach(b);demo(b);b.close()
