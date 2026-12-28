"""Deadline UI at login entry with fake Auth/REST, plus disconnected demo."""
import sys,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'beta' in str(root) else 'https://example.invalid'
athlete='21000000-0000-0000-0000-000000000001'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.deadlines={};self.mode='ok';self.readmode='ok';self.writes=[];self.memo=set();self.version=1;self.reads=[];self.hold=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);p=u.path
  if p.endswith('/reflection_coach_assignments_052'):return r.fulfill(json=[{'athlete_id':athlete}] if 'athlete_id' not in q else [])
  if p.endswith('/athletes') and q.get('select')==['id,name'] and athlete in q.get('id',[''])[0]:return r.fulfill(json=[{'id':athlete,'name':'架空担当選手'}])
  if p.endswith('/reflection_assignment_roster_052'):return r.fulfill(json=None)
  if p.endswith('/reflection_records_052'):return r.fulfill(json=[])
  if p.endswith('/reflection_summary_052'):return r.fulfill(json={})
  if p.endswith('/reflection_load_052'):return r.fulfill(json=None)
  if p.endswith('/reflection_template_current_052'):
   d=r.request.post_data_json;return r.fulfill(json=dict(period=d['p_period'],version=self.version,enabled=True,fields=[dict(id='text',label='内容',type='text',mode='required')],metrics=[],feedbackEnabled=True,submissionMode='memo' if d['p_period'] in self.memo else 'submission'))
  if p.endswith('/reflection_deadline_load_052'):
   d=r.request.post_data_json;assert (d['p_athlete'] is None)==(self.role=='coach');k=(d['p_team'],d['p_period'],d['p_target']);self.reads.append(k);row=self.deadlines.get(k)
   if self.readmode=='denied':return r.fulfill(status=403,json={'code':'42501'})
   if self.readmode=='offline':return r.fulfill(status=503,json={})
   if self.readmode=='wrong':return r.fulfill(json=dict(dueOn='2026-12-20',remind=True,overdue=True,team_id='wrong'))
   if self.readmode=='malformed':return r.fulfill(json=dict(dueOn='2026-02-30',remind=True,overdue=True))
   return r.fulfill(json=row)
  if p.endswith('/reflection_deadline_save_052'):
   d=r.request.post_data_json;assert self.role=='coach';k=(d['p_team'],d['p_period'],d['p_target']);assert d['p_team']=='fixture-team';assert d['p_period'] not in self.memo;assert d['p_due'] or not d['p_remind'];self.writes.append(d)
   if self.mode=='missing':return r.fulfill(status=503,json={})
   if self.mode=='conflict':self.deadlines[k]=dict(dueOn='2026-12-30',remind=False,overdue=False);return r.fulfill(status=503,json={})
   self.deadlines[k]=dict(dueOn=d['p_due'],remind=d['p_remind'],overdue=d['p_due']<'2026-12-24') if d['p_due'] else None
   if self.mode=='lost_read':self.readmode='offline';return r.fulfill(status=503,json={})
   if self.mode=='lost':return r.fulfill(status=503,json={})
   if self.mode=='hold':self.hold=r;return
   return r.fulfill(json=True)
  return super().respond(r)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API(role)
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  f=root/(u.path.lstrip('/') or 'index.html')
  if f.is_file() and f.parent==root and f'{u.scheme}://{u.netloc}'==base:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.set_default_timeout(10000);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#recordsTab49').click()
 n=p.locator('#reflectionCoach052' if role=='coach' else '[data-reflection052]').first;n.locator(':scope > summary').click()
 return p,a,n
