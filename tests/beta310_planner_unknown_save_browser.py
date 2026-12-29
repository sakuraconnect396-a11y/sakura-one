"""Lost planner write response: preserve preview, never blind resend; read-only recovery."""
from pathlib import Path
from urllib.parse import urlsplit
import os,sys
from playwright.sync_api import sync_playwright,expect
from beta151_planner_filters_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.unknown=True;self.commit=True;self.deny=False;self.hold=False;self.held=None;self.bad_read=False;self.dest_plans=[]
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/planner_read_120' and self.bad_read:
   self.planner_reads.append(r.request.post_data_json);return r.fulfill(json=[self.plans[0],self.plans[0]])
  if u.path=='/rest/v1/rpc/planner_read_120' and r.request.post_data_json.get('t')=='fixture-other-team':
   assert self.role=='coach' and r.request.method=='POST';d=r.request.post_data_json;self.planner_reads.append(d)
   return r.fulfill(json=[x for x in self.dest_plans if d['lo']<=x['payload']['event_date']<=d['hi']])
  if u.path=='/rest/v1/rpc/planner_write_120':
   assert self.role=='coach';d=r.request.post_data_json;assert d['t']=='fixture-team' and d['dest'] in ('fixture-team','fixture-other-team');self.planner_writes.append(d)
   if self.deny:return r.fulfill(status=403,json={'code':'42501'})
   if self.commit:
    for index,c in enumerate(d['changes']):
     p=c.get('payload')
     if c.get('id'):
      row=next(x for x in self.plans if x['id']==c['id']);row['payload']=p.copy();row['version']='v2-'+row['id']
     else:(self.plans if d['dest']=='fixture-team' else self.dest_plans).append(dict(id='copy-'+str(len(self.planner_writes))+'-'+str(index),version='new-version',origin='draft',series=None,payload=p.copy()))
   if self.hold:self.held=r;return
   return r.fulfill(status=503,json={}) if self.unknown else r.fulfill(json=len(d['changes']))
  return super().respond(r)
def mount(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(scale)+"%')")
 a=API(role);cal=fixture(p,a,ROOT,True);return p,a,cal
def prepare_copy(cal):
 cal.get_by_role('button',name='予定をコピー',exact=True).click();panel=cal.locator('.panel120')
 panel.get_by_label('コピー元の拠点').select_option('世田谷');panel.get_by_label('コピー元の公開状態').select_option('draft');panel.get_by_label('コピーの基準').select_option('date')
 panel.get_by_role('button',name='⑥ コピー内容をプレビュー').click();expect(panel.get_by_text('1件を登録 ／ 0件を除外')).to_be_visible()
 return panel,panel.get_by_role('button',name='⑦ 下書きとして保存')
def run(b,role,w,scale):
 p,a,cal=mount(b,role,w,scale)
 if role!='coach':
  expect(cal.get_by_role('button',name='予定をコピー')).to_have_count(0);assert not a.planner_writes;p.close();return
 panel,save=prepare_copy(cal);save.click()
 if BASE:
  expect(panel.get_by_text('処理結果を確認できませんでした。',exact=False)).to_be_visible();expect(save).to_be_enabled()
  save.click()
  p.wait_for_timeout(300);assert len(a.planner_writes)==2
  print('BASELINE two identical planner RPCs after lost committed response',flush=True);p.close();return
 pending=cal.locator('[data-planner-pending310]')
 expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 expect(panel.get_by_text('1件を登録 ／ 0件を除外')).to_be_visible()
 assert panel.evaluate("e=>!!e.closest('[inert]')");assert len(a.planner_writes)==1
 p.locator('#homeTab45').click();p.locator('#scheduleTab49').click()
 expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible();assert len(a.planner_writes)==1
 check=pending.get_by_role('button',name='最新の予定を確認')
 a.fail_next=True;check.click();expect(pending.get_by_text('最新の予定を取得できませんでした。',exact=False)).to_be_visible()
 expect(pending.get_by_role('button',name='確認して閉じる（再送しない）')).to_have_count(0);assert len(a.planner_writes)==1
 a.bad_read=True;check.click();expect(pending.get_by_text('最新の予定を取得できませんでした。',exact=False)).to_be_visible()
 expect(pending.get_by_role('button',name='確認して閉じる（再送しない）')).to_have_count(0);assert len(a.planner_writes)==1
 a.bad_read=False;check.click();expect(pending.get_by_text('架空練習A',exact=False)).to_be_visible()
 expect(pending.get_by_text('保存が確定したことを示すものではありません。',exact=False)).to_be_visible();assert len(a.planner_writes)==1
 pending.get_by_role('button',name='確認して閉じる（再送しない）').click();expect(pending).to_be_hidden()
 assert not panel.count() and len(a.planner_writes)==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(pending).to_have_count(0);p.close()
 print('PASS committed unknown, preview preserved, navigation lock, read-only recovery failure and success, no retry',w,scale,flush=True)
