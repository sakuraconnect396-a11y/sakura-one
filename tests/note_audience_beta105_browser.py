"""Actual login entry; fictional REST; role, pagination and exact-write recovery."""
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
  super().__init__(role);self.mode='ready';self.write_mode='ok';self.read_mode='ok';self.calls=[];self.writes=[];self.next_id=1;self.bad_page=False;self.hold=None
  self.notes=[dict(id=f'n-{i:03}',team_id='fixture-team',archived=False,title=f'架空ノート{i}',body='架空本文'+str(i),pinned=False,revision=1,updated_at='2026-12-20T01:00:00Z',audience=['all','athlete','parent'][i%3]) for i in range(1,106)]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path.startswith('/functions/v1/note-images-v1/'):
   # Text notes must work even if the independent image service is unavailable.
   assert u.path.endswith('/ready')
   return r.fulfill(status=403,json={},headers={'Cache-Control':'no-store','Access-Control-Allow-Origin':base})
  if u.path=='/rest/v1/rpc/team_note_audience_ready_v1':
   if self.mode=='denied':return r.fulfill(status=403,json={'code':'42501'})
   return r.fulfill(json=self.mode=='ready')
  if u.path=='/rest/v1/team_notes_052':
   method=r.request.method;self.calls.append((method,q))
   if q.get('select')==['audience']:
    if self.mode=='legacy':return r.fulfill(status=400,json={'code':'42703'})
    if self.mode=='network':return r.fulfill(status=503,json={})
    return r.fulfill(json=[])
   team=q.get('team_id',['eq.fixture-team'])[0][3:]
   if method in ('POST','PATCH'):
    assert self.role=='coach';d=r.request.post_data_json;self.writes.append((method,q,d))
    if self.write_mode=='missing':return r.fulfill(status=503,json={})
    if method=='POST':
     row=dict(d,id=f'new-{self.next_id:03}',archived=False,revision=1,updated_at='2026-12-21T01:00:00Z');self.next_id+=1;self.notes.append(row)
    else:
     row=next((x for x in self.notes if q['id']==['eq.'+x['id']] and q['revision']==['eq.'+str(x['revision'])] and team==x['team_id']),None)
     if row is None:return r.fulfill(json=[])
     row.update(d);row['revision']+=1;row['updated_at']='2026-12-21T01:00:00Z'
    if self.write_mode=='lost':return r.fulfill(status=503,json={})
    if self.write_mode=='lost_read':self.read_mode='offline'
    if self.write_mode=='hold':self.hold=r;return
    return r.fulfill(json=[dict(id=row['id'],revision=row['revision'])])
   if self.read_mode=='denied':return r.fulfill(status=403,json={'code':'42501'})
   if 'id' in q:
    if self.read_mode=='offline':return r.fulfill(status=503,json={})
    rows=[x.copy() for x in self.notes if x['team_id']==team and q['id']==['eq.'+x['id']]]
    if self.read_mode=='wrong' and rows:rows[0]['team_id']='other'
    return r.fulfill(json=rows)
   allowed=q.get('audience',['in.(all,athlete,parent)'])[0][4:-1].split(',')
   rows=[x.copy() for x in self.notes if x['team_id']==team and not x['archived'] and (self.mode=='legacy' or x['audience'] in allowed and (self.role=='coach' or x['audience'] in ['all',self.role]))]
   rows.sort(key=lambda x:(x['pinned'],x['updated_at'],x['id']),reverse=True)
   if 'or' in q:
    cursor=q['or'][0].split('id.lt.')[-1].rstrip('))');pos=next(i for i,x in enumerate(rows) if x['id']==cursor);rows=rows[pos+1:]
   rows=rows[:51]
   if self.bad_page and rows:rows[-1]['audience']='parent' if self.role=='athlete' else 'unknown'
   if self.mode=='legacy':
    for x in rows:x.pop('audience',None)
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/team_poll_list_052':return r.fulfill(json=[])
  return super().respond(r)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API(role)
 p.on('dialog',lambda d:d.accept())
 def intercept(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',intercept);p.set_default_timeout(10000);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#contactTab49').click();return p,a,p.locator('#teamNotes052')
