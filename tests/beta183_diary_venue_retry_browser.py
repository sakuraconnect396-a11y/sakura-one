"""Fictional authenticated diary venue lookup/recovery, no real API calls."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import diary_history_v1_browser as member
base=member.API
class API(base):
 def __init__(self,role):
  super().__init__(role);self.mode='fail';self.calls=[];self.creates=[];self.held=None
  self.history_rows[0].update(location_id='old-venue',team_locations={'name':'以前の拠点'})
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_locations' and q.get('select')==['id,name'] and q.get('is_active')==['eq.true'] and q.get('order')==['name.asc'] and self.role=='athlete':
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team'];self.calls.append(self.mode)
   if self.mode=='fail':return r.fulfill(status=503,json={})
   if self.mode=='forbidden':return r.fulfill(status=403,json={'code':'42501'})
   rows=[dict(id='venue-a',name='架空Aクラス'),dict(id='venue-b',name='架空Bクラス')]
   if self.mode=='duplicate':rows.append(dict(rows[0]))
   if self.mode=='hold':self.held=(r,rows);return
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/save_training_session_039' and not r.request.post_data_json['p_edit']:
   d=r.request.post_data_json;assert self.role=='athlete' and d['p_team_id']=='fixture-team' and d['p_athlete_id']=='a';self.creates.append(d);return r.fulfill(json=d['p_request_id'])
  return super().respond(r)
member.API=API
def mount(b,role='athlete'):
 p,a,n=member.mount(b,role);f=n.locator('form.diary-form036:not(.diary-history-edit-v1)')
 if role=='athlete':expect(f.get_by_role('button',name='日誌を保存')).to_be_enabled()
 return p,a,n,f
def venue(f):return f.get_by_label('実際の練習拠点',exact=True)
def retry(f):return f.get_by_role('button',name='拠点一覧を再取得')
def baseline(b):
 p,a,n,f=mount(b)
 expect(f.get_by_text('拠点一覧を取得できませんでした。',exact=True)).to_be_visible()
 expect(retry(f)).to_have_count(0);expect(venue(f).locator('option')).to_have_count(4)
 p.close();print('BASELINE: failed venue read leaves only preset locations and no retry',flush=True)
def candidate(b):
 p,a,n,f=mount(b);st=f.locator('.diary-venue-status183')
 expect(st).to_contain_text('入力した日誌はそのまま');expect(retry(f)).to_be_visible()
 f.get_by_label('練習内容',exact=True).fill('架空日誌');f.get_by_label('実走距離（km）').fill('6')
 venue(f).select_option('place:合宿')
 a.mode='duplicate';retry(f).click();expect(st).to_contain_text('入力した日誌はそのまま');expect(venue(f).locator('option')).to_have_count(4);expect(venue(f)).to_have_value('place:合宿')
 a.mode='normal';retry(f).click();expect(retry(f)).to_be_hidden();expect(st).to_be_hidden()
 expect(venue(f).locator('option')).to_have_count(6);expect(venue(f)).to_have_value('place:合宿')
 expect(f.get_by_label('練習内容',exact=True)).to_have_value('架空日誌');expect(f.get_by_label('実走距離（km）')).to_have_value('6')
 venue(f).select_option('venue-b');f.get_by_role('button',name='日誌を保存').click();expect(f.get_by_role('status')).to_contain_text('保存しました')
 assert len(a.creates)==1 and a.creates[0]['p_location_id']=='venue-b' and a.creates[0]['p_scores']['distance_km']==6
 # Generic venue labels remain independent of a team location ID.
 expect(f.get_by_role('button',name='日誌を保存')).to_be_enabled();expect(f.get_by_label('練習内容',exact=True)).to_have_value('')
 assert not f.evaluate('x=>x.inert')
 f.get_by_label('練習内容',exact=True).fill('架空の合宿日誌');venue(f).select_option('place:合宿');expect(f.get_by_label('練習内容',exact=True)).to_have_value('架空の合宿日誌');expect(venue(f)).to_have_value('place:合宿')
 f.get_by_role('button',name='日誌を保存').click();expect(f.get_by_role('status')).to_contain_text('保存しました')
 expect(f.get_by_label('練習内容',exact=True)).to_have_value('')
 assert len(a.creates)==2 and a.creates[1]['p_location_id'] is None and '【練習場所：合宿】' in a.creates[1]['p_detail'],a.creates
 # Historical inactive site: keep exact original ID even though it is not a
 # selectable active location; correct the text without altering its venue.
 a.mode='forbidden';card=n.locator('.family-diary-card-v1').first;card.locator('.diary-sheet-toggle134').click();card.get_by_role('button',name='編集',exact=True).click()
 ed=card.locator('form.diary-history-edit-v1');expect(ed.locator('.diary-venue-status183')).to_contain_text('閲覧権限を確認できません')
 expect(venue(ed)).to_have_value('old-venue');ed.get_by_label('練習内容',exact=True).fill('過去の架空日誌を訂正')
 a.mode='normal';retry(ed).click();expect(retry(ed)).to_be_hidden()
 expect(venue(ed)).to_have_value('old-venue');expect(venue(ed).locator('option[value=old-venue]')).to_have_text('以前の拠点（現在の一覧外）');assert venue(ed).locator('option[value=old-venue]').evaluate('x=>x.disabled')
 expect(ed.get_by_label('練習内容',exact=True)).to_have_value('過去の架空日誌を訂正')
 ed.get_by_role('button',name='変更を保存').click();expect(ed).to_have_count(0)
 assert len(a.edits)==1 and a.edits[0]['p_request_id']=='log-065' and a.edits[0]['p_location_id']=='old-venue'
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 # Late response after logout never restores a private venue or field.
 p,a,n,f=mount(b);expect(retry(f)).to_be_visible();a.mode='hold';retry(f).click()
 for _ in range(40):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();r,rows=a.held;r.fulfill(json=rows);expect(p.locator('#member22')).to_be_empty();p.close()
 p,a,n,f=mount(b,'parent');expect(f).to_have_count(0);expect(n.get_by_role('button',name='拠点一覧を再取得')).to_have_count(0);assert not a.calls;p.close()
 print('PASS venue retry, malformed metadata, preserved draft + special place, exact new and historical location, logout, parent read-only',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:(baseline if '--baseline' in sys.argv else candidate)(b)
