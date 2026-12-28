"""An explicit note refresh must keep an open unchanged article, not expose stale content."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta176_parent_notes_retry_browser as f
from diary_calendar_browser import DiaryCalendarAPI

class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.revision=1;self.denied=False;self.removed=False;self.reads279=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/team_note_audience_ready_v1':return r.fulfill(json=True)
  if u.path=='/rest/v1/team_notes_052':
   assert r.request.method=='GET'
   if q.get('select')==['audience']:return r.fulfill(json=[])
   self.reads279+=1
   if self.denied:return r.fulfill(status=403,json={'code':'42501'})
   team=q['team_id'][0][3:]
   rows=[] if self.removed else [dict(id='same',team_id=team,archived=False,title='架空長文',audience='all',body=('更新版本文' if self.revision>1 else '架空本文')+'。'*120,pinned=False,revision=self.revision,updated_at='2026-12-20T01:00:0'+str(self.revision)+'Z')]
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/team_poll_list_052':return r.fulfill(json=[])
  return super().respond(r)
f.API=API
BASE='--baseline' in sys.argv
LARGE=os.getenv('SAKURA_NOTE_LARGE')=='1'
def check(b,role):
 p,a=f.mount(b,role)
 if LARGE:p.set_viewport_size({'width':390,'height':844});p.evaluate("document.documentElement.style.fontSize='200%'")
 n=p.locator('#teamNotes052');card=n.locator('article').first
 expect(card).to_be_visible()
 open_label='本文を読む：架空長文';close_label='本文を閉じる：架空長文'
 refresh=n.get_by_role('button',name='お知らせを更新する' if role=='parent' else 'ノートを更新',exact=True)
 card.get_by_label(open_label).click();expect(card.get_by_label(close_label)).to_be_visible()
 calls=a.reads279;refresh.click();expect(card).to_be_visible()
 assert a.reads279==calls+1
 if BASE:
  expect(card.get_by_label(open_label)).to_be_visible();print('BASE refresh closes open article',role,flush=True);p.close();return
 expect(card.get_by_label(close_label)).to_be_visible()
 # Changed revision must never inherit expanded state.
 a.revision=2;refresh.click();expect(card.get_by_label(open_label)).to_be_visible()
 expect(card.get_by_text('更新版本文',exact=False).first).to_be_visible()
 card.get_by_label(open_label).click();expect(card.get_by_label(close_label)).to_be_visible()
 a.denied=True;refresh.click();expect(n.get_by_text('お知らせを見る権限を確認できません。',exact=False)).to_be_visible();expect(n.locator('article')).to_have_count(0)
 a.denied=False;n.get_by_role('button',name='お知らせをもう一度読み込む' if role=='parent' else 'ノートを更新',exact=True).click()
 expect(card.get_by_label(open_label)).to_be_visible()
 # Identical ID in another team must not inherit visibility/open state.
 card.get_by_label(open_label).click();expect(card.get_by_label(close_label)).to_be_visible()
 n.locator('select').first.select_option('fixture-other-team');expect(card.get_by_label(open_label)).to_be_visible()
 a.removed=True;n.get_by_role('button',name='お知らせを更新する' if role=='parent' else 'ノートを更新',exact=True).click()
 expect(n.get_by_text('コーチからのお知らせはまだありません。' if role=='parent' else 'チームノートはまだありません。',exact=True)).to_be_visible();expect(n.locator('article')).to_have_count(0)
 a.removed=False;n.get_by_role('button',name='お知らせを更新する' if role=='parent' else 'ノートを更新',exact=True).click()
 expect(card.get_by_label(open_label)).to_be_visible()
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(n.locator('article')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 print('PASS unchanged note expansion, changed revision/denial/team/remove/logout closed',role,flush=True);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):check(b,role)
