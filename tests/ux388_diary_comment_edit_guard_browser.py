"""Synthetic own diary comment editing. Never touches a live account or sends a real comment."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta132_coach_diary_review_browser as f
ROOT=Path(sys.argv[1]).resolve(); BASE='--baseline' in sys.argv
from training_planner_browser import login
def mount(b,a,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==f.base:
   path=ROOT/(u.path.lstrip('/') or 'index.html')
   if path.is_file() and path.parent==ROOT:return r.fulfill(path=path,content_type='text/javascript' if path.suffix in ('.js','.mjs') else None)
  r.abort()
 p.route('**/*',route);p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')");p.goto(f.base);login(p);p.locator('#recordsTab49').click();return p
class Own:
 def init_edit(self):
  self.comment='架空の保存済みコメント';self.patches=[];self.comment_reads=0;self.fail_patch=False;self.hold_patch=False;self.held_patch=None
 def comments(self,r):
  q=parse_qs(urlsplit(r.request.url).query)
  assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['log_id']==['eq.log-065']
  if r.request.method=='PATCH':
   assert self.role in ('coach','athlete') and q['id']==['eq.comment-own']
   data=r.request.post_data_json;assert list(data)==['body'];self.patches.append(data['body'])
   if self.fail_patch:
    self.fail_patch=False;return r.fulfill(status=403,json={'code':'42501'})
   self.comment=data['body']
   if self.hold_patch:self.hold_patch=False;self.held_patch=r;return
   return r.fulfill(json=[{'id':'comment-own','body':self.comment}])
  assert r.request.method=='GET';self.comment_reads+=1
  return r.fulfill(json=[dict(id='comment-own',team_id='fixture-team',athlete_id='a',log_id='log-065',author='fixture-user',body=self.comment,created_at='2026-12-24T02:00:00Z',edited_at=None,feedback_receipts_040=[])])
class Coach(Own,f.Coach):
 def __init__(self):f.Coach.__init__(self);self.init_edit()
class Member(Own,f.Member):
 def __init__(self,role):f.Member.__init__(self,role);self.init_edit()

def run(b,role,width,scale):
 a=Coach() if role=='coach' else Member(role);p=mount(b,a,width,scale)
 if role=='coach':
  f.open_diary(p);n=p.locator('#diary39');picker=n.get_by_label('日誌を確認する選手');picker.select_option('a');card=n.locator('.coach-diary-history-card-v1').first
  card.locator(':scope>summary').click()
 else:
  n=p.locator('#member22 .family-diary-v1').first;n.locator(':scope>summary').click();card=n.locator('.family-diary-card-v1').first
  if role=='parent':
   expect(card.get_by_text('コーチのコメント・返信',exact=True)).to_have_count(0);assert not a.patches and not a.comment_reads;p.close();print('PASS guardian read only',width,scale,flush=True);return
  card.locator('.diary-sheet-toggle134').click()
 summary_text='コメントを書く・確認（任意）' if role=='coach' else 'コーチのコメント・返信'
 thread=card.locator('details').filter(has=p.get_by_text(summary_text,exact=True))
 summary=thread.locator(':scope>summary');summary.click()
 edit=thread.get_by_role('button',name='コメントを編集',exact=True);expect(edit).to_be_visible();edit.click()
 field=thread.get_by_label('編集するコメント',exact=True);expect(field).to_have_value(a.comment);field.fill('架空の未保存訂正')
 summary.click()
 if BASE:
  expect(thread).not_to_have_attribute('open','');summary.click();expect(edit).to_be_visible();expect(field).to_have_count(0);assert not a.patches
  print('BASELINE collapse loses own comment edit',role,width,scale,flush=True);p.close();return
 expect(thread).to_have_attribute('open','');expect(field).to_have_value('架空の未保存訂正')
 if role=='athlete':expect(thread.get_by_label('コメント・返信',exact=True)).to_be_disabled()
 p.locator('#homeTab45').click();p.locator('#recordsTab49').click()
 if role=='coach':f.open_diary(p)
 expect(field).to_be_visible();expect(field).to_have_value('架空の未保存訂正')
 expect(thread.get_by_text('編集中のコメントがあります。',exact=False)).to_be_visible()
 expect(n.get_by_role('button',name='日誌を再取得')).to_be_disabled()
 if role=='coach':expect(picker).to_be_disabled()
 cancel=thread.get_by_role('button',name='編集を取り消す');p.once('dialog',lambda d:d.dismiss());cancel.click();expect(field).to_have_value('架空の未保存訂正')
 p.once('dialog',lambda d:d.accept());cancel.click();expect(field).to_have_count(0);expect(n.get_by_role('button',name='日誌を再取得')).to_be_enabled();assert not a.patches
 if role=='athlete':expect(thread.get_by_label('コメント・返信',exact=True)).to_be_enabled()
 summary.click();expect(thread).not_to_have_attribute('open','');summary.click();expect(edit).to_be_visible();edit.click();field.fill('架空の新しいコメント')
 submit=thread.get_by_role('button',name='保存',exact=True)
 a.fail_patch=True;submit.click();expect(thread.get_by_text('操作を完了できませんでした。',exact=False)).to_be_visible();expect(field).to_have_value('架空の新しいコメント')
 a.hold_patch=True;submit.click()
 for _ in range(80):
  if a.held_patch:break
  p.wait_for_timeout(25)
 assert a.held_patch
 expect(field).to_be_disabled();expect(cancel).to_be_disabled()
 summary.click();expect(thread).to_have_attribute('open','')
 a.held_patch.fulfill(json=[{'id':'comment-own','body':a.comment}])
 expect(thread.get_by_text('架空の新しいコメント',exact=True)).to_be_visible();expect(field).to_have_count(0)
 expect(n.get_by_role('button',name='日誌を再取得')).to_be_enabled();assert a.patches==['架空の新しいコメント']*2
 edit.click();field.fill('ログアウトで破棄する架空入力');p.locator('#logout20').click();expect(field).to_have_count(0)
 assert len(a.patches)==2 and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS own comment edit fold/cancel/denied/held save/readback/logout',role,width,scale,flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('athlete','coach','parent'):
    for width,scale in ((320,125),(390,200)):run(b,role,width,scale)
