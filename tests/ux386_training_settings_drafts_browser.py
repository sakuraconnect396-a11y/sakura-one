"""Training-setting edits survive scoped refresh and a different row's save."""
import sys,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.settings_reads=[];self.patches=[];self.adds=[];self.mode='ok';self.held=None;self.hold=False
  self.setting_rows={team:{'training_categories':[dict(id='c1',team_id=team,label='架空種別'+prefix,sort_order=1,active=True,event_scope=[])],
    'training_metric_definitions':[dict(id='m1',team_id=team,label='架空集計'+prefix,sort_order=2,active=True,event_scope=['100m'],unit='回')]} for team,prefix in [('fixture-team',''),('fixture-other-team','B')]}
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);table=u.path.split('/')[-1];m=r.request.method
  if table in ('training_categories','training_metric_definitions') and (q.get('select')==['*'] or m in ('PATCH','POST')):
   assert self.role=='coach';team=r.request.post_data_json['team_id'] if m=='POST' else q['team_id'][0][3:]
   rows=self.setting_rows[team][table]
   if m=='GET':
    self.settings_reads.append((team,table))
    if self.mode=='fail':return r.fulfill(status=503,json={})
    if self.mode=='denied':return r.fulfill(status=403,json={'code':'42501'})
    return r.fulfill(json=rows)
   d=r.request.post_data_json
   if m=='POST':
    self.adds.append((team,table,d));rows.append(dict(id='new',team_id=team,label=d['label'],sort_order=3,active=True,event_scope=[],unit=d.get('unit','回')))
    return r.fulfill(status=204)
   assert m=='PATCH';row=next(x for x in rows if q['id']==['eq.'+x['id']])
   self.patches.append((team,table,row['id'],d))
   def done():row.update(d);r.fulfill(status=204)
   if self.hold:self.held=done;return
   return done()
  return super().respond(r)
def open_settings(p,cal):
 cal.get_by_role('button',name='⚙ 練習メニュー設定',exact=True).click()
 panel=p.locator('#trainingSettings38');expect(panel).to_be_visible()
 return panel
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 if role!='coach':
  expect(cal.get_by_role('button',name='⚙ 練習メニュー設定',exact=True)).to_have_count(0)
  assert not a.settings_reads and not a.patches and not a.adds;p.close();print('PASS family inaccessible',role,w,s,flush=True);return
 panel=open_settings(p,cal);labels=panel.locator('#trainingSettingsRows38').get_by_label('名称',exact=True)
 orders=panel.locator('#trainingSettingsRows38').get_by_label('表示順',exact=True)
 checks=panel.locator('#trainingSettingsRows38').get_by_label('表示する',exact=True)
 saves=panel.get_by_role('button',name='変更を保存',exact=True)
 status=panel.locator('#trainingSettingsStatus38');reload=panel.locator('#reloadTrainingSettings38')
 expect(labels.first).to_have_value('架空種別')
 labels.first.fill('未保存の種別');orders.first.fill('7');checks.first.uncheck()
 panel.locator(':scope>summary').click();p.wait_for_timeout(80);panel.locator(':scope>summary').click()
 if BASE:
  expect(labels.first).to_have_value('架空種別');expect(orders.first).to_have_value('1');expect(checks.first).to_be_checked()
  labels.first.fill('未保存の種別')
  labels.nth(1).fill('変更した集計');saves.nth(1).click()
  expect(labels.nth(1)).to_have_value('変更した集計');expect(labels.first).to_have_value('架空種別')
  assert len(a.patches)==1
  print('BASE fold and other row save discard draft',w,s,flush=True);p.close();return
 expect(status).to_contain_text('未保存入力 1件')
 expect(labels.first).to_have_value('未保存の種別');expect(orders.first).to_have_value('7');expect(checks.first).not_to_be_checked()
 labels.nth(1).fill('変更した集計');panel.get_by_label('対象種目',exact=True).fill('100m、200m')
 a.hold=True;saves.nth(1).click()
 for _ in range(60):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held and len(a.patches)==1
 expect(labels.nth(1)).to_be_disabled()
 expect(labels.first).to_be_enabled()
 labels.first.fill('保存中にも追記した種別')
 before=len(a.settings_reads);reload.click();saves.first.click()
 assert len(a.settings_reads)==before and len(a.patches)==1
 a.hold=False;a.held();a.held=None
 expect(status).to_contain_text('未保存入力 1件');expect(labels.nth(1)).to_have_value('変更した集計')
 expect(labels.first).to_have_value('保存中にも追記した種別');expect(orders.first).to_have_value('7');expect(checks.first).not_to_be_checked()
 assert a.patches[0][3]['event_scope']==['100m','200m']
 # A failed refresh hides inputs but successful scoped re-read restores them.
 a.mode='fail';reload.click();expect(status).to_contain_text('未保存入力は再取得後');expect(labels).to_have_count(0)
 a.mode='ok';reload.click();expect(labels.first).to_have_value('保存中にも追記した種別')
 # Conflict: retain prior text in a non-editable warning, not in the writable latest value.
 row=a.setting_rows['fixture-team']['training_categories'][0];row['label']='別端末の最新値'
 reload.click();expect(labels.first).to_have_value('別端末の最新値')
 expect(panel.get_by_text('未保存：保存中にも追記した種別',exact=False)).to_be_visible();expect(saves.first).to_be_disabled()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 panel.get_by_role('button',name='未保存入力を破棄').click();expect(saves.first).to_be_enabled();expect(status).to_have_text('設定を取得しました。');assert len(a.patches)==1
 labels.first.fill('改めて確認した種別');saves.first.click();expect(status).to_have_text('設定を取得しました。')
 expect(labels.first).to_have_value('改めて確認した種別');assert len(a.patches)==2
 # Adding a separate setting keeps independent unsaved input, then access denial clears it.
 labels.first.fill('設定追加前の入力');panel.locator('#trainingSettingLabel38').fill('追加した架空種別')
 panel.locator('#trainingSettingsForm38').get_by_role('button',name='追加',exact=True).click()
 expect(labels).to_have_count(3);expect(labels.first).to_have_value('設定追加前の入力')
 assert len(a.adds)==1
 a.mode='denied';reload.click();expect(status).to_contain_text('設定を取得できませんでした。');expect(labels).to_have_count(0)
 a.mode='ok';reload.click();expect(labels.first).to_have_value('改めて確認した種別')
 expect(status).to_have_text('設定を取得しました。')
 labels.first.fill('ログアウトで消える入力')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(labels).to_have_count(0)
 assert len(a.patches)==2 and len(a.adds)==1
 p.close();print('PASS fold, other save, 503 retry, conflict, add, 403, logout',w,s,flush=True)
