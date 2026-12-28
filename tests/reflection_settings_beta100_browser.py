"""Coach template version/read recovery using synthetic Auth/REST, plus offline demo."""
import sys,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'beta' in str(root) else 'https://example.invalid'
class API(DiaryCalendarAPI):
 def __init__(self):
  super().__init__('coach');self.templates={};self.mode='ok';self.readmode='ok';self.writes=[];self.save_hold=None;self.calls=[]
 def initial(self,p):return dict(period=p,version=1,enabled=True,fields=[dict(id='text',label='元の設定',type='text',mode='required')],metrics=[],feedbackEnabled=True,submissionMode='submission')
 def respond(self,r):
  u=urlsplit(r.request.url);p=u.path;q=parse_qs(u.query)
  if p.endswith('/reflection_coach_assignments_052'):return r.fulfill(json=[])
  if p.endswith('/reflection_assignment_roster_052'):return r.fulfill(json=None)
  if p.endswith('/reflection_template_current_052'):
   d=r.request.post_data_json;assert d['p_athlete'] is None;assert d['p_team'] in ('fixture-team','fixture-other-team')
   self.calls.append(d);key=(d['p_team'],d['p_period']);old=self.templates.get(key,self.initial(d['p_period']))
   if d['p_period']=='camp' and key not in self.templates:old=None
   if self.readmode=='denied':return r.fulfill(status=403,json={'code':'42501'})
   if self.readmode=='wrong' and old:return r.fulfill(json=dict(old,period='invalid'))
   if self.readmode=='wrong_team' and old:return r.fulfill(json=dict(old,team_id='unauthorized'))
   if self.readmode=='offline':return r.fulfill(status=503,json={})
   return r.fulfill(json=old)
  if p.endswith('/reflection_settings_save_052'):
   d=r.request.post_data_json;assert d['p_team']=='fixture-team';k=(d['p_team'],d['p_period']);old=self.templates.get(k,None if d['p_period']=='camp' else self.initial(d['p_period']))
   self.writes.append(d);assert d['p_expected_version']==(old['version'] if old else 0)
   row=dict(period=d['p_period'],version=d['p_expected_version']+1,enabled=d['p_enabled'],fields=d['p_fields'],metrics=d['p_metrics'],feedbackEnabled=d['p_feedback'],submissionMode=d['p_submission_mode'])
   if self.mode=='missing':return r.fulfill(status=503,json={})
   if self.mode=='conflict':self.templates[k]=dict(row,fields=[dict(id='conflict',label='他のコーチの設定',mode='required',type='text')]);return r.fulfill(status=409,json={'code':'40001'})
   self.templates[k]=row
   if self.mode=='lost':return r.fulfill(status=503,json={})
   if self.mode=='lost_read':self.readmode='offline';return r.fulfill(status=503,json={})
   if self.mode=='hold':self.save_hold=(r,row);return
   return r.fulfill(json=row['version'])
  return super().respond(r)
