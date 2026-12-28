"""Regression: note edits held in memory must survive a conflicting update, without automatic overwrite."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
BASELINE='--baseline' in sys.argv
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role)
  self.note=dict(id='note-1',team_id='fixture-team',archived=False,title='元の架空ノート',body='元の本文',pinned=False,revision=1,updated_at='2026-12-20T15:20:00Z',audience='all')
  self.note_writes=[];self.offline=False;self.deny=False;self.loss=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path.startswith('/functions/v1/note-images-v1/'):return r.fulfill(status=403,json={})
  if u.path in ('/rest/v1/rpc/former_athlete_archive_v1','/rest/v1/rpc/team_poll_list_052','/rest/v1/diary_parent_grants'):return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/team_note_audience_ready_v1':return r.fulfill(json=True)
  if u.path=='/rest/v1/team_notes_052':
   if r.request.method=='PATCH':
    assert self.role=='coach' and q['team_id']==['eq.fixture-team'] and q['id']==['eq.note-1'] and q['revision']==['eq.'+str(self.note['revision'])]
    d=r.request.post_data_json;self.note_writes.append(d);self.note.update(d,revision=self.note['revision']+1)
    if self.loss:self.offline=True;return r.fulfill(status=503,json={})
    return r.fulfill(json=[dict(id=self.note['id'],revision=self.note['revision'])])
   assert r.request.method=='GET'
   if self.deny:return r.fulfill(status=403,json={'code':'42501'})
   if q.get('select')==['audience']:return r.fulfill(json=[])
   if 'id' in q and self.offline:return r.fulfill(status=503,json={})
   team=q.get('team_id',[''])[0][3:]
   note=self.note
   visible=(self.role=='coach' or note['audience'] in ('all',self.role)) and note['team_id']==team
   allowed=q.get('audience',['in.(all,athlete,parent)'])[0][4:-1].split(',')
   return r.fulfill(json=[note.copy()] if visible and note['audience'] in allowed else [])
  return super().respond(r)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.on('dialog',lambda d:d.accept());a=API(role);fixture(p,a,ROOT,True);p.locator('#contactTab49').click()
 n=p.locator('#teamNotes052');expect(n.get_by_role('heading',name='元の架空ノート')).to_be_visible()
 return p,a,n
def coach(b):
 p,a,n=mount(b,'coach')
 card=n.locator('article');card.get_by_text('ノートを編集',exact=True).click();f=card.locator('form');body=f.get_by_label('本文');title=f.get_by_label('タイトル');aud=f.get_by_label('公開先（必須）')
 title.fill('保存前の長いタイトル');body.fill('大切な未保存の本文\n二行目');aud.select_option('parent')
 # Remote edit arrives while this coach's unsaved draft is held in memory.
 a.note.update(title='他端末の最新版',body='他端末の本文',audience='athlete',revision=2)
 n.get_by_role('button',name='ノートを更新').click();expect(n.get_by_role('heading',name='他端末の最新版')).to_be_visible()
 if BASELINE:
  card.get_by_text('ノートを編集',exact=True).click();expect(body).to_have_value('他端末の本文');expect(f.get_by_text('以前の未保存入力は反映していません。',exact=False)).to_be_visible()
  expect(f.get_by_text('大切な未保存の本文',exact=False)).to_have_count(0)
  expect(f.get_by_role('button',name='変更を保存')).to_be_enabled();assert not a.note_writes;p.close();print('BASELINE reproduced: prior unsaved text invisible and edit can replace it');return
 expect(card.locator('details').filter(has=p.locator('form'))).to_have_js_property('open',True)
 prior=f.locator('[data-stale-note-draft]')
 expect(prior).to_be_visible();expect(prior).to_contain_text('保存前の長いタイトル');expect(prior).to_contain_text('大切な未保存の本文');expect(prior).to_contain_text('保護者向け')
 expect(body).to_have_value('他端末の本文');expect(body).to_be_disabled();expect(f.get_by_role('button',name='変更を保存')).to_be_disabled();expect(f.get_by_role('button',name='ノートを取り下げ')).to_be_disabled()
 # Leaving and reentering, filtering, and refresh preserve the unsaved draft.
 p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(prior).to_be_visible();assert not a.note_writes
 n.get_by_role('button',name='ノートを更新').click();expect(prior).to_be_visible()
 prior.get_by_role('button',name='前の入力を編集欄に戻す').click();expect(prior).to_have_count(0)
 expect(body).to_have_value('大切な未保存の本文\n二行目');expect(title).to_have_value('保存前の長いタイトル');expect(aud).to_have_value('parent');expect(body).to_be_enabled();assert not a.note_writes
 # Save only on separate explicit action. Latest revision used, old draft selected by user.
 f.get_by_role('button',name='変更を保存').click();expect(n.get_by_role('heading',name='保存前の長いタイトル')).to_be_visible();assert len(a.note_writes)==1 and a.note['revision']==3
 card.get_by_text('ノートを編集',exact=True).click();body.fill('次の未保存の本文');a.note.update(body='次の最新版',revision=4)
 n.get_by_role('button',name='ノートを更新').click();expect(prior).to_contain_text('次の未保存の本文')
 f.get_by_role('button',name='未保存の入力を破棄').click();expect(prior).to_have_count(0);expect(body).to_have_value('次の最新版');assert len(a.note_writes)==1
 # A previous PATCH with unconfirmed outcome must never unlock saving or restoration.
 body.fill('結果不明の本文');a.loss=True;f.get_by_role('button',name='変更を保存').click();expect(f.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible()
 a.note.update(body='さらに新しい変更',revision=6);a.offline=False;a.loss=False
 n.get_by_role('button',name='ノートを更新').click();expect(prior).to_contain_text('結果不明の本文')
 expect(prior.get_by_role('button',name='前の入力を編集欄に戻す')).to_be_disabled();expect(f.get_by_role('button',name='変更を保存')).to_be_disabled();assert len(a.note_writes)==2
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(prior).to_have_count(0);p.close()
 print('PASS coach draft preserved and explicit restore, current CAS, discard, uncertain write locked, logout')
def member(b,role):
 p,a,n=mount(b,role);expect(n.locator('form')).to_have_count(0);expect(n.locator('[data-stale-note-draft]')).to_have_count(0)
 assert not a.note_writes;p.close();print('PASS read-only',role)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   coach(b)
   if not BASELINE:
    member(b,'athlete');member(b,'parent')
