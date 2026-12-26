"""Original beta87 parent entry, now unified for all roles in beta94. Fictional Auth/REST only."""
import os,sys,re
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve();base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if "const base='https://ueyiqauadzsghsvwchhj.supabase.co'" in (root/'index.html').read_text() else 'https://example.invalid'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.posts=[];self.read=set();self.error=0;self.invalid=None;self.empty=False;self.hold=False;self.held=None;self.hold_mark=False;self.held_mark=None;self.foreign_exact=False;self.exact=[];self.ids=[f'notice-{i:03}' for i in range(105,0,-1)]
  self.unread={self.ids[0],self.ids[1],'notice-004','notice-003'}
 def timestamp(self,id):
  i=int(id[-3:])
  return '2026-12-20T15:05:00.'+('000003' if i==105 else '000002' if i>=60 else '000001')+'+00:00'
 def row(self,id):
  return dict(id=id,user_id='fixture-user',title='架空通知 '+id[-3:],body='長い架空通知。'*50 if id==self.ids[0] else '本文',created_at=self.timestamp(id),teams={'name':'架空チーム'},read_at='2026-12-21T00:00:00Z' if id in self.read or id not in self.unread else None)
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/notifications':
   assert route.request.method=='GET' and q['user_id']==['eq.fixture-user']
   if 'id' in q:
    match=q['id'][0];ids=[match[3:]] if match.startswith('eq.') else match.removeprefix('in.(').removesuffix(')').split(',')
    assert q['select']==['id,user_id,read_at'] and q['limit']==[str(len(ids))]
    self.exact.extend(ids);rows=[{k:self.row(id)[k] for k in ['id','user_id','read_at']} for id in ids if id in self.ids and not self.empty]
    if self.foreign_exact and rows:rows[0]['user_id']='other-user';self.foreign_exact=False
    return route.fulfill(json=rows)
   assert q['limit']==['51'] and q['order']==['created_at.desc,id.desc'] and 'user_id' in q['select'][0]
   if self.error:
    code=self.error;self.error=0;return route.fulfill(status=code,json={'code':'42501' if code==403 else '503'})
   start=0
   if 'or' in q:
    cursor=q['or'][0].split('id.lt.')[-1].rstrip('))');start=self.ids.index(cursor)+1
    expected='(created_at.lt.'+self.timestamp(cursor)+',and(created_at.eq.'+self.timestamp(cursor)+',id.lt.'+cursor+'))';assert q['or']==[expected],q
   rows=[] if self.empty else [self.row(id) for id in self.ids[start:start+51]]
   if self.invalid:
    if self.invalid=='duplicate':rows[1]=dict(rows[0])
    if self.invalid=='boundary':rows=rows[1:]
    if self.invalid=='foreign':rows[0]['user_id']='other-user'
    if self.invalid=='order':rows[0],rows[1]=rows[1],rows[0]
    if self.invalid=='timestamp':rows[0]['created_at']='2026-02-30T00:00:00Z'
    if self.invalid=='empty':rows=[]
    self.invalid=None
   if self.hold:self.held=(route,rows);return
   return route.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/mark_notification_read':
   id=route.request.post_data_json['p_notification_id'];self.posts.append(id)
   assert route.request.method=='POST' and id in self.unread
   if id==self.ids[0]:return route.fulfill(status=503,json={})
   self.read.add(id)
   if self.hold_mark:self.held_mark=route;return
   if id=='notice-004':return route.fulfill(status=503,json={})
   return route.fulfill(json=True)
  return super().respond(route)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API(role)
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):
   if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return route.fulfill(json=[])
   return a.respond(route)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort()
 p.route('**/*',intercept);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#contactTab49').click();return p,a