def bulk(b):
 p,a,cal=mount(b,'coach',320,125);cal.get_by_role('button',name='一括編集',exact=True).click();panel=cal.locator('.panel120');expect(panel.locator('.pick120')).to_have_count(4)
 panel.get_by_label('2026-12-12（土） 架空練習A').check()
 panel.locator('summary').filter(has_text='時間・場所・拠点・練習内容を変更').click()
 field=panel.get_by_label('予定名',exact=True);field.fill('架空変更A');apply=panel.get_by_role('button',name='選択した予定に反映')
 pending=cal.locator('[data-planner-pending310]');a.deny=True;p.once('dialog',lambda d:d.accept());apply.click()
 expect(panel.get_by_text('チームの操作権限を確認してください。')).to_be_visible();expect(pending).to_be_hidden();expect(field).to_have_value('架空変更A')
 assert len(a.planner_writes)==1
 a.deny=False;a.commit=False;p.once('dialog',lambda d:d.accept());apply.click()
 expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible();assert len(a.planner_writes)==2
 expect(field).to_have_value('架空変更A')
 pending.get_by_role('button',name='最新の予定を確認').click();expect(pending.get_by_text('架空練習A',exact=False)).to_be_visible()
 expect(pending.get_by_text('保存が確定したことを示すものではありません。',exact=False)).to_be_visible()
 close=pending.get_by_role('button',name='確認できない場合は入力を閉じる')
 p.once('dialog',lambda d:d.dismiss());close.click();expect(pending).to_be_visible();expect(field).to_have_value('架空変更A')
 p.once('dialog',lambda d:d.accept());close.click();expect(pending).to_be_hidden();assert len(a.planner_writes)==2
 p.locator('#logout20').click();p.close();print('PASS bulk edit rejected retry, uncommitted unknown, explicit discard, no false confirmation',flush=True)
def delayed(b):
 p,a,cal=mount(b,'coach',320,125);panel,save=prepare_copy(cal);a.hold=True
 with p.expect_request(lambda req:'/rest/v1/rpc/planner_write_120' in req.url):save.click()
 pending=cal.locator('[data-planner-pending310]');expect(pending.get_by_text('予定を保存中…')).to_be_visible()
 for _ in range(20):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 p.locator('#homeTab45').click();p.locator('#scheduleTab49').click();expect(pending.get_by_text('予定を保存中…')).to_be_visible()
 a.held.fulfill(status=503,json={});expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 assert len(a.planner_writes)==1
 p.locator('#logout20').click();expect(pending).to_have_count(0);p.close()
 print('PASS delayed RPC across tab change, login-only pending and logout',flush=True)
def cross_team(b):
 p,a,cal=mount(b,'coach',320,125)
 cal.get_by_role('button',name='予定をコピー',exact=True).click();panel=cal.locator('.panel120')
 panel.get_by_label('コピー元の拠点').select_option('世田谷')
 panel.get_by_label('コピー元の公開状態').select_option('draft')
 panel.get_by_label('コピーの基準').select_option('date')
 panel.get_by_label('対象チーム').select_option('fixture-other-team')
 site=panel.get_by_label('対象拠点');expect(site).to_be_enabled();site.select_option('別チーム拠点')
 panel.get_by_role('button',name='⑥ コピー内容をプレビュー').click();expect(panel.get_by_text('1件を登録 ／ 0件を除外')).to_be_visible()
 panel.get_by_role('button',name='⑦ 下書きとして保存').click()
 pending=cal.locator('[data-planner-pending310]');expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 assert len(a.dest_plans)==1 and len(a.planner_writes)==1 and a.planner_writes[0]['dest']=='fixture-other-team'
 # Pending status is scoped to the originating team and recovered from the destination.
 pending.get_by_role('button',name='最新の予定を確認').click()
 expect(pending.get_by_text('架空練習A',exact=False)).to_be_visible()
 assert a.planner_reads[-1]['t']=='fixture-other-team' and a.planner_reads[-1]['lo']=='2027-01-12'
 expect(pending.get_by_text('保存が確定したことを示すものではありません。',exact=False)).to_be_visible()
 pending.get_by_role('button',name='確認して閉じる（再送しない）').click();expect(pending).to_be_hidden();assert len(a.planner_writes)==1
 p.locator('#logout20').click();p.close();print('PASS cross-team copy checks only intended destination, no repeat',flush=True)
with sync_playwright() as pw:
 engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
 with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for w,scale in ((320,125),(390,200)):
   for role in ('coach','athlete','parent'):run(b,role,w,scale)
  if not BASE:bulk(b);delayed(b);cross_team(b)