def coach(b):
 p,a,n=mount(b,'coach');period=n.get_by_label('集計する種類');target=n.get_by_label('集計対象',exact=True);day=n.get_by_label('提出期限（日本時間・当日中）');notify=n.get_by_role('checkbox',name='期限を過ぎた未提出選手にアプリ内通知を1回送る');save=n.get_by_role('button',name='期限設定を保存');read=n.get_by_role('button',name='期限を読み直す')
 target.fill('2026-12');expect(day).to_have_value('');expect(notify).to_be_disabled();expect(save).to_be_disabled()
 day.fill('2026-12-25');notify.check();target.fill('2026-11');expect(day).to_have_value('');target.fill('2026-12');expect(day).to_have_value('2026-12-25');expect(notify).to_be_checked()
 a.mode='missing';save.click();expect(n.get_by_text('期限設定の保存結果を確認できません。',exact=False)).to_be_visible();assert len(a.writes)==1
 read.click();expect(n.get_by_text('期限の設定は変更前と一致しています。',exact=False)).to_be_visible()
 n.get_by_role('button',name='保持した期限を戻して編集').click();expect(day).to_have_value('2026-12-25');expect(notify).to_be_checked()
 a.mode='lost_read';save.click();expect(n.get_by_text('期限設定の保存結果を確認できません。',exact=False)).to_be_visible();assert len(a.writes)==2
 for mode in ('denied','wrong','malformed'):
  a.readmode=mode;read.click();expect(n.get_by_text('期限設定を取得できませんでした。',exact=False)).to_be_visible();expect(day).to_have_count(0)
 a.readmode='ok';read.click();expect(n.get_by_text('現在の期限設定が選択内容と一致していることを確認しました。')).to_be_visible();expect(day).to_have_value('2026-12-25')
 # Competing update before POST is discovered and not overwritten.
 day.fill('2026-12-27');a.deadlines[('fixture-team','monthly','2026-12')]=dict(dueOn='2026-12-26',remind=False,overdue=False)
 save.click();expect(n.get_by_text('期限設定の保存結果を確認できません。',exact=False)).to_be_visible();assert len(a.writes)==2
 read.click();expect(n.get_by_text('別の期限設定が見つかりました。',exact=False)).to_be_visible();expect(n.get_by_role('button',name='保持した期限を戻して編集')).to_have_count(0)
 n.get_by_role('button',name='保持した期限を破棄').click();expect(day).to_have_value('2026-12-26')
 # Clear with lost response: null is not proof of the operation.
 day.fill('');expect(notify).to_be_disabled();a.mode='lost';save.click();expect(n.get_by_text('期限設定の保存結果を確認できません。',exact=False)).to_be_visible();read.click();expect(n.get_by_text('現在取得できる期限はありません。解除処理の結果は確定できません。')).to_be_visible();assert len(a.writes)==3
 n.get_by_role('button',name='保持した期限を破棄').click();expect(day).to_have_value('');expect(save).to_be_disabled()
 a.mode='ok';day.fill('2026-12-28');notify.check();save.click();expect(n.get_by_text('期限設定を保存しました。')).to_be_visible();n.get_by_role('button',name='期限なしにする').click();expect(day).to_have_value('');expect(notify).not_to_be_checked();save.click();expect(n.get_by_text('期限設定を解除しました。')).to_be_visible();assert len(a.writes)==5
 # Mode-specific control and same-session scopes; no automatic resends.
 day.fill('2026-12-29');period.select_option('annual');expect(day).to_have_value('');day.fill('2027-04-02');period.select_option('monthly');target.fill('2026-12');expect(day).to_have_value('2026-12-29')
 p.locator('#homeTab45').click();p.locator('#recordsTab49').click();n.locator(':scope > summary').click();target.fill('2026-12');expect(day).to_have_value('2026-12-29')
 p.locator('#team21').select_option('fixture-other-team');expect(day).to_have_count(0);n.locator(':scope > summary').click();target.fill('2026-12');expect(day).to_have_value('')
 p.locator('#team21').select_option('fixture-team');expect(day).to_have_count(0);n.locator(':scope > summary').click();target.fill('2026-12');expect(day).to_have_value('2026-12-29')
 # A delayed write belongs to the original target even after switching.
 a.mode='hold';save.click();expect(save).to_be_disabled()
 for _ in range(100):
  if a.hold is not None:break
  p.wait_for_timeout(20)
 assert a.hold is not None;target.fill('2026-11');expect(day).to_have_value('');a.hold.fulfill(json=True)
 target.fill('2026-12');expect(day).to_have_value('2026-12-29');expect(n.get_by_text('現在の期限設定が選択内容と一致していることを確認しました。')).to_be_visible()
 day.fill('2026-12-31')
 a.memo.add('annual');period.select_option('annual');expect(n.get_by_text('この種類はメモのみです。提出状況はありません。')).to_be_visible();expect(save).to_have_count(0);assert len(a.writes)==6
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();p.locator('#email20').wait_for();login(p);p.locator('#recordsTab49').click();n.locator(':scope > summary').click();target.fill('2026-12');expect(day).to_have_value('2026-12-29');p.close();print('PASS coach: 6 scoped writes, missing/committed/unknown clear, preflight, malformed/403, retained per target/team/tab, logout and memo')
def student(b):
 p,a,n=mount(b,'athlete');target=n.get_by_label('対象月');target.fill('2026-12');a.deadlines[('fixture-team','monthly','2026-12')]=dict(dueOn='2026-12-23',remind=True,overdue=True)
 n.get_by_role('button',name='振り返りを開く').click();expect(n.get_by_text('提出期限：2026/12/23（日本時間・当日中）。期限を過ぎていますが、提出できます。')).to_be_visible();expect(n.get_by_role('button',name='提出する')).to_be_enabled()
 a.readmode='offline';n.get_by_role('button',name='振り返りを開く').click();expect(n.get_by_text('提出期限を取得できませんでした。',exact=False)).to_be_visible();expect(n.get_by_role('button',name='下書き保存')).to_be_enabled()
 a.readmode='ok';n.get_by_role('button',name='期限を読み直す').click();expect(n.get_by_text('提出期限：2026/12/23',exact=False)).to_be_visible()
 count=len(a.reads);a.memo.add('monthly');n.get_by_role('button',name='振り返りを開く').click();expect(n.get_by_role('button',name='メモを保存')).to_be_visible();expect(n.get_by_text('提出期限：2026/12/23',exact=False)).to_have_count(0);assert len(a.reads)==count;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS athlete: JST overdue advisory, retry without blocking save, memo no deadline')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def route(r):
  u=urlsplit(r.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort();raise AssertionError('External network from demo')
 p.route('**/*',route);p.goto('https://fixture.invalid/demo-reflection-deadline-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 p.get_by_label('提出期限（日本時間・当日中）').fill('2026-12-23');p.get_by_role('checkbox').check();p.locator('#outcome').select_option('lost');p.get_by_role('button',name='期限設定を保存').click();expect(p.get_by_text('現在の期限設定が選択内容と一致していることを確認しました。')).to_be_visible();expect(p.locator('#athlete')).to_contain_text('期限を過ぎていますが、提出できます。');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS local demo, no external network')
if __name__=="__main__":
 with sync_playwright() as playwright:
  b=playwright.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox','--disable-dev-shm-usage']);coach(b);student(b);demo(b);b.close()