def coach(b):
 p,a,n=mount(b,'coach');cards=n.locator('article');expect(cards).to_have_count(50)
 view=n.get_by_label('表示するノート');view.select_option('parent');expect(cards).to_have_count(50);expect(n.locator('[data-note-audience=athlete]')).to_have_count(0)
 n.get_by_role('button',name='続きのノートを表示').click();expect(cards).to_have_count(70)
 view.select_option('any');expect(cards).to_have_count(50)
 n.get_by_text('新しいノートを書く',exact=True).click();new=n.locator('form').filter(has=p.get_by_role('button',name='ノートを掲載',exact=True))
 new.get_by_label('タイトル').fill('新しい架空ノート');new.get_by_label('本文').fill('新規内容');new.get_by_role('button',name='ノートを掲載').click();assert not a.writes
 new.get_by_label('公開先（必須）').select_option('parent');new.get_by_role('button',name='ノートを掲載').click();expect(n.get_by_role('heading',name='新しい架空ノート')).to_be_visible();assert len(a.writes)==1
 card=cards.filter(has=p.get_by_role('heading',name='新しい架空ノート'));card.get_by_text('ノートを編集',exact=True).click();edit=card.locator('form')
 a.write_mode='lost_read';edit.get_by_label('公開先（必須）').select_option('athlete');edit.get_by_role('button',name='変更を保存').click();expect(edit.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible();expect(edit.get_by_role('button',name='変更を保存')).to_be_disabled()
 a.read_mode='ok';n.get_by_role('button',name='ノートを更新').click();expect(n.get_by_text('現在のノートが選択内容と一致することを確認しました。')).to_be_visible();expect(card.locator('[data-note-audience=athlete]')).to_be_visible();assert len(a.writes)==2
 # exact target archive is verified, including archived row, not absence.
 card.get_by_text('ノートを編集',exact=True).click();a.write_mode='lost';edit.get_by_role('button',name='ノートを取り下げ').click();expect(card).to_have_count(0);assert len(a.writes)==3
 # Missing new ID: filtered/partial first page must not unlock a retry.
 n.get_by_text('新しいノートを書く',exact=True).click();new.get_by_label('タイトル').fill('別の架空ノート');new.get_by_label('本文').fill('応答切れ');new.get_by_label('公開先（必須）').select_option('all');a.write_mode='missing';new.get_by_role('button',name='ノートを掲載').click();expect(new.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible()
 discard=new.get_by_role('button',name='一覧を確認したので入力を破棄');expect(discard).to_be_disabled()
 view.select_option('parent');expect(discard).to_be_disabled();view.select_option('any');expect(discard).to_be_disabled();n.get_by_role('button',name='続きのノートを表示').click();expect(discard).to_be_disabled();n.get_by_role('button',name='続きのノートを表示').click();expect(discard).to_be_enabled();discard.click();assert len(a.writes)==4
 # Capability loss on page 2 clears old page; no ambiguous fallback.
 view.select_option('any');expect(cards).to_have_count(50);a.mode='partial';n.get_by_role('button',name='続きのノートを表示').click();expect(cards).to_have_count(0);expect(n.get_by_text('新しいノートを書く',exact=True)).to_have_count(0)
 a.mode='ready';n.get_by_role('button',name='ノートを更新').click();expect(cards).to_have_count(50)
 # Delayed POST response is tied to original team and does not populate the new team's view.
 n.get_by_text('新しいノートを書く',exact=True).click();new.get_by_label('タイトル').fill('遅延する架空ノート');new.get_by_label('本文').fill('架空の遅延');new.get_by_label('公開先（必須）').select_option('parent')
 a.write_mode='hold';new.get_by_role('button',name='ノートを掲載').click()
 for _ in range(100):
  if a.hold is not None:break
  p.wait_for_timeout(20)
 assert a.hold is not None;count=len(a.writes);team=n.locator(':scope > label > select').first
 team.select_option('fixture-other-team');expect(cards).to_have_count(0);row=a.notes[-1];a.hold.fulfill(json=[dict(id=row['id'],revision=row['revision'])])
 team.select_option('fixture-team');expect(n.get_by_role('heading',name='遅延する架空ノート')).to_be_visible();expect(n.get_by_text('現在のノートが選択内容と一致することを確認しました。')).to_be_visible();assert len(a.writes)==count
 # Unknown new input never follows a logout.
 n.get_by_text('新しいノートを書く',exact=True).click();new.get_by_label('タイトル').fill('ログアウト前の架空ノート');new.get_by_label('本文').fill('未送信');new.get_by_label('公開先（必須）').select_option('all')
 a.write_mode='missing';new.get_by_role('button',name='ノートを掲載').click();expect(new.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible()
 p.locator('#manageTab45').click();p.locator('#logout20').click();p.locator('#email20').wait_for();login(p);p.locator('#contactTab49').click();n.get_by_text('新しいノートを書く',exact=True).click()
 expect(new.get_by_label('タイトル')).to_have_value('');expect(new.get_by_label('公開先（必須）')).to_have_value('');assert len(a.writes)==count+1

 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS coach audience/50-70-105, exact update/archive, unknown create gated, capability loss',flush=True)
def members(b,role):
 p,a,n=mount(b,role);cards=n.locator('article');expect(cards).to_have_count(50)
 forbidden='parent' if role=='athlete' else 'athlete';expect(n.locator(f'[data-note-audience={forbidden}]')).to_have_count(0)
 more=n.get_by_role('button',name='さらにお知らせを見る' if role=='parent' else '続きのノートを表示')
 more.click();expect(cards).to_have_count(70);expect(n.get_by_text('新しいノートを書く',exact=True)).to_have_count(0)
 refresh=n.get_by_role('button',name='お知らせを更新する' if role=='parent' else 'ノートを更新')
 refresh.click();expect(cards).to_have_count(50);a.bad_page=True;more.click();expect(cards).to_have_count(0)
 a.bad_page=False;n.get_by_role('button',name='お知らせを更新する' if role=='parent' else 'ノートを更新').click();expect(cards).to_have_count(50)
 p.locator('#recordsTab49').click();expect(cards).to_have_count(0);p.locator('#contactTab49').click();expect(cards).to_have_count(50)
 a.read_mode='denied';refresh.click();expect(cards).to_have_count(0);assert len(a.writes)==0
 p.close();print('PASS',role,'shared + own audience only, pagination wrong scope, tab/denial',flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']) as b:coach(b);members(b,'athlete');members(b,'parent')
