"""Real app entry with synthetic API, plus completely local demo."""
import sys,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'beta' in str(root) else 'https://example.invalid'
class API(DiaryCalendarAPI):
 def __init__(self):super().__init__('athlete');self.reflection_rows={};self.mode='ok';self.writes=[];self.readmode='ok';self.memo=False;self.save_hold=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);p=u.path
  if p.endswith('/reflection_records_052'):return r.fulfill(json=[v for v in self.reflection_rows.values() if v['status']!='draft' and v['id']>q.get('id',['gt.'])[0][3:]])
  if p.endswith('/reflection_feedback_052'):return r.fulfill(json=[])
  if p.endswith('/reflection_summary_052'):return r.fulfill(json={})
  if p.endswith('/reflection_deadline_load_052'):return r.fulfill(json=None)
  if p.endswith('/reflection_privacy_052'):return r.fulfill(json=[])
  if p.endswith('/reflection_template_current_052') or p.endswith('/reflection_load_052') or p.endswith('/reflection_save_052'):
   d=r.request.post_data_json;assert d['p_team']=='fixture-team' and d['p_athlete']=='a'
   t={'period':d['p_period'],'enabled':True,'fields':[{'id':'text','label':'内容','mode':'required','type':'text'},{'id':'rating','label':'評価','mode':'optional','type':'rating'}],'submissionMode':'memo' if self.memo else 'submission','version':1}
   if p.endswith('/reflection_template_current_052'):return r.fulfill(json=t)
   k=d['p_target'];old=self.reflection_rows.get(k)
   if p.endswith('/reflection_load_052'):
    if self.readmode=='denied':return r.fulfill(status=403,json={'code':'42501'})
    if self.readmode=='wrong':return r.fulfill(json=dict(old,team_id='wrong-team'))
    return r.fulfill(json=old)
   self.writes.append(d);assert d['p_expected_revision']==(old['revision'] if old else None)
   row=dict(id=old['id'] if old else '52000000-0000-0000-0000-'+str(len(self.writes)).zfill(12),team_id='fixture-team',athlete_id='a',period=d['p_period'],target_key=k,status='memo' if self.memo else 'submitted' if d['p_submit'] else 'draft',revision=(old['revision'] if old else 0)+1,snapshot=old['snapshot'] if old else t,answers=d['p_answers'],updated_at='2026-12-19T16:30:00Z',submitted_at='2026-12-19T16:30:00Z' if d['p_submit'] else None)
   if self.mode=='missing':return r.fulfill(status=503,json={})
   if self.mode=='conflict':self.reflection_rows[k]=dict(row,answers={'text':'他の画面の内容'});return r.fulfill(status=409,json={'code':'40001'})
   self.reflection_rows[k]=row
   if self.mode=='lost':return r.fulfill(status=503,json={})
   if self.mode=='wrong':return r.fulfill(json=dict(row,athlete_id='wrong'))
   if self.mode=='hold':self.save_hold=(r,row);return
   return r.fulfill(json=row)
  return super().respond(r)
