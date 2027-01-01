"""Refresh only the same authorized athlete ranking and compatible filters."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import ranking_share_cutover_browser as rank
BASE='--baseline' in sys.argv
class API(rank.API):
 def __init__(self,role):
  super().__init__(role);self.events=['800m','1500m'];self.locations_mode='ok';self.loc_hold=None;self.loc_calls=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path.endswith('ranking_event_options_v1'):
   assert self.role=='athlete';return r.fulfill(json=[dict(event=e,result_unit='seconds') for e in self.events])
  if u.path=='/rest/v1/team_locations' and q.get('select')==['id,name,is_active']:
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team']
   self.loc_calls.append(q);rows=[dict(id='fixture-east',name='架空東',is_active=True),dict(id='fixture-west',name='架空西',is_active=True)]
   if self.locations_mode=='hold':self.loc_hold=(r,rows);return
   if self.locations_mode=='fail':return r.fulfill(status=503,json={})
   if self.locations_mode=='removed':rows=rows[1:]
   return r.fulfill(json=rows)
  return super().respond(r)
rank.API=API
class Width:
 def __init__(self,b,w,s):self.b=b;self.w=w;self.s=s
 def new_page(self,*a,**kw):
  kw['viewport']={'width':self.w,'height':844};p=self.b.new_page(*a,**kw);old=p.add_init_script
  def init(*a,**kw):
   if a:a=(a[0].replace('125%',f'{self.s}%'),*a[1:])
   return old(*a,**kw)
  p.add_init_script=init;return p
def wait(p,cond):
 for _ in range(100):
  if cond():return
  p.wait_for_timeout(25)
 assert cond()
def read_payload(a):
 return [x for path,x in a.calls if path.endswith('ranking_read_rows_v1')][-1]
def test(b,role,w,s):
 for r in rank.settings:r['enabled']=r['ranking_key'] in ('distance','competition')
 p,a,panel=rank.get(Width(b,w,s),role)
 if role!='athlete':
  expect(panel.locator('.rank-v1-setting')).to_have_count(2 if role=='parent' else 3)
  expect(panel.get_by_role('button',name='ランキングを表示')).to_have_count(0)
  assert not a.rank_reads and not a.writes
  p.locator('#logout20').click();p.close();print('PASS nonviewer roles unchanged',role,w,s,flush=True);return
 kind=panel.get_by_label('ランキング',exact=True);period=panel.get_by_label('期間',exact=True);gender=panel.get_by_label('男女',exact=True);school=panel.get_by_label('学年・所属区分',exact=True);event=panel.get_by_label('種目',exact=True);venue=panel.get_by_label('集計する拠点',exact=True);run=panel.get_by_role('button',name='ランキングを表示');reload=panel.get_by_role('button',name='ランキングを更新');cards=panel.locator('[data-ranking-card]')
 expect(cards).to_have_count(3)
 kind.select_option('competition');period.select_option('week');event.select_option(label='1500m（タイム）');gender.select_option('male');school.select_option('junior');run.click();expect(cards).to_have_count(3)
 wanted=read_payload(a);assert wanted['k']=='competition' and wanted['ev']=='1500m' and wanted['loc'] is None
 before=[x.input_value() for x in (kind,period,gender,school,event)]
 n=a.rank_reads;reload.click();expect(cards).to_have_count(3)
 after=[x.input_value() for x in (kind,period,gender,school,event)]
 if BASE:
  assert after==['distance','month','all','all',''] and before!=after and read_payload(a)['k']=='distance'
  print('BASE reset 5 selections and queried distance',w,s,flush=True);p.close();return
 assert before==after and a.rank_reads==n+1 and read_payload(a)==wanted
 # Failed settings read clears visible results; same-scope retry restores filters.
 a.settings_mode='denied';reload.click();expect(cards).to_have_count(0)
 expect(panel.get_by_text('ランキングの公開状況を確認できません。ランキングを更新してください。',exact=True)).to_be_visible();assert a.rank_reads==n+1
 a.settings_mode='ok';reload.click();expect(cards).to_have_count(3);assert read_payload(a)==wanted
 # Revoked event cannot be silently substituted with the first one.
 a.events=['800m'];n=a.rank_reads;reload.click();expect(event).to_have_value('');expect(run).to_be_disabled()
 expect(panel.get_by_text('以前の種目を確認できません。種目を選択し直してください。')).to_be_visible();assert a.rank_reads==n
 event.select_option(label='800m（タイム）');run.click();expect(cards).to_have_count(3);assert read_payload(a)['ev']=='800m'
 kind.select_option('distance');period.select_option('year');venue.select_option('fixture-east');run.click();expect(cards).to_have_count(3)
 wanted=read_payload(a);assert wanted['loc']=='fixture-east';n=a.rank_reads
 # No fallback all-sites query while fresh location options are pending.
 a.locations_mode='hold';reload.click();wait(p,lambda:a.loc_hold is not None);expect(run).to_be_disabled();assert a.rank_reads==n
 route,rows=a.loc_hold;a.loc_hold=None;route.fulfill(json=rows);a.locations_mode='ok'
 expect(cards).to_have_count(3);expect(venue).to_have_value('fixture-east');expect(period).to_have_value('year');expect(gender).to_have_value('male');expect(school).to_have_value('junior')
 assert read_payload(a)==wanted and a.rank_reads==n+1
 # Failed/removed location must be explicitly selected again.
 a.locations_mode='fail';n=a.rank_reads;reload.click();expect(panel.get_by_text('以前の拠点を確認できません。集計する拠点を選択し直してください。')).to_be_visible();expect(run).to_be_disabled();expect(cards).to_have_count(0);assert a.rank_reads==n
 a.locations_mode='removed';reload.click();expect(run).to_be_disabled();expect(cards).to_have_count(0);assert a.rank_reads==n
 venue.select_option('');run.click();expect(cards).to_have_count(3);assert read_payload(a)['loc'] is None and a.rank_reads==n+1
 # Revoking the selected ranking does not automatically query another metric.
 rank.settings[0]['enabled']=False;n=a.rank_reads;reload.click();expect(kind).to_have_value('');expect(run).to_be_disabled();expect(cards).to_have_count(0);assert a.rank_reads==n
 expect(panel.get_by_text('選択していたランキングは確認できません。ランキングを選択し直してください。')).to_be_visible()
 kind.select_option('competition');event.select_option(label='800m（タイム）');run.click();expect(cards).to_have_count(3);assert read_payload(a)['k']=='competition'
 # A delayed restore on a departed viewer must not render or auto-query.
 rank.settings[0]['enabled']=True;a.locations_mode='ok';reload.click();expect(cards).to_have_count(3)
 kind.select_option('distance');venue.select_option('fixture-west');run.click();expect(cards).to_have_count(3)
 n=a.rank_reads;a.locations_mode='hold';a.loc_hold=None;reload.click();wait(p,lambda:a.loc_hold is not None)
 expect(run).to_be_disabled();assert a.rank_reads==n
 p.locator('#scheduleTab49').click();route,rows=a.loc_hold;route.fulfill(json=rows);p.wait_for_timeout(250)
 expect(cards).to_have_count(0);assert a.rank_reads==n
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#athleteRankingGroups167')).to_be_empty()
 p.close();print('NEW preserved all five selections + exact RPC, scope/retry/revoked event/kind/venue, no writes',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('athlete','parent','coach'):
    for w,s in ((320,125),(390,200)):test(b,role,w,s)
