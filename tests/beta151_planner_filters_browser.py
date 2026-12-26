"""Actual beta schedule filters with isolated fictional planner API, no real writes."""
from pathlib import Path
from urllib.parse import urlsplit
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.planner_reads=[];self.planner_writes=[];self.fail_next=False
  def row(id,title,day,origin,site,kind='practice'):
   return dict(id=id,version='v1-'+id,origin=origin,series=None,payload=dict(event_date=day,end_date=day,title=title,event_type=kind,calendar_closure=False,calendar_location_id=site,start_time='09:00:00',end_time='10:30:00',location='架空会場',notes=None,attendance_required=True))
  self.plans=[row('d1','架空練習A','2026-12-12','draft','世田谷'),row('d2','架空練習B','2026-12-13','draft','横浜'),row('e1','架空大会C','2026-12-14','event',None,'competition'),row('e2','架空練習D','2026-12-15','event','世田谷')]
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/planner_read_120':
   assert self.role=='coach' and r.request.method=='POST';d=r.request.post_data_json;assert d['t']=='fixture-team';self.planner_reads.append(d)
   if self.fail_next:self.fail_next=False;return r.fulfill(status=503,json={})
   return r.fulfill(json=[x for x in self.plans if d['lo']<=x['payload']['event_date']<=d['hi']])
  if u.path=='/rest/v1/rpc/planner_write_120':
   assert self.role=='coach' and r.request.method=='POST';d=r.request.post_data_json;assert d['t']==d['dest']=='fixture-team';self.planner_writes.append(d)
   return r.fulfill(json=len(d['changes']))
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);cal=fixture(p,a,ROOT,True);button=cal.get_by_role('button',name='一括編集',exact=True)
 if role!='coach':expect(button).to_have_count(0);assert not a.planner_reads;p.close();print('PASS noncoach planner absent',role);return
 button.click();panel=cal.locator('.panel120');rows=panel.locator('.pick120:visible');expect(rows).to_have_count(4);expect(panel.get_by_text('2026-12 ／ 未公開 2件 ／ 公開済み 2件')).to_be_visible();count=len(a.planner_reads)
 apply=panel.get_by_role('button',name='選択した予定に反映');expect(apply).to_be_disabled();state=panel.get_by_label('表示する公開状態');state.select_option('draft');expect(rows).to_have_count(2);panel.get_by_label('表示中の予定をすべて選択').check();expect(panel.get_by_text('2件を選択',exact=True)).to_be_visible();expect(apply).to_be_enabled()
 panel.get_by_label('予定名・場所で検索').fill('架空練習Ａ');expect(rows).to_have_count(1);expect(panel.get_by_text('2件を選択（表示外 1件）')).to_be_visible();expect(apply).to_be_disabled();assert not a.planner_writes
 panel.get_by_role('button',name='選択をすべて解除').click();expect(panel.get_by_text('0件を選択',exact=True)).to_be_visible();panel.get_by_label('表示中の予定をすべて選択').check();expect(panel.get_by_text('1件を選択',exact=True)).to_be_visible();expect(apply).to_be_enabled();assert len(a.planner_reads)==count
 panel.get_by_role('button',name='絞り込みを解除').click();expect(rows).to_have_count(4);expect(panel.get_by_text('1件を選択',exact=True)).to_be_visible();panel.get_by_label('予定の種類で絞り込み').select_option('competition');expect(rows).to_have_count(1);expect(apply).to_be_disabled();panel.get_by_role('button',name='絞り込みを解除').click()
 panel.get_by_label('表示する拠点').select_option('世田谷');expect(rows).to_have_count(2);expect(apply).to_be_enabled();panel.get_by_label('予定名・場所で検索').fill('該当なし');expect(rows).to_have_count(0);expect(panel.get_by_text('選択した予定に表示外のものがあります。',exact=False)).to_be_visible();expect(apply).to_be_disabled()
 panel.get_by_role('button',name='絞り込みを解除').click();expect(rows).to_have_count(4);assert len(a.planner_reads)==count
 panel.locator('summary').filter(has_text='時間・場所・拠点・練習内容を変更').click();panel.get_by_label('予定名',exact=True).fill('架空変更A');p.once('dialog',lambda d:d.accept());apply.click();expect(cal.get_by_text('1件を保存しました。',exact=True)).to_be_visible();assert len(a.planner_writes)==1
 change=a.planner_writes[0]['changes'];assert len(change)==1 and change[0]['id']=='d1' and change[0]['origin']=='draft' and change[0]['op']=='draft' and change[0]['payload']['title']=='架空変更A'
 cal.get_by_role('button',name='未公開の予定（下書き）',exact=False).click();expect(rows).to_have_count(2);expect(state).to_be_hidden();expect(apply).to_be_disabled();panel.get_by_label('予定名・場所で検索').fill('なし');expect(rows).to_have_count(0);expect(panel.get_by_text('条件に合う予定はありません。')).to_be_visible();assert len(a.planner_writes)==1
 cal.get_by_role('button',name='予定をコピー',exact=True).click();panel.get_by_label('コピーの基準').select_option('date');panel.get_by_role('button',name='⑥ コピー内容をプレビュー').click();expect(panel.get_by_text('3件を登録 ／ 0件を除外')).to_be_visible();expect(panel.get_by_role('button',name='⑦ 下書きとして保存')).to_be_enabled();assert len(a.planner_writes)==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.locator('#logout20').click();expect(panel).to_have_count(0);p.close();print('PASS scope, filters, visible select, hidden selection write prevention, exact synthetic draft write, copy preview, logout',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role)
