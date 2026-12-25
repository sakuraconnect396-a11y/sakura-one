"""Exact beta180 / paired candidate, synthetic local route only; no real writes."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import diary_history_v1_browser as member

base=member.API
class API(base):
 def __init__(self,role):
  super().__init__(role)
  self.athletes['fixture-team'][0].update(event='800m.1500.',name='架空選手')
  self.created=[]
  self.history_rows[0]['training_metric_values']=[
   dict(metric_id='mold',value=3,training_metric_definitions=dict(label='旧計測項目',unit='回')),
   dict(metric_id='m800',value=2,training_metric_definitions=dict(label='架空800指標',unit='回')),
  ]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_metric_definitions' and 'event_scope' in q.get('select',[''])[0]:
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and r.request.method=='GET'
   return r.fulfill(json=[dict(id='m1500',label='架空1500指標',unit='回',event_scope=['1500m']),dict(id='m800',label='架空800指標',unit='回',event_scope=['800m']),dict(id='m100',label='架空100指標',unit='回',event_scope=['100m']),dict(id='mall',label='架空全員指標',unit='回',event_scope=[])])
  if u.path=='/rest/v1/rpc/save_training_session_039':
   body=r.request.post_data_json
   assert self.role=='athlete' and body['p_athlete_id']=='a' and body['p_team_id']=='fixture-team'
   if not body['p_edit']:
    self.created.append(body)
    return r.fulfill(json=body['p_request_id'])
  return super().respond(r)
member.API=API

def assert_fields(form,expected):
 for key in ['m1500','m800','mall','mold','m100']:
  field=form.locator(f'input[data-metric-id={key}]')
  if key in expected:expect(field).to_be_visible()
  else:expect(field).to_have_count(0)

def run(b,baseline=False):
 p,a,n=member.mount(b,'athlete')
 cards=n.locator('.family-diary-card-v1');expect(cards).to_have_count(30)
 form=n.locator('form.diary-form036').first
 expect(form.get_by_role('button',name='日誌を保存')).to_be_enabled()
 assert_fields(form,{'mall'} if baseline else {'m1500','m800','mall'})
 if not baseline:
  form.get_by_label('練習内容',exact=True).fill('架空の新規日誌')
  form.locator('input[data-metric-id=m1500]').fill('4')
  form.locator('input[data-metric-id=m800]').fill('2')
  form.locator('input[data-metric-id=mall]').fill('0')
  form.get_by_role('button',name='日誌を保存').click()
  expect(form.get_by_role('status')).to_contain_text('保存しました')
  assert len(a.created)==1 and a.created[0]['p_metrics']=={'m1500':4,'m800':2,'mall':0}
 first=cards.first
 first.locator('.diary-sheet-toggle134').click()
 first.get_by_role('button',name='編集',exact=True).click()
 editor=first.locator('form.diary-history-edit-v1')
 expect(editor.locator('input[data-metric-id=mall]')).to_be_visible()
 assert_fields(editor,{'mold','m800','mall'} if baseline else {'mold','m800','mall','m1500'})
 expect(editor.locator('input[data-metric-id=mold]')).to_have_value('3')
 expect(editor.locator('input[data-metric-id=m800]')).to_have_value('2')
 if not baseline:
  editor.locator('input[data-metric-id=m1500]').fill('6')
  editor.locator('input[data-metric-id=mall]').fill('0')
  editor.get_by_role('button',name='変更を保存').click()
  expect(editor).to_have_count(0)
  assert len(a.edits)==1 and a.edits[0]['p_request_id']=='log-065'
  assert a.edits[0]['p_metrics']=={'m1500':6,'mall':0},a.edits[0]['p_metrics']
 else:editor.get_by_role('button',name='取消',exact=True).click()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty()
 p.close()
 p,a,n=member.mount(b,'parent');picker=p.get_by_label('表示するお子さん');picker.select_option('a');n=p.locator('#member22 .family-diary-v1').first;
 if not n.evaluate('x=>x.open'):n.locator(':scope > summary').click()
 cards=n.locator('.family-diary-card-v1');expect(cards).to_have_count(30)
 expect(n.locator('input[data-metric-id]')).to_have_count(0)
 expect(n.get_by_role('button',name='編集',exact=True)).to_have_count(0)
 assert not a.created and not a.edits
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 print('PASS', 'baseline reproduces missing scoped fields' if baseline else 'candidate both scoped fields + shared, exact create/edit payload, no unintended changes, parent read-only & logout',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  opts=dict(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) if os.environ.get('SAKURA_TEST_ENGINE','chromium')=='chromium' else {}
  with getattr(pw,os.environ.get('SAKURA_TEST_ENGINE','chromium')).launch(**opts) as b:run(b,'--baseline' in sys.argv)
