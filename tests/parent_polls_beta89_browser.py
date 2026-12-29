"""Actual beta login entry, isolated fictional Auth/REST only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'sakura-one-beta.sproutingchicory65.chatgpt.site' in (root/'index.html').read_text() else 'https://example.invalid'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.posts=[];self.choices={};self.mode='unknown';self.read_fail=0;self.dup=False;self.held=None;self.closes=[];self.closed=False;self.close_mode='unknown';self.creates=[];self.created=[];self.create_mode='unknown';self.wrong_order=False;self.bad_scope=False;self.bad_totals=False;self.bad_options=False
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert route.request.method=='POST' and route.request.post_data_json.get('p_kind')=='profiles';return route.fulfill(json=[])
  if u.path=='/rest/v1/team_notes_052':
   if q.get('select')==['audience']:return route.fulfill(status=400,json={'code':'42703'})
   return route.fulfill(json=[])
  if u.path=='/rest/v1/rpc/team_poll_list_052':
   d=route.request.post_data_json;team=d['p_team'];assert team in self.athletes
   if self.read_fail:
    status=self.read_fail;self.read_fail=0;return route.fulfill(status=status,json={'code':'42501' if status==403 else '503'})
   def row(i):
    closed=i in (64,63) or i==65 and self.closed;return dict(id=f'p-{i:03}',title=f'架空投票 {i}',deadline='2026-12-23T15:00:00Z',createdAt='2026-12-18T01:05:00.'+('000003' if i>=36 else '000002' if i==35 else '000001')+'Z',closed=closed,multiple=i==65,myChoices=self.choices.get((team,i),[]),options=['土曜日','日曜日','長い選択肢'+'LongText'*30],totals=[4,2,1] if i==63 else None)
   start=65
   if 'p_cursor' in d:
    start=int(d['p_cursor'][2:])-1;assert d['p_before']==row(start+1)['createdAt']
    if self.dup:self.dup=False;start+=1
   rows=[row(i) for i in range(start,max(0,start-31),-1)] if team=='fixture-team' else [row(65)]
   if self.created and team=='fixture-team' and 'p_cursor' not in d:rows=(self.created+rows)[:31]
   if self.wrong_order:self.wrong_order=False;rows[0],rows[1]=rows[1],rows[0]
   if self.bad_scope:self.bad_scope=False;rows[0]['team_id']='wrong-team'
   if self.bad_totals:self.bad_totals=False;rows[0]['totals']=[1,0,0]
   if self.bad_options:self.bad_options=False;rows[0]['myChoices']=[99]
   return route.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/team_poll_vote_052':
   d=route.request.post_data_json;self.posts.append(d);assert self.role in ('parent','athlete','coach') and d['p_poll']=='p-065'
   if self.mode=='unknown':return route.fulfill(status=503,json={})
   if self.mode=='rejected':return route.fulfill(status=403,json={'code':'42501'})
   if self.mode=='hold':self.held=route;return
   self.choices[(d['p_team'],65)]=d['p_choices'];return route.fulfill(json=True)
  if u.path=='/rest/v1/rpc/team_poll_close_052':
   d=route.request.post_data_json;assert self.role=='coach' and d['p_poll']=='p-065' and 'p_choices' not in d;self.closes.append(d)
   if self.close_mode=='rejected':return route.fulfill(status=403,json={'code':'42501'})
   if self.close_mode=='ok':self.closed=True;return route.fulfill(json=True)
   return route.fulfill(status=503,json={})
  if u.path=='/rest/v1/rpc/team_poll_create_052':
   d=route.request.post_data_json;assert self.role=='coach' and d['p_team']=='fixture-team';self.creates.append(d)
   row=dict(id='created-'+str(len(self.creates)),title=d['p_title'],createdAt='2026-12-24T00:00:00.000001Z',deadline=d['p_deadline'],closed=False,multiple=d['p_multi'],myChoices=[],options=d['p_options'],totals=None)
   self.created.insert(0,row)
   if self.create_mode=='unknown':return route.fulfill(status=503,json={})
   return route.fulfill(json=row['id'])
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
 p.route('**/*',intercept);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#contactTab49').click();return p,a
def test(b):
 p,a=mount(b,'parent');n=p.locator('#teamPolls052');cards=n.locator('article');first=cards.filter(has=p.get_by_role('heading',name='架空投票 65',exact=True))
 refresh=n.get_by_role('button',name='投票の状況を確認する');send=first.get_by_role('button',name='回答を送信する',exact=True)
 expect(cards).to_have_count(30);expect(first.get_by_text('まだ回答していません')).to_be_visible();expect(first.get_by_text('回答期限：2026年12月23日',exact=False)).to_be_visible()
 expect(cards.filter(has=p.get_by_role('heading',name='架空投票 64',exact=True)).get_by_text('回答が3人未満のため、結果は表示されません。')).to_be_visible()
 expect(cards.filter(has=p.get_by_role('heading',name='架空投票 63',exact=True)).get_by_text('土曜日：4票')).to_be_visible()
 assert first.locator('label').first.bounding_box()['height']>=44
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 first.get_by_text('土曜日',exact=True).click();first.get_by_text('日曜日',exact=True).click();expect(first.get_by_text('この選択はまだ送信されていません。')).to_be_visible();send.click()
 expect(first.get_by_text('回答が反映されたか確認できません。',exact=False)).to_be_visible();expect(send).to_be_disabled();assert len(a.posts)==1
 a.read_fail=503;refresh.click();expect(cards).to_have_count(0);expect(n.get_by_text('投票を読み込めませんでした。',exact=False)).to_be_visible()
 refresh.click();expect(send).to_be_disabled();send.evaluate('b=>b.form.requestSubmit()');assert len(a.posts)==1
 # Same ID in a different team is not locked. Switch back preserves original pending.
 select=p.locator('#teamNotes052').get_by_label('表示するチーム');other=[x for x in a.athletes if x!='fixture-team'][0]
 select.select_option(other);expect(cards).to_have_count(1);expect(send).to_be_enabled();select.select_option('fixture-team');expect(cards).to_have_count(30);expect(send).to_be_disabled()
 p.locator('#recordsTab49').click();expect(cards).to_have_count(0);p.locator('#contactTab49').click();expect(send).to_be_disabled()
 a.read_fail=403;refresh.click();expect(cards).to_have_count(0);expect(n.get_by_text('投票を見る権限を確認できません。',exact=False)).to_be_visible()
 refresh.click();expect(send).to_be_disabled();a.choices[('fixture-team',65)]=[1];refresh.click();expect(first.get_by_role('button',name='回答の変更を送信する')).to_be_disabled()
 a.choices[('fixture-team',65)]=[2,1];refresh.click();change=first.get_by_role('button',name='回答の変更を送信する');expect(change).to_be_enabled();assert len(a.posts)==1
 # 65 rows; duplicate continuation fails closed and reload restores the list.
 more=n.get_by_role('button',name='続きの投票を表示');a.dup=True;more.click();expect(cards).to_have_count(0);refresh.click();expect(cards).to_have_count(30)
 more.click();expect(cards).to_have_count(60);more.click();expect(cards).to_have_count(65)
 a.mode='rejected';first.get_by_text('日曜日',exact=True).click();change.click();expect(cards).to_have_count(0);expect(n.get_by_text('投票を表示できません。',exact=False)).to_be_visible();refresh.click();expect(change).to_be_enabled();assert len(a.posts)==2
 # Delayed response after changing tabs, exact read only; no duplicate.
 a.mode='hold';first.get_by_text('日曜日',exact=True).click();change.click();p.wait_for_function("document.querySelector('[data-poll-pending]').textContent.includes('送信しています')")
 p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(change).to_be_disabled();assert a.held
 a.choices[('fixture-team',65)]=a.posts[-1]['p_choices'];a.held.fulfill(status=503,json={});refresh.click();expect(change).to_be_enabled();assert len(a.posts)==3
 a.mode='ok';p.once('dialog',lambda d:d.accept());first.get_by_role('button',name='回答を取り消す').click();expect(send).to_be_enabled();assert len(a.posts)==4
 a.mode='unknown';first.get_by_text('土曜日',exact=True).click();send.click();expect(send).to_be_disabled()
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(cards).to_have_count(0);login(p);p.locator('#contactTab49').click();expect(send).to_be_enabled();assert len(a.posts)==5
 p.close();print('PASS parent 65 polls, independent team IDs, lost response/read errors/mismatch/no resend across tab/team, delayed response, rejection, cancel, logout, anonymous results, 320px125%')
def role(b,r):
 p,a=mount(b,r);p.on('dialog',lambda d:d.accept());n=p.locator('#teamPolls052');cards=n.locator('article');first=cards.filter(has=p.get_by_role('heading',name='架空投票 65',exact=True))
 refresh=n.get_by_role('button',name='投票を更新');expect(n.get_by_role('heading',name='チーム投票')).to_be_visible();expect(cards).to_have_count(30)
 send=first.get_by_role('button',name='回答を送信する',exact=True);expect(send).to_be_visible();expect(first.get_by_text('まだ回答していません')).to_be_visible();expect(first.get_by_text('回答期限：2026年12月23日',exact=False)).to_be_visible()
 first.get_by_text('土曜日',exact=True).click();send.click();expect(send).to_be_disabled();expect(first.get_by_text('回答が反映されたか確認できません。',exact=False)).to_be_visible()
 refresh.click();expect(send).to_be_disabled();a.choices[('fixture-team',65)]=[1];refresh.click();change=first.get_by_role('button',name='回答の変更を送信する');expect(change).to_be_enabled();assert len(a.posts)==1
 if r=='coach':
  create=n.get_by_text('新しい投票を作る',exact=True);create.click();title=n.get_by_label('投票タイトル')
  title.fill('架空の未保存');n.get_by_label('選択肢（1行に1つ、2〜10件）').fill('朝\n夜');n.get_by_label('締切日（日本時間・当日中）').fill('2099-06-01')
 else:expect(n.get_by_text('新しい投票を作る')).to_have_count(0)
 more=n.get_by_role('button',name='続きの投票を表示');more.press('Enter');expect(cards).to_have_count(60);expect(n.get_by_role('heading',name='架空投票 35',exact=True)).to_be_focused();more.click();expect(cards).to_have_count(65);expect(n.get_by_text('65件の投票を表示中',exact=True)).to_be_visible()
 refresh.click();expect(cards).to_have_count(30)
 if r=='coach':expect(title).to_have_value('架空の未保存')
 for name in ('bad_scope','bad_totals','bad_options'):
  setattr(a,name,True);refresh.click();expect(cards).to_have_count(0);refresh.click();expect(cards).to_have_count(30)
 a.wrong_order=True;more.click();expect(cards).to_have_count(0);refresh.click();expect(cards).to_have_count(30)
 a.read_fail=403;more.click();expect(cards).to_have_count(0);refresh.click();expect(cards).to_have_count(30)
 if r=='coach':
  close=first.get_by_role('button',name='投票を締め切る');close.click();expect(close).to_be_disabled();expect(first.get_by_text('締切の状態を確認できません。',exact=False)).to_be_visible();refresh.click();expect(close).to_be_disabled();a.closed=True;refresh.click();expect(first.get_by_text('締め切りました')).to_be_visible();expect(close).to_have_count(0);assert len(a.closes)==1
  expect(title).to_have_value('架空の未保存');submit=n.get_by_role('button',name='匿名投票を掲載');submit.click();expect(n.get_by_role('heading',name='架空の未保存',exact=True)).to_be_visible();expect(submit).to_be_disabled();expect(n.get_by_text('掲載結果を確認できません。',exact=False)).to_be_visible()
  refresh.click();expect(submit).to_be_disabled();expect(title).to_have_value('架空の未保存');n.get_by_role('button',name='一覧を確認したので入力を破棄').click();expect(submit).to_be_enabled();expect(title).to_have_value('');assert len(a.creates)==1
  title.fill('架空の正常掲載');n.get_by_label('選択肢（1行に1つ、2〜10件）').fill('朝\n夜');n.get_by_label('締切日（日本時間・当日中）').fill('2099-06-01');a.create_mode='ok';submit.click();expect(n.get_by_role('heading',name='架空の正常掲載',exact=True)).to_be_visible();create.click();expect(submit).to_be_enabled();assert len(a.creates)==2
 else:expect(first.get_by_role('button',name='投票を締め切る')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close()
 print('PASS',r,'65 polls, vote exact confirmation, focus, consent-safe anonymous results, scope/errors, coach close/publication and drafts')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def mock(route):
  u=urlsplit(route.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return route.fulfill(path=f)
  route.abort();raise AssertionError('unexpected demo network')
 p.route('**/*',mock);p.goto('https://fixture.invalid/demo-parent-polls-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 p.get_by_text('土曜日',exact=True).click();p.get_by_role('checkbox',name='送信直後の通信切れを試す').check();p.get_by_role('button',name='回答を送信する').click();expect(p.get_by_role('button',name='回答を送信する')).to_be_disabled();p.get_by_role('button',name='投票の状況を確認する').click();expect(p.get_by_text('送信済みの回答：土曜日')).to_be_visible();p.get_by_text('日曜日',exact=True).click();p.get_by_role('checkbox',name='反映が遅れる場合を試す').check();p.get_by_role('button',name='回答の変更を送信する').click();p.get_by_role('button',name='投票の状況を確認する').click();expect(p.get_by_role('button',name='回答の変更を送信する')).to_be_disabled();p.get_by_role('button',name='回答が届いた状態にする（見本）').click();p.get_by_role('button',name='投票の状況を確認する').click();expect(p.get_by_text('送信済みの回答：日曜日')).to_be_visible();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close()
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');p.route('**/*',mock);p.on('dialog',lambda d:d.accept());p.goto('https://fixture.invalid/demo-team-polls-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 for r in ('coach','athlete','parent'):
  p.get_by_label('確認する役割').select_option(r);n=p.locator('#teamPolls052');expect(n.locator('article')).to_have_count(30)
  first=n.locator('article').first;first.get_by_text('土曜日',exact=True).click();first.get_by_role('button',name='回答を送信する').click();expect(first.get_by_text('送信済みの回答：土曜日')).to_be_visible()
  if r=='coach':expect(n.get_by_text('新しい投票を作る')).to_be_visible()
  else:expect(n.get_by_text('新しい投票を作る')).to_have_count(0)
  n.get_by_role('button',name='続きの投票を表示').click();expect(n.locator('article')).to_have_count(60)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
   test(b);role(b,'athlete');role(b,'coach');demo(b)
 print('PASS nonparent and demo')
