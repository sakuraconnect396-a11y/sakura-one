"""Synthetic network fixtures: unknown deletion outcome, no real Auth/DB."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import diary_history_v1_browser as member
import diary_calendar_browser as calendar
class HistoryAPI(member.API):
 def __init__(self,role):
  super().__init__(role);self.commit_delete=False;self.delete_reply=503;self.shape='ok';self.checks=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_logs' and r.request.method=='DELETE':
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['id']==['eq.log-065']
   self.deletes.append('log-065')
   if self.commit_delete:self.history_rows=[row for row in self.history_rows if row['id']!='log-065']
   if self.delete_reply:return r.fulfill(status=self.delete_reply,json={})
   return r.fulfill(json=[{'id':'log-065'}])
  if u.path=='/rest/v1/training_logs' and q.get('limit')==['2']:
   assert r.request.method=='GET' and self.role=='athlete'
   assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['id']==['eq.log-065'] and 'log_date' not in q
   self.checks+=1
   rows=[dict(row) for row in self.history_rows if row['id']=='log-065']
   if self.shape=='forbidden':return r.fulfill(status=403,json={'code':'42501'})
   if self.shape=='timeout':return r.fulfill(status=503,json={})
   if self.shape=='empty':rows=[]
   if self.shape=='scope':rows[0]['athlete_id']='other'
   if self.shape=='team':rows[0]['team_id']='other'
   if self.shape=='id':rows[0]['id']='other'
   if self.shape=='duplicate':rows+=rows
   if self.shape=='date':rows[0]['log_date']='2026-02-30'
   return r.fulfill(json=rows)
  return super().respond(r)
member.API=HistoryAPI
def first_card(p,n):
 card=n.locator('.family-diary-card-v1').first
 card.locator('.diary-sheet-toggle134').click()
 expect(card.get_by_role('button',name='日誌を削除')).to_be_visible()
 return card
def failed(b):
 p,a,n=member.mount(b,'athlete');card=first_card(p,n)
 p.once('dialog',lambda d:d.accept());card.get_by_role('button',name='日誌を削除').click()
 expect(card.get_by_text('削除を確認できませんでした。',exact=False)).to_be_visible();assert a.deletes==['log-065']
 if '--baseline' in sys.argv:
  edit=card.get_by_role('button',name='編集',exact=True);expect(edit).to_be_enabled();edit.click()
  form=card.locator('form.diary-history-edit-v1');form.get_by_label('練習内容',exact=True).fill('古い日誌から上書き')
  a.history_rows[0]['detail']='別端末で更新された架空日誌'
  form.get_by_role('button',name='変更を保存').click();expect(form).to_have_count(0);assert len(a.edits)==1
  print('BASELINE: stale diary remains editable after unknown deletion; another device edit overwritten in fixture');p.close();return
 expect(card.get_by_role('button',name='編集',exact=True)).to_be_disabled()
 expect(card.get_by_role('button',name='日誌を削除')).to_be_disabled()
 check=card.get_by_role('button',name='削除状況を確認する');expect(check).to_be_visible()
 a.history_rows[0].update(log_date='2026-12-21',detail='別端末で更新された架空日誌')
 check.click();expect(card.get_by_text('日誌は現在も表示できます',exact=False)).to_contain_text('12月21日')
 for shape in ['scope','team','id','duplicate','date','forbidden','timeout']:
  a.shape=shape;check.click();expect(card.get_by_text('現在の日誌を確認できませんでした。',exact=False)).to_be_visible()
  expect(card.get_by_role('button',name='編集',exact=True)).to_be_disabled()
 a.shape='empty';check.click();expect(card.get_by_text('現在表示できる日誌が見つかりません。',exact=False)).to_be_visible()
 a.shape='ok';check.click();expect(card.get_by_text('日誌は現在も表示できます',exact=False)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 card.get_by_role('button',name='確認して一覧を更新').click();expect(n.locator('.family-diary-card-v1').first).to_contain_text('別端末で更新された架空日誌')
 assert a.deletes==['log-065'] and not a.edits
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 print('PASS uncertain deletion: existing updated row, scope/date failures, no stale edit or repeated deletion, reload')
def editor_lost(b):
 p,a,n=member.mount(b,'athlete');card=first_card(p,n)
 card.get_by_role('button',name='編集',exact=True).click();form=card.locator('form.diary-history-edit-v1')
 save=form.get_by_role('button',name='変更を保存');expect(save).to_be_enabled()
 detail=form.get_by_label('練習内容',exact=True);detail.fill('未保存の架空入力')
 a.commit_delete=True;p.once('dialog',lambda d:d.accept());form.get_by_role('button',name='日誌を削除').click()
 expect(save).to_be_disabled();expect(detail).to_have_value('未保存の架空入力')
 form.evaluate('f=>f.dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}))');assert not a.edits
 form.get_by_role('button',name='削除状況を確認する').click()
 expect(form.get_by_text('現在表示できる日誌が見つかりません。',exact=False)).to_be_visible()
 p.once('dialog',lambda d:d.dismiss());form.get_by_role('button',name='確認して一覧を更新').click();expect(detail).to_have_value('未保存の架空入力')
 p.once('dialog',lambda d:d.accept());form.get_by_role('button',name='確認して一覧を更新').click();expect(form).to_have_count(0)
 expect(n.locator('[data-diary-history-id=log-064]')).to_be_visible();expect(n.locator('[data-diary-history-id=log-065]')).to_have_count(0)
 assert a.deletes==['log-065'] and not a.edits;p.close()
 print('PASS committed deletion acknowledgement lost: editor input retained until explicit refresh, no stale save')
class CalendarAPI(calendar.DiaryCalendarAPI):
 def __init__(self,role):super().__init__(role);self.gone=False;self.deletes=[];self.checks=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_logs':
   if r.request.method=='DELETE':
    assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['id']==['eq.jog'] and q['log_date']==['eq.2026-12-11']
    self.deletes.append('jog');self.gone=True;return r.fulfill(status=503,json={})
   if q.get('limit')==['2']:
    assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['id']==['eq.jog']
    self.checks+=1;return r.fulfill(json=[])
   if q.get('select',[''])[0].startswith('id,athlete_id,log_date,detail,session_kind'):
    rows=[dict(id='jog',athlete_id='a',log_date='2026-12-11',detail='【練習種別：ジョグ】\n架空朝メニュー',session_kind='morning'),dict(id='quality',athlete_id='a',log_date='2026-12-11',detail='【練習種別：ポイント練習】\n架空夕メニュー',session_kind='evening')]
    return r.fulfill(json=rows[1:] if self.gone else rows)
  return super().respond(r)
def calendar_lost(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 a=CalendarAPI('athlete');cal=calendar.fixture(p,a,Path(sys.argv[1]).resolve(),True)
 p.add_style_tag(content='html{font-size:125%}')
 cell=cal.locator('[data-log-date="2026-12-11"]');expect(cell.locator('.bars98 i')).to_have_count(2);cell.click()
 daily=cal.locator('.logs92');card=daily.locator('article').filter(has=p.locator('[data-diary-calendar-entry=jog]'))
 p.once('dialog',lambda d:d.accept());card.get_by_role('button',name='日誌を削除').click()
 expect(card.get_by_text('削除を確認できませんでした。',exact=False)).to_be_visible()
 card.get_by_role('button',name='削除状況を確認する').click();expect(card.get_by_text('現在表示できる日誌が見つかりません。',exact=False)).to_be_visible()
 card.get_by_role('button',name='確認して一覧を更新').click()
 expect(cell.locator('.bars98 i')).to_have_count(1);expect(daily.locator('[data-diary-calendar-entry=quality]')).to_be_visible()
 expect(daily.locator('[data-diary-calendar-entry=jog]')).to_have_count(0)
 assert a.deletes==['jog'] and a.checks==1;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.close();print('PASS daily calendar unknown delete, exact read, other same-day session preserved')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   failed(b)
   if '--baseline' not in sys.argv:editor_lost(b);calendar_lost(b);member.parent(b)
