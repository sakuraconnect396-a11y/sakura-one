"""Actual beta contact entry; all network intercepted with synthetic Auth/REST."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'beta' in str(root) else 'https://example.invalid'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.read_fail=0;self.dup=False;self.reverse=False;self.wrong=False;self.hold=False;self.held=None;self.posts=[];self.delivered=False
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_notes_052':
   if q.get('select')==['audience']:return route.fulfill(status=400,json={'code':'42703'})
   return route.fulfill(json=[])
  if u.path=='/rest/v1/rpc/team_poll_list_052':return route.fulfill(json=[])
  if u.path=='/rest/v1/rpc/team_messages_list_052':
   d=route.request.post_data_json;team=d['p_team'];assert team in self.athletes
   if self.read_fail:
    status=self.read_fail;self.read_fail=0;return route.fulfill(status=status,json={'code':'42501' if status==403 else '503'})
   if self.hold:self.held=route;return
   def row(i):
    return dict(id=f'm-{i:03}',role='coach',label='架空コーチ',body=f'架空の連絡 {i}'+('LongUnbrokenText'*40 if i==65 else ''),mine=False,revision=2 if i==65 else 1,sentAt=f'2026-12-19T16:30:00.{i:06}Z')
   if team!='fixture-team':return route.fulfill(json=[dict(row(65),id='other',body='別チームの連絡')])
   start=65
   if 'p_cursor' in d:
    start=int(d['p_cursor'][2:])-1;assert d['p_before']==f'2026-12-19T16:30:00.{start+1:06}Z'
    if self.dup:self.dup=False;start+=1
   rows=[row(i) for i in range(start,max(0,start-31),-1)]
   if self.reverse:self.reverse=False;rows.reverse()
   if self.wrong:self.wrong=False;rows[0]['team_id']='wrong-team'
   if self.delivered and 'p_cursor' not in d:
    last=self.posts[-1];rows=[dict(id=last['p_id'],role=self.role,label=last['p_label'],body=last['p_body'],mine=True,revision=1,sentAt='2026-12-20T16:30:00Z')]+rows[:30]
   return route.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/team_messages_write_052':
   d=route.request.post_data_json;assert d['p_action']=='send' and d['p_team']=='fixture-team';self.posts.append(d)
   return route.fulfill(status=503,json={})
  return super().respond(route)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API(role)
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(route)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort()
 p.route('**/*',intercept);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#contactTab49').click()
 chat=p.locator('#teamChat052');chat.locator('summary').first.click();return p,a,chat
def test(b,role):
 p,a,n=mount(b,role);cards=n.locator('article');refresh=n.get_by_role('button',name='チャットを読み直す')
 expect(cards).to_have_count(30);expect(cards.first.locator('time')).to_have_text('2026年12月20日 01:30');expect(cards.first.get_by_text('編集済み',exact=False)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 more=n.get_by_role('button',name='以前のメッセージを読む');more.press('Enter');expect(cards).to_have_count(60);expect(cards.nth(30)).to_be_focused();more.click();expect(cards).to_have_count(65)
 refresh.click();expect(cards).to_have_count(30);a.dup=True;more.click();expect(cards).to_have_count(0);expect(n.get_by_text('メッセージを読み込めませんでした。',exact=False)).to_be_visible();expect(n.get_by_role('button',name='チーム全体に送信')).to_be_hidden()
 refresh.click();expect(cards).to_have_count(30);a.read_fail=403;refresh.click();expect(cards).to_have_count(0);expect(n.get_by_text('チャットを表示できません。',exact=False)).to_be_visible()
 refresh.click();expect(cards).to_have_count(30);a.read_fail=503;refresh.click();expect(cards).to_have_count(0);expect(n.get_by_text('メッセージを読み込めませんでした。',exact=False)).to_be_visible()
 refresh.click();expect(cards).to_have_count(30)
 for invalid in ['reverse','wrong']:
  setattr(a,invalid,True);refresh.click();expect(cards).to_have_count(0);refresh.click();expect(cards).to_have_count(30)
 # Existing fictional sender only: unknown response, no automatic resend; exact ID readback.
 n.get_by_label('メッセージ',exact=True).fill('架空の送信内容');n.get_by_role('button',name='チーム全体に送信').click();expect(n.get_by_text('送信結果がまだ確認できません。',exact=False)).to_be_visible();assert len(a.posts)==1
 n.get_by_label('メッセージ',exact=True).fill('別の未送信内容');n.get_by_role('button',name='同じメッセージを再送する').click();expect(n.get_by_text('先に未確認の送信内容を確認してください。',exact=False)).to_be_visible();assert len(a.posts)==1
 p.locator('#recordsTab49').click();expect(cards).to_have_count(0);p.locator('#contactTab49').click();n.locator('summary').first.click();expect(n.get_by_text('送信結果がまだ確認できません。',exact=False)).to_be_visible()
 a.delivered=True;refresh.click();expect(n.get_by_text('送信したメッセージを履歴で確認しました。')).to_be_visible();expect(cards.first.get_by_text('架空の送信内容')).to_be_visible();expect(n.get_by_label('メッセージ',exact=True)).to_have_value('');assert len(a.posts)==1
 # Held old response cannot render after switching teams or tabs.
 select=p.locator('#teamNotes052').locator(':scope > label > select');other=[x for x in a.athletes if x!='fixture-team'][0]
 a.hold=True;refresh.click();expect(n.get_by_text("メッセージを読み込んでいます…",exact=True)).to_be_visible()
 a.hold=False;select.select_option(other);n.locator('summary').first.click();expect(n.get_by_text('別チームの連絡')).to_be_visible();assert a.held
 a.held.fulfill(json=[dict(id='old',role='coach',body='旧応答',mine=False,revision=1,sentAt='2026-12-19T16:30:00Z')]);expect(n.get_by_text('旧応答')).to_have_count(0)
 a.hold=True;refresh.click();expect(n.get_by_text("メッセージを読み込んでいます…",exact=True)).to_be_visible()
 p.locator('#recordsTab49').click();expect(cards).to_have_count(0);a.held.fulfill(json=[]);a.hold=False
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(cards).to_have_count(0);assert len(a.posts)==1;p.close()
 print('PASS '+role+' 65 messages, JST, 320px125%, 30-page focus, duplicate/403/503 clear/recovery, send readback no auto resend, old-team/tab/logout delay')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def mock(route):
  u=urlsplit(route.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return route.fulfill(path=f)
  route.abort();raise AssertionError('unexpected demo network')
 p.route('**/*',mock);p.goto('https://fixture.invalid/demo-parent-team-chat-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 n=p.locator('#teamChat052');expect(n.locator('article')).to_have_count(30);expect(n.get_by_text('ここでは以前のメッセージだけ読めます。',exact=False)).to_be_visible();expect(n.get_by_role('button',name='チーム全体に送信')).to_be_hidden()
 expect(n.get_by_role('button',name='メッセージを取り下げ')).to_have_count(0)
 n.get_by_role('button',name='以前のメッセージを読む').click();expect(n.locator('article')).to_have_count(31)
 p.get_by_role('button',name='次の読み込みで通信切れを試す').click();n.get_by_role('button',name='チャットを読み直す').click();expect(n.locator('article')).to_have_count(0);expect(n.get_by_role('button',name='チーム全体に送信')).to_be_hidden()
 n.get_by_role('button',name='チャットを読み直す').click();expect(n.locator('article')).to_have_count(30);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close()
def new_demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def mock(route):
  u=urlsplit(route.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return route.fulfill(path=f)
  route.abort();raise AssertionError('unexpected demo network')
 p.route('**/*',mock);p.goto('https://fixture.invalid/demo-team-chat-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 n=p.locator('#teamChat052')
 for role in ['athlete','parent','coach']:
  p.locator('#role').select_option(role)
  expect(n.locator('article')).to_have_count(30);expect(n.get_by_role('button',name='チーム全体に送信')).to_be_hidden()
  n.get_by_role('button',name='以前のメッセージを読む').click();expect(n.locator('article')).to_have_count(60)
  n.get_by_role('button',name='以前のメッセージを読む').click();expect(n.locator('article')).to_have_count(65)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.close()
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  test(b,'parent');test(b,'athlete');test(b,'coach');demo(b);new_demo(b)
print('PASS nonparent and read-only demo')
