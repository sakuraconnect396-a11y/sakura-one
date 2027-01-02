"""Coach reflection draft resurfacing only in the same authorized record."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import reflection_history_beta98_browser as fixture
BASE='--baseline' in sys.argv

def run(b,w,scale):
 p,a,n=fixture.mount(b,'coach')
 p.set_viewport_size({'width':w,'height':844})
 p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
 month=n.get_by_text('月間：2020年2月',exact=True)
 other=n.get_by_text('月間：2020年3月',exact=True)
 field=n.get_by_label('コーチコメント',exact=True)
 send=n.get_by_role('button',name='コメントを保存',exact=True)
 draft='  架空の未送信コメント\n2行目  '
 def open_month(expected):
  month.click();expect(send).to_be_enabled();expect(field).to_have_value(expected)
 def reopen_outer():
  n.locator(':scope>summary').click()
  expect(n.get_by_label('担当選手',exact=True)).to_be_visible()
  n.get_by_label('担当選手',exact=True).select_option(fixture.coach_athlete)
  expect(month).to_be_visible()
 open_month('');field.fill(draft);month.click();expect(field).to_have_count(0);open_month('' if BASE else draft)
 if BASE:field.fill(draft)
 # Other record never receives a draft.
 month.click();other.click();expect(field).to_have_value('');other.click();open_month('' if BASE else draft)
 if BASE:field.fill(draft)
 n.locator(':scope>summary').click();expect(field).to_have_count(0);reopen_outer();open_month('' if BASE else draft)
 if BASE:field.fill(draft)
 p.locator('#homeTab45').click();expect(field).to_have_count(0)
 p.locator('#recordsTab49').click();reopen_outer();open_month('' if BASE else draft)
 if BASE:field.fill(draft)
 # Existing explicit discard confirmation remains meaningful.
 refresh=n.get_by_role('button',name='履歴を読み直す')
 p.once('dialog',lambda d:d.dismiss());refresh.click();expect(field).to_have_value(draft)
 p.once('dialog',lambda d:d.accept());refresh.click();expect(field).to_have_count(0);open_month('')
 # A denied record cannot restore the unsubmitted draft later.
 field.fill(draft);month.click();a.mode='denied';month.click()
 expect(n.get_by_text('この振り返りは現在閲覧できません。')).to_be_visible();expect(field).to_have_count(0)
 month.click();a.mode='ok';open_month('')
 # Transient feedback-read failure is not a permission change; only a
 # successful later scoped read can show the draft. A 403 clears it.
 field.fill(draft);month.click();a.comment_fail=503;month.click()
 expect(n.get_by_text('コメントを読み込めませんでした。もう一度お試しください。',exact=True)).to_be_visible()
 expect(send).to_be_disabled();expect(field).to_have_value('')
 n.get_by_role('button',name='コメントを読み直す').click();expect(send).to_be_enabled()
 expect(field).to_have_value('' if BASE else draft)
 if BASE:field.fill(draft)
 month.click();a.comment_fail=403;month.click();expect(n.get_by_text('コメントを見る権限を確認できません。',exact=True)).to_be_visible();expect(send).to_be_disabled()
 expect(field).to_have_value('')
 n.get_by_role('button',name='コメントを読み直す').click();expect(send).to_be_enabled();expect(field).to_have_value('')
 # Authentication reset clears all local drafts.
 field.fill(draft);p.locator('#logout20').click();expect(field).to_have_count(0)
 fixture.login(p);p.locator('#recordsTab49').click();reopen_outer();open_month('')
 assert not a.writes,p.evaluate('document.documentElement.scrollWidth')
 p.locator('#logout20').click();p.close()
 print('BASE lost draft on record/outer/tab close' if BASE else 'PASS exact multiline draft, other record isolated, fold/outer/tab restored, explicit discard/403/logout cleared, no send',w,scale,flush=True)

def multi(b):
 original=fixture.API
 second='21000000-0000-0000-0000-000000000002'
 class Two(original):
  def respond(self,r):
   u=urlsplit(r.request.url);q=parse_qs(u.query)
   if u.path=='/rest/v1/reflection_coach_assignments_052' and 'athlete_id' not in q:
    return r.fulfill(json=[{'athlete_id':x} for x in (fixture.coach_athlete,second) if x>q.get('athlete_id',['gt.'])[0][3:]])
   if u.path=='/rest/v1/athletes' and q.get('select')==['id,name'] and 'id' in q and fixture.coach_athlete in q['id'][0]:
    return r.fulfill(json=[{'id':fixture.coach_athlete,'name':'架空担当選手A'},{'id':second,'name':'架空担当選手B'}])
   if u.path=='/rest/v1/reflection_records_052' and q.get('select')==['id,team_id,athlete_id,period,target_key,status,submitted_at,updated_at']:
    target=q['athlete_id'][0][3:];assert target in (fixture.coach_athlete,second)
    self.target=target;self.reflection_rows=[fixture.item(i,target) for i in range(1,66)]
    if target==second:
     for i,row in enumerate(self.reflection_rows,1001):row['id']=f'52000000-0000-0000-0000-{i:012}'
   return super().respond(r)
 fixture.API=Two
 try:
  p,a,n=fixture.mount(b,'coach');picker=n.get_by_label('担当選手',exact=True)
  month=n.get_by_text('月間：2020年2月',exact=True);field=n.get_by_label('コーチコメント',exact=True);send=n.get_by_role('button',name='コメントを保存')
  def go(who,text):
   picker.select_option(who);month.click();expect(send).to_be_enabled();expect(field).to_have_value(text)
  month.click();expect(send).to_be_enabled();field.fill('架空Aだけの未送信')
  go(second,'');field.fill('架空Bだけの未送信')
  go(fixture.coach_athlete,'' if BASE else '架空Aだけの未送信')
  go(second,'' if BASE else '架空Bだけの未送信')
  assert not a.writes
  p.locator('#logout20').click();expect(field).to_have_count(0);p.close();print('PASS two assigned athletes do not share draft' if not BASE else 'BASE assigned athlete switch loses unsent draft',flush=True)
 finally:fixture.API=original

if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,scale in ((320,125),(390,200)):run(b,w,scale)
   multi(b)