def team_scope(b):
 p=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 a=API('coach');cal=fixture(p,a,ROOT,True);panel=open_settings(p,cal)
 labels=panel.locator('#trainingSettingsRows38').get_by_label('名称',exact=True)
 expect(labels.first).to_have_value('架空種別');labels.first.fill('他チームに出さない未保存入力')
 p.locator('#team21').select_option('fixture-other-team');expect(panel).not_to_have_js_property('open',True)
 panel=open_settings(p,cal);expect(labels.first).to_have_value('架空種別B')
 expect(panel.get_by_text('他チームに出さない未保存入力',exact=False)).to_have_count(0)
 p.locator('#team21').select_option('fixture-team');panel=open_settings(p,cal);expect(labels.first).to_have_value('架空種別')
 assert not a.patches and not a.adds
 labels.first.fill('旧チーム保存中');a.hold=True;panel.get_by_role('button',name='変更を保存').first.click()
 for _ in range(60):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held and len(a.patches)==1
 p.locator('#team21').select_option('fixture-other-team');panel=open_settings(p,cal);expect(labels.first).to_have_value('架空種別B')
 labels.first.fill('別チームの新規下書き')
 before=len(a.settings_reads);a.hold=False;a.held();a.held=None;p.wait_for_timeout(150)
 expect(labels.first).to_have_value('別チームの新規下書き');assert len(a.settings_reads)==before
 panel.get_by_role('button',name='変更を保存').first.click();expect(panel.locator('#trainingSettingsStatus38')).to_have_text('設定を取得しました。')
 assert len(a.patches)==2 and a.patches[-1][0]=='fixture-other-team' and a.patches[-1][3]['label']=='別チームの新規下書き'
 p.locator('#logout20').click();expect(labels).to_have_count(0);p.close();print('PASS same row ids across teams; draft reset and late old save does not touch new scope',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
   if not BASE:team_scope(b)