def test(b,role):
 p,a=mount(b,role);n=p.locator('#notices48');cards=n.locator('article');more=n.get_by_role('button',name='前の通知をさらに表示');refresh=n.get_by_role('button',name='通知を読み直す')
 expect(n.locator('summary').first).to_contain_text('あなた宛ての通知');
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50);expect(n.locator('summary').first).to_contain_text('未読 2件')
 first=cards.first;expect(first.locator('time')).to_have_text('2026年12月21日 00:05')
 # Compact cards: unread and read badges are visible beside titles, and
 # fully read short messages no longer waste a separate status paragraph.
 expect(first.locator('.notice-badge-v124')).to_have_text('未読')
 expect(cards.nth(2).locator('.notice-badge-v124')).to_have_text('既読')
 assert first.get_attribute('data-unread')=='true'
 assert cards.nth(2).get_attribute('data-unread')=='false'
 assert cards.nth(2).bounding_box()['height']<=155
 assert cards.nth(2).locator('h3').bounding_box()['y']==cards.nth(2).locator('.notice-badge-v124').bounding_box()['y']

 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 first.get_by_label('全文を読む：架空通知 105').click();expect(first.locator('details p')).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 jump=p.get_by_role('button',name='チームのお知らせへ')
 if role=='parent':
  if jump.is_visible():jump.click();expect(p.locator('#teamNotes052 h2').first).to_be_focused()
  expect(p.locator('#teamNotes052 h2').first).to_have_text('チームからのお知らせ')
 else:expect(jump).to_be_hidden()
 # Failed continuation must clear all earlier cards, including an unexpected empty result.
 for code in [503,403]:
  a.error=code;more.click();expect(cards).to_have_count(0);expect(n.get_by_text('通知を表示できません。' if code==403 else '通知を読み込めませんでした。',exact=False)).to_be_visible();refresh.click();expect(cards).to_have_count(50)
 for shape in ['duplicate','boundary','foreign','order','timestamp','empty']:
  a.invalid=shape;more.click();expect(cards).to_have_count(0);expect(n.get_by_text('通知を読み込めませんでした。',exact=False)).to_be_visible();refresh.click();expect(cards).to_have_count(50)
 more.click();expect(cards).to_have_count(100);expect(cards.nth(50).locator('h3')).to_be_focused();more.click();expect(cards).to_have_count(105);expect(more).to_have_count(0)
 checkbox=n.get_by_role('checkbox',name='未読だけ表示');checkbox.check();expect(n.locator('article:visible')).to_have_count(4)
 # Earlier page lost response, readback by exact ID at refresh without scrolling or resending.
 n.get_by_role('button',name='既読にする：架空通知 004').click();expect(n.get_by_text('既読にできたか確認できません。',exact=False)).to_be_visible();refresh.click();expect(cards).to_have_count(50);assert 'notice-004' in a.exact;expect(checkbox).to_be_checked();assert a.posts==['notice-004']
 mark=n.get_by_role('button',name='既読にする：架空通知 105');mark.click();expect(first.get_by_text('既読にできたか確認できません。',exact=False)).to_be_visible();expect(mark).to_be_disabled();assert a.posts==['notice-004',a.ids[0]]
 a.error=503;refresh.click();expect(n.get_by_text('通知を読み込めませんでした。',exact=False)).to_be_visible();refresh.click();expect(mark).to_be_disabled();expect(checkbox).to_be_checked()
 # Older response while switching tabs cannot restore notifications; lock survives same login.
 p.locator('#recordsTab49').click();expect(cards).to_have_count(0);p.locator('#contactTab49').click();
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(mark).to_be_disabled()
 a.read.add(a.ids[0]);refresh.click();expect(n.locator('article:visible')).to_have_count(1);expect(mark).to_have_count(0)
 n.get_by_role('button',name='既読にする：架空通知 104').click();expect(n.locator('article:visible')).to_have_count(0);assert a.posts==['notice-004',a.ids[0],a.ids[1]] and a.ids[1] in a.exact
 checkbox.uncheck();more.click();expect(cards).to_have_count(100);more.click();expect(cards).to_have_count(105);expect(cards.filter(has_text='架空通知 004').get_by_text('既読',exact=True)).to_be_visible()
 # Foreign-user exact-ID result is never rendered, and no second write occurs.
 a.foreign_exact=True;n.get_by_role('button',name='既読にする：架空通知 003').click();expect(cards).to_have_count(0);expect(n.get_by_text('通知を表示できません。',exact=False)).to_be_visible();assert a.posts[-1]=='notice-003'
 refresh.click();expect(cards).to_have_count(50);assert 'notice-003' in a.exact
 # A delayed committed write after navigation is reconciled by a scoped read only.
 a.unread.add('notice-002');more.click();expect(cards).to_have_count(100);more.click();expect(cards).to_have_count(105);a.hold_mark=True
 n.get_by_role('button',name='既読にする：架空通知 002').click();expect(n.get_by_text('既読を登録しています…',exact=True)).to_be_visible();a.hold_mark=False
 p.locator('#recordsTab49').click();expect(cards).to_have_count(0);p.locator('#contactTab49').click();
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50);assert 'notice-002' in a.exact and a.posts.count('notice-002')==1
 a.held_mark.fulfill(json=True);expect(cards).to_have_count(50)
 # Late page after navigation and again after logout, even with same fixture login.
 a.hold=True;more.click();expect(n.get_by_role('button',name='読み込み中…')).to_be_visible();a.hold=False;p.locator('#recordsTab49').click();expect(cards).to_have_count(0);r,rows=a.held;r.fulfill(json=rows);p.locator('#homeTab45').click();expect(cards).to_have_count(50);p.locator('#contactTab49').click();
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50)
 a.hold=True;more.click();expect(n.get_by_role('button',name='読み込み中…')).to_be_visible();a.hold=False;p.locator('#manageTab45').click();p.locator('#logout20').click();expect(cards).to_have_count(0);r,rows=a.held
 login(p);p.locator('#contactTab49').click();
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50);r.fulfill(json=rows);expect(cards).to_have_count(50);expect(checkbox).not_to_be_checked();assert len(a.posts)==5
 a.empty=True;refresh.click();expect(n.get_by_text('あなた宛ての通知はまだありません。',exact=False)).to_be_visible();expect(cards).to_have_count(0)
 p.close();print('PASS',role,'105 notices, microsecond keyset, same-time boundary, scoped/403/503/empty/duplicate/invalid page clear, unread/older exact readback, foreign exact, tabs/logout, JST, 320px125%')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def mock(route):
  u=urlsplit(route.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort();raise AssertionError('unexpected demo network')
 p.route('**/*',mock);p.goto('https://fixture.invalid/demo-parent-inbox-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 p.get_by_role('button',name='チームからの連絡を開く').click();p.get_by_role('button',name='既読のあと通信が切れた場合を試す').click();p.get_by_role('button',name='既読にする：振替申請が承認されました').click()
 expect(p.get_by_text('既読にできたか確認できません。',exact=False)).to_be_visible();p.get_by_role('button',name='通知を読み直す').click();p.get_by_role('button',name='前の通知をさらに表示').click();expect(p.locator('article')).to_have_count(3)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close()
def all_demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def mock(route):
  u=urlsplit(route.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort();raise AssertionError('unexpected demo network')
 p.route('**/*',mock);p.goto('https://fixture.invalid/demo-notification-inbox-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 cards=p.locator('article');more=p.get_by_role('button',name='前の通知をさらに表示')
 for role,title in [('athlete','練習メニューが更新されました'),('coach','選手から欠席の連絡があります'),('parent','振替申請が承認されました')]:
  p.get_by_label('画面を選択').select_option(role);expect(cards).to_have_count(50);expect(cards.first.get_by_role('heading')).to_have_text(title);more.click();expect(cards).to_have_count(100);more.click();expect(cards).to_have_count(105)
  p.get_by_role('button',name='既読のあと通信が切れた場合を試す').click();p.get_by_role('button',name='既読にする：'+title).click();expect(p.get_by_text('既読にできたか確認できません。',exact=False)).to_be_visible();p.get_by_role('button',name='通知を読み直す').click();expect(cards.first.get_by_text('既読',exact=True)).to_be_visible();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.close();print('PASS all-role no-network demo')
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  for role in ['parent','athlete','coach']:test(b,role)
  demo(b);all_demo(b)
print('PASS original parent demo')