def run(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API()
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  f=root/(u.path.lstrip('/') or 'index.html')
  if f.is_file() and f.parent==root and f'{u.scheme}://{u.netloc}'==base:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.set_default_timeout(10000);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#recordsTab49').click();n=p.locator('#reflectionCoach052');n.locator(':scope > summary').click()
 period=n.get_by_label('設定する振り返りの種類');fields=n.get_by_label('項目名',exact=True);save=n.get_by_role('button',name='振り返り設定を更新',exact=True);read=n.get_by_role('button',name='設定を読み直す',exact=True)
 fields.first.fill('月間設定');n.get_by_role('button',name='項目追加').click();expect(fields).to_have_count(2);save.click();expect(n.get_by_text('項目名を入力してから更新してください。').first).to_be_visible();assert len(a.writes)==0
 period.select_option('annual');expect(fields.first).to_have_value('元の設定');fields.first.fill('年間設定');period.select_option('monthly');expect(fields.first).to_have_value('月間設定');expect(fields.nth(1)).to_have_value('')
 fields.nth(1).fill('自己評価');n.get_by_label('入力形式').nth(1).select_option('rating');n.get_by_label('入力条件').nth(1).select_option('hidden');n.get_by_role('button',name='上へ',exact=True).nth(1).click();expect(fields.first).to_have_value('自己評価');n.get_by_label('運用方法').select_option('memo');n.get_by_role('checkbox',name='走行距離').check();n.get_by_role('checkbox',name='コーチコメントを利用する').uncheck()
 a.mode='missing';save.click();expect(save).to_be_disabled();expect(read).to_be_visible();assert len(a.writes)==1
 period.select_option('annual');expect(fields.first).to_have_value('年間設定');period.select_option('monthly');expect(n.get_by_text('保存済みの設定は変わっていません。',exact=False)).to_be_visible();assert len(a.writes)==1
 n.get_by_role('button',name='保持した設定を戻して編集').click();expect(fields.first).to_have_value('自己評価');expect(n.get_by_label('運用方法')).to_have_value('memo');expect(n.get_by_role('checkbox',name='走行距離')).to_be_checked();expect(n.get_by_role('checkbox',name='コーチコメントを利用する')).not_to_be_checked()
 a.mode='lost_read';save.click();expect(read).to_be_visible();expect(save).to_be_disabled();assert len(a.writes)==2
 a.readmode='denied';read.click();expect(n.get_by_text('取得・保存できませんでした。',exact=False)).to_be_visible();expect(fields).to_have_count(0)
 a.readmode='wrong';read.click();expect(n.get_by_text('取得・保存できませんでした。',exact=False)).to_be_visible()
 a.readmode='wrong_team';read.click();expect(n.get_by_text('取得・保存できませんでした。',exact=False)).to_be_visible()
 a.readmode='ok';read.click();expect(n.get_by_text('更新済みの設定（第2版）を確認しました。')).to_be_visible();expect(fields.first).to_have_value('自己評価');assert len(a.writes)==2
 a.mode='conflict';fields.first.fill('競合した入力');save.click();expect(read).to_be_visible();read.click();expect(n.get_by_text('別の設定が見つかりました。',exact=False)).to_be_visible();assert '競合した入力' in n.get_by_label('保持した設定（コピー用）').input_value();assert '他のコーチの設定' in n.get_by_label('現在の設定（コピー用）').input_value();expect(n.get_by_role('button',name='保持した設定を戻して編集')).to_have_count(0);assert len(a.writes)==3
 p.once('dialog',lambda d:d.accept());n.get_by_role('button',name='保持した設定を破棄').click();expect(fields.first).to_have_value('他のコーチの設定');expect(n.get_by_text('現在の設定：第3版',exact=False)).to_be_visible()
 period.select_option('camp');expect(n.get_by_text('まだ設定は保存されていません。')).to_be_visible();fields.first.fill('初回合宿');a.mode='hold';save.click();expect(save).to_be_disabled();period.select_option('annual');expect(fields.first).to_have_value('年間設定');r,row=a.save_hold;r.fulfill(json=row['version']);period.select_option('camp');expect(n.get_by_text('更新済みの設定（第1版）を確認しました。')).to_be_visible();assert len(a.writes)==4
 period.select_option('annual');expect(fields.first).to_have_value('年間設定');p.locator('#homeTab45').click();p.locator('#recordsTab49').click();n.locator(':scope > summary').click();period.select_option('annual');expect(fields.first).to_have_value('年間設定')
 p.locator('#team21').select_option('fixture-other-team');expect(fields).to_have_count(0);n.locator(':scope > summary').click();period.select_option('annual');expect(fields.first).to_have_value('元の設定');p.locator('#team21').select_option('fixture-team');expect(fields).to_have_count(0);n.locator(':scope > summary').click();period.select_option('annual');expect(fields.first).to_have_value('年間設定');assert len(a.writes)==4
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();p.locator('#email20').wait_for();login(p);p.locator('#recordsTab49').click();n.locator(':scope > summary').click();period.select_option('annual');expect(fields.first).to_have_value('元の設定');p.wait_for_timeout(200);p.close()
 print('PASS actual coach: blank/reorder/hidden/rating/memo, 4 scoped writes, missing/committed/conflict/403/wrong scope, delayed first version, tab/logout, 320px125%')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def route(r):
  u=urlsplit(r.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort();raise AssertionError('external network from demo')
 p.route('**/*',route);p.goto('https://fixture.invalid/demo-reflection-settings-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'");p.get_by_label('項目名').fill('架空の設定');p.locator('#outcome').select_option('missing');p.get_by_role('button',name='振り返り設定を更新').click();p.get_by_role('button',name='設定を読み直す').click();p.get_by_role('button',name='保持した設定を戻して編集').click();expect(p.get_by_label('項目名')).to_have_value('架空の設定');p.locator('#outcome').select_option('lost');p.get_by_role('button',name='振り返り設定を更新').click();expect(p.get_by_text('更新済みの設定（第2版）を確認しました。').first).to_be_visible();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS local demo no external network')
with sync_playwright() as playwright:
 b=playwright.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox','--disable-dev-shm-usage']);run(b);demo(b);b.close()
