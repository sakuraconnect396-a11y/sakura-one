"""Beta132 exact authenticated entry. All identities and comments are fictional."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from coach_diary_history_v1_browser import API as CoachAPI
from diary_history_v1_browser import API as MemberAPI
from training_planner_browser import login
root=Path(sys.argv[1]);base='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
class Feedback:
 def comments(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/feedback_receipts_040':
   assert self.role=='athlete' and r.request.method=='POST' and r.request.post_data_json=={'message_id':'comment-1'}
   self.read_comment=True;return r.fulfill(json=[])
  if u.path=='/rest/v1/staff_feedback_040':
   if r.request.method=='POST':
    assert self.role=='coach';d=r.request.post_data_json
    assert d==dict(team_id='fixture-team',athlete_id='a',log_id='log-065',body='架空のコーチコメント')
    self.sent+=1;return r.fulfill(status=503,json={}) if self.sent==1 else r.fulfill(status=201,json=[])
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['log_id']==['eq.log-065']
   return r.fulfill(json=[dict(id='comment-1',team_id='fixture-team',athlete_id='a',log_id='log-065',author='fixture-user' if self.role=='coach' else 'coach-user',body='架空のコーチコメント',created_at='2026-12-24T02:00:00Z',edited_at=None,feedback_receipts_040=[{'reader':'fixture-user'}] if getattr(self,'read_comment',False) else [])] if self.sent or self.role=='athlete' else [])
  if u.path.startswith('/rest/v1/rpc/save_training') and self.role=='coach':raise AssertionError('coach must not create a diary')
  return None
class Coach(Feedback,CoachAPI):
 def __init__(self):
  super().__init__('coach');self.sent=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/staff_feedback_040':return self.comments(r)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,event,grade,status']:
   return r.fulfill(json=[a for a in self.athletes[q['team_id'][0][3:]] if a['status']=='active'])
  if u.path.startswith('/rest/v1/rpc/save_training') or u.path=='/rest/v1/training_logs' and r.request.method!='GET':raise AssertionError('unexpected diary creation')
  return super().respond(r)
class Member(Feedback,MemberAPI):
 def __init__(self,role):
  super().__init__(role);self.sent=0
 def respond(self,r):
  if urlsplit(r.request.url).path in ('/rest/v1/staff_feedback_040','/rest/v1/feedback_receipts_040') and 'own_receipt' not in parse_qs(urlsplit(r.request.url).query):return self.comments(r)
  return super().respond(r)
def mount(b,api):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return api.respond(r)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.goto(base);login(p);p.locator('#recordsTab49').click();return p
def open_diary(p):
 d=p.locator('#diary39')
 if not d.evaluate('x=>x.open'):d.locator(':scope > summary').click()
def coach(b):
 a=Coach();p=mount(b,a)
 open_diary(p)
 d=p.locator('#diary39');picker=d.get_by_label('日誌を確認する選手')
 expect(picker.locator('option')).to_have_count(3)
 assert not a.history_reads
 assert picker.input_value()=='';expect(d.locator('form')).to_have_count(0);expect(d.get_by_role('button',name='日誌を保存')).to_have_count(0)
 picker.select_option('a');cards=d.locator('.coach-diary-history-card-v1');expect(cards).to_have_count(30)
 first=cards.first;first.locator(':scope > summary').click()
 expect(first.get_by_text('架空感想65')).to_be_visible();expect(first.get_by_text('練習前疲労度：0/10')).to_be_visible()
 first.get_by_text('コメントを書く・確認（任意）',exact=True).click()
 expect(first.get_by_role('button',name='コメントを書く',exact=True)).to_be_visible()
 expect(first.get_by_label('コーチのコメント（任意）')).to_have_count(0)
 first.get_by_role('button',name='コメントを書く',exact=True).click()
 first.get_by_label('コーチのコメント（任意）').fill('書かずに閉じる')
 first.get_by_role('button',name='コメントを書かない').click();assert a.sent==0
 first.get_by_role('button',name='コメントを書く',exact=True).click()
 first.get_by_label('コーチのコメント（任意）').fill('架空のコーチコメント')
 first.get_by_role('button',name='コメントを送信').click();expect(first.get_by_text('送信結果を確認できません。',exact=False)).to_be_visible();expect(first.get_by_role('button',name='コメントを送信')).to_be_disabled();expect(picker).to_be_disabled();first.get_by_role('button',name='送信結果を確認').click();expect(first.get_by_text('架空のコーチコメント',exact=True)).to_be_visible();assert a.sent==1
 first.get_by_role('button',name='記録を修正').click();form=first.locator('form[data-coach-correction-v1]')
 expect(picker).to_be_disabled();form.get_by_label('練習内容').fill('訂正した架空内容');a.fail_write=False
 form.get_by_role('button',name='修正を保存').click();expect(cards.first).to_contain_text('訂正した架空内容');assert len(a.posts)==1
 expect(picker).to_be_enabled();picker.select_option('c');expect(cards).to_have_count(1);expect(cards.first).to_contain_text('別選手だけの架空日誌')
 picker.select_option('a');expect(cards).to_have_count(30);d.get_by_role('button',name='以前の日誌を30件表示').click();expect(cards).to_have_count(60)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#homeTab45').click();expect(d).to_be_hidden();p.locator('#recordsTab49').click();open_diary(p);expect(picker.locator('option')).to_have_count(3);expect(cards).to_have_count(0)
 p.locator('#team21').select_option('fixture-other-team');open_diary(p);expect(picker.locator('option')).to_have_count(2);picker.select_option('d');expect(cards).to_have_count(1);expect(cards.first).not_to_contain_text('訂正した架空内容')
 p.locator('#logout20').click();expect(d.locator('.coach-diary-history-card-v1')).to_have_count(0);p.close()
 print('PASS coach records review no creation, optional comment, correction exact ID, fatigue, scope, team and logout',flush=True)
def member(b,role):
 a=Member(role);p=mount(b,a)
 expect(p.locator('#diary39')).to_be_hidden();n=p.locator('#member22 .family-diary-v1').first;n.locator(':scope > summary').click()
 cards=n.locator('.family-diary-card-v1');expect(cards).to_have_count(30)
 if role=='athlete':
  first=cards.first;first.locator('.diary-sheet-toggle134').click();first.get_by_text('コーチのコメント・返信',exact=True).click()
  expect(first.get_by_text('架空のコーチコメント',exact=True)).to_be_visible()
  expect(first.get_by_role('button',name='コメントを編集')).to_have_count(0)
  expect(first.get_by_role('button',name='編集',exact=True)).to_be_visible()
 else:expect(cards.first.get_by_text('コーチのコメント・返信',exact=True)).to_have_count(0)
 p.close();print('PASS member',role,flush=True)
if __name__=="__main__":
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   coach(b);member(b,'athlete');member(b,'parent')