def run(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API()
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  f=root/(u.path.lstrip('/') or 'index.html')
  if f.is_file() and f.parent==root and f'{u.scheme}://{u.netloc}'==base:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.set_default_timeout(10000);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#recordsTab49').click();n=p.locator('[data-reflection052]').first;n.locator(':scope > summary').click()
 def open(month):
  n.get_by_label('対象月').fill(month);n.get_by_role('button',name='振り返りを開く').click()
 field=n.get_by_label('内容（必須）');rating=n.get_by_label('評価',exact=True);draft=n.get_by_role('button',name='下書き保存');submit=n.get_by_role('button',name='提出する')
 open('2026-09');submit.click();expect(n.get_by_text('必須項目や入力値を確認してください。')).to_be_visible();assert not a.writes
 field.fill('  架空の下書き  ');rating.select_option('3');a.mode='missing';draft.click();expect(n.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible();expect(draft).to_be_disabled();assert len(a.writes)==1
 open('2026-10');field.fill('別月の入力');open('2026-09');expect(n.get_by_label('保存前の入力（コピー用）')).to_have_value('内容：  架空の下書き  \n評価：3')
 assert len(a.writes)==1;n.get_by_role('button',name='入力を戻して編集').click();expect(field).to_have_value('  架空の下書き  ');expect(rating).to_have_value('3')
 a.mode='lost';draft.click();expect(draft).to_be_disabled();n.get_by_role('button',name='保存結果を確認').click();expect(n.get_by_text('保存済みの下書きを確認しました。')).to_be_visible();expect(field).to_have_value('架空の下書き');assert len(a.writes)==2
 a.mode='lost';submit.click();n.get_by_role('button',name='保存結果を確認').click();expect(n.get_by_text('提出済みの記録を確認しました。')).to_be_visible();expect(submit).to_have_count(0);assert len(a.writes)==3
 open('2026-10');expect(field).to_have_value('別月の入力');a.mode='conflict';draft.click();n.get_by_role('button',name='保存結果を確認').click();expect(n.get_by_text('別の記録または設定が見つかりました。',exact=False)).to_be_visible();expect(n.get_by_text('他の画面の内容',exact=True)).to_be_visible();expect(n.get_by_role('button',name='入力を戻して編集')).to_have_count(0)
 a.readmode='denied';n.get_by_role('button',name='保存結果を確認').click();expect(n.get_by_text('取得・保存できませんでした。',exact=False)).to_be_visible();expect(n.get_by_label('保存前の入力（コピー用）')).to_have_count(0)
 a.readmode='wrong';open('2026-10');expect(n.get_by_text('取得・保存できませんでした。',exact=False)).to_be_visible()
 a.readmode='ok';open('2026-10');expect(n.get_by_label('保存前の入力（コピー用）')).to_have_value('内容：別月の入力');p.once('dialog',lambda d:d.accept());n.get_by_role('button',name='保持した入力を破棄').click();expect(field).to_have_value('他の画面の内容');assert len(a.writes)==4
 a.mode='wrong';field.fill('応答スコープ違い');draft.click();n.get_by_role('button',name='保存結果を確認').click();expect(n.get_by_text('保存済みの下書きを確認しました。')).to_be_visible();assert len(a.writes)==5
 a.memo=True;open('2026-11');memo=n.get_by_role('button',name='メモを保存');n.get_by_label('内容',exact=True).fill('架空メモ');a.mode='hold';memo.click();expect(memo).to_be_disabled();open('2026-12');expect(n.get_by_label('内容',exact=True)).to_have_value('');r,row=a.save_hold;r.fulfill(json=row);open('2026-11');expect(n.get_by_text('保存済みのメモを確認しました。')).to_be_visible();assert len(a.writes)==6;expect(submit).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 open('2026-12');n.get_by_label('内容',exact=True).fill('ログアウトで破棄する入力');p.locator('#manageTab45').click();p.locator('#logout20').click();p.locator('#email20').wait_for();login(p);p.locator('#recordsTab49').click();n.locator(':scope > summary').click();open('2026-12');expect(n.get_by_label('内容',exact=True)).to_have_value('');p.wait_for_timeout(300);p.close();print('PASS actual entry: required, missing/committed/submit, retained inputs, conflict, denied/wrong scope, delayed memo, no double write, 320px 125%')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def mock(r):
  u=urlsplit(r.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort();raise AssertionError('external network from demo')
 p.route('**/*',mock);p.goto('https://fixture.invalid/demo-reflection-save-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'");p.get_by_role('button',name='振り返りを開く').click();p.get_by_label('振り返り（必須）').fill('架空の結果');p.locator('#outcome').select_option('lost');p.get_by_role('button',name='下書き保存').click();p.get_by_role('button',name='保存結果を確認').click();expect(p.get_by_text('保存済みの下書きを確認しました。')).to_be_visible();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS login-free local demo no external network')
with sync_playwright() as playwright:
 b=playwright.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox','--disable-dev-shm-usage']);run(b);demo(b);b.close()
