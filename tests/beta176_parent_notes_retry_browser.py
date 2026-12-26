"""Actual beta screen, isolated synthetic requests only."""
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
  super().__init__(role);self.note_fail=503;self.page_fail=0;self.held_note=None;self.hold_note=False;self.poll_reads=0;self.dup=False;self.wrong_scope=False;self.bad_order=False;self.posts=0;self.lost=False;self.saved=[]
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/team_note_audience_ready_v1':return route.fulfill(json=True)
  if u.path=='/rest/v1/team_notes_052':
   if route.request.method=='POST':
    assert self.role=='coach';self.posts+=1;data=route.request.post_data_json
    assert data['team_id']=='fixture-team' and 'id' not in data
    self.saved.append(dict(data,id='created',archived=False,revision=1,updated_at='2026-12-20T15:20:00.000001Z'))
    if self.lost:return route.fulfill(status=503,json={})
    return route.fulfill(json=[self.saved[-1]])
   assert route.request.method=='GET' and q['team_id'][0] in ['eq.'+t for t in self.athletes]
   if q.get('select')==['audience']:return route.fulfill(json=[])
   assert q['archived']==['eq.false'] and q['limit']==['51'] and q['order']==['pinned.desc,updated_at.desc,id.desc']
   if self.note_fail:status=self.note_fail;self.note_fail=0;return route.fulfill(status=status,json={'code':'42501' if status==403 else '503'})
   team=q['team_id'][0]
   if self.hold_note:self.held_note=route;return
   if team!='eq.fixture-team':return route.fulfill(json=[dict(id='other',team_id=team[3:],archived=False,title='別チームのお知らせ',audience='all',body='別の本文',pinned=False,updated_at='2026-12-19T15:20:00Z',revision=1)])
   def row(i):return dict(id=f'n-{i:03}',team_id=team[3:],archived=False,title=f'架空のお知らせ {i}',audience='all',body='集合場所は正門。'+'LongUnbrokenText'*30 if i==105 else '短い本文',pinned=i>=70,updated_at='2026-12-19T15:20:00.'+('000003' if i>=56 else '000002' if i>=55 else '000001')+'Z',revision=1)
   start=105
   if 'or' in q:
    cursor=q['or'][0].split('id.lt.')[-1].rstrip('))');start=int(cursor[2:])-1
    if self.page_fail:status=self.page_fail;self.page_fail=0;return route.fulfill(status=status,json={})
    if self.dup:self.dup=False;start+=1
   rows=[row(i) for i in range(start,max(0,start-51),-1)]
   if self.saved and 'or' not in q:rows=(self.saved+rows)[:51]
   if self.wrong_scope:self.wrong_scope=False;rows[0]['team_id']='wrong-team'
   if self.bad_order:self.bad_order=False;rows[0],rows[1]=rows[1],rows[0]
   return route.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/team_poll_list_052':self.poll_reads+=1;return route.fulfill(json=[])
  return super().respond(route)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API(role)
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):
   if u.path.startswith('/functions/v1/note-images-v1/'):return route.fulfill(status=403,json={})
   if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return route.fulfill(json=[])
   return a.respond(route)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort()
 p.route('**/*',intercept);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#contactTab49').click();return p,a
def test(b):
 p,a=mount(b,'parent');n=p.locator('#teamNotes052');cards=n.locator('article');status=n.get_by_role('status').first
 expect(n.get_by_role('heading',name='チームからのお知らせ')).to_be_visible();expect(status).to_contain_text('お知らせを読み込めませんでした')
 retry=n.get_by_role('button',name='お知らせをもう一度読み込む');retry.click();expect(cards).to_have_count(50)
 refresh=n.get_by_role('button',name='お知らせを更新する');expect(refresh).to_be_focused();expect(status).to_have_text('お知らせを更新しました。')
 first=cards.first;expect(first.locator('time')).to_have_text('2026年12月20日');expect(first.get_by_text('上に固定されたお知らせ')).to_be_visible();poll_reads=a.poll_reads
 full=first.locator('details > p');expect(full).to_be_hidden();first.get_by_label('本文を読む：架空のお知らせ 105').press('Enter');expect(full).to_be_visible();expect(first.get_by_label('本文を閉じる：架空のお知らせ 105')).to_be_focused()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 first.get_by_label('本文を閉じる：架空のお知らせ 105').click();expect(full).to_be_hidden()
 more=n.get_by_role('button',name='さらにお知らせを見る');more.press('Enter');expect(cards).to_have_count(100);expect(n.get_by_role('heading',name='架空のお知らせ 55',exact=True)).to_be_focused();more.click();expect(cards).to_have_count(105);expect(n.get_by_text('105件を表示中',exact=True)).to_be_visible()
 assert a.poll_reads==poll_reads
 refresh.click();expect(cards).to_have_count(50);a.page_fail=403;more.click();expect(cards).to_have_count(0);expect(status).to_contain_text("お知らせを見る権限を確認できません");expect(retry).to_be_visible();retry.click();expect(cards).to_have_count(50)
 a.dup=True;more.click();expect(cards).to_have_count(0);retry.click();expect(cards).to_have_count(50)
 # A held old-team response must not render after the parent switches teams.
 select=n.get_by_label('表示するチーム');other=[x for x in a.athletes if x!='fixture-team'][0]
 a.hold_note=True;refresh.click();p.wait_for_function("document.querySelector('#teamNotes052 [role=status]').textContent.includes('読み込んで')")
 a.hold_note=False;select.select_option(other);expect(n.get_by_text('別チームのお知らせ')).to_be_visible();assert a.held_note
 a.held_note.fulfill(json=[dict(id='old',title='古い結果',body='古い本文',pinned=False,updated_at='2026-12-19T15:20:00Z')]);expect(n.get_by_text('古い結果')).to_have_count(0)
 expect(select).to_be_focused();a.hold_note=True;refresh.click();p.wait_for_function("document.querySelector('#teamNotes052 [role=status]').textContent.includes('読み込んで')")
 p.locator('#recordsTab49').click();expect(cards).to_have_count(0);a.held_note.fulfill(json=[]);a.hold_note=False
 p.locator('#contactTab49').click();expect(n.get_by_text('別チームのお知らせ')).to_be_visible();p.locator('#manageTab45').click();p.locator('#logout20').click();expect(cards).to_have_count(0);p.close()
 print('PASS parent 105 notes, JST, expanded text, pagination focus, 403 and duplicate clear/retry, team switch, tab/logout, 320px/125%')

if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:test(b)
