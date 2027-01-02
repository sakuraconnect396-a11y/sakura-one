"""Fictional home joint practices: child identity, date ordering, compact list, no additional reads."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta201_parent_home_scope_browser import API as Base,TEAM_A,TEAM_B,TEAM_C
from diary_calendar_browser import DiaryCalendarAPI,fixture

ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv

class API(Base):
 def __init__(self):
  super().__init__();self.fail=set();self.joint_reads=[];self.reduced=False;self.excluded=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);t=q.get('team_id',[''])[0][3:];sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/team_members':
   return r.fulfill(json=[dict(role='parent',teams=dict(id=team,name=label)) for team,label in [(TEAM_A,'架空東チーム'),(TEAM_B,'架空西チーム'),(TEAM_C,'未連携チーム')]])
  if u.path=='/rest/v1/team_events' and sel=='id,team_id,event_date,start_time,title,location,cancelled':
   assert r.request.method=='GET' and t in (TEAM_A,TEAM_B)
   self.joint_reads.append((t,'events'))
   days=[18,20,22,24,26,28] if t==TEAM_A else [12,14,16,19,21,25]
   if self.reduced:days=days[:1]
   return r.fulfill(json=[dict(id=t+'-'+str(d),team_id=t,event_date=f'2026-12-{d:02d}',start_time='09:30:00',title=f'合同練習 ／ 架空{d}日',location='架空競技場',cancelled=False) for d in days]+[dict(id=t+'-forbidden',team_id=t,event_date='2026-12-13',start_time='09:00:00',title='合同練習 ／ 対象外',location='表示禁止会場',cancelled=False)])
  if u.path=='/rest/v1/team_events' and sel=='team_id,id,joint_ids_v1':
   assert r.request.method=='GET' and t in (TEAM_A,TEAM_B)
   self.joint_reads.append((t,'scope'))
   if t in self.fail:return r.fulfill(status=503,json={})
   ids=q['id'][0][4:-1].split(',')
   def targets(i):
    if self.excluded or i.endswith('forbidden'):return ['unrelated']
    if t==TEAM_B:return ['d']
    return ['a','sibling'] if i.endswith('20') else ['sibling'] if i.endswith('18') else ['a']
   return r.fulfill(json=[dict(id=i,team_id=t,joint_ids_v1=targets(i)) for i in ids])
  return super().respond(r)

def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API() if role=='parent' else DiaryCalendarAPI(role)
 fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 h=p.locator('#homeMenus45')
 if role!='parent':
  expect(h.locator('.homeMonth52')).to_be_visible();expect(h.locator('[data-parent-joint-ux315]')).to_have_count(0)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  p.locator('#logout20').click();expect(h).to_be_empty();p.close();print('PASS unchanged home',role,width,scale,flush=True);return
 expect(h.get_by_text('合同練習 ／ 架空25日',exact=True)).to_be_attached()
 assert all(t in (TEAM_A,TEAM_B) for t,_ in a.joint_reads)
 expect(h.get_by_text('表示禁止会場',exact=False)).to_have_count(0)
 if BASE:
  cards=h.locator('section.homeCard52').filter(has_text='合同練習 ／ 架空')
  expect(cards).to_have_count(12)
  assert '架空18日' in cards.first.inner_text()
  assert '架空きょうだい' not in cards.first.inner_text()
  print('BASELINE parent joint',width,scale,'12 cards, dates out of order, missing child, height',h.evaluate('e=>e.getBoundingClientRect().height'),flush=True);p.close();return
 joint=h.locator('[data-parent-joint-ux315]')
 expect(joint).to_have_count(1)
 entries=joint.locator('[data-parent-joint-row-ux315]')
 expect(entries).to_have_count(12)
 assert entries.evaluate_all('es=>es.map(e=>e.dataset.date)')==sorted(entries.evaluate_all('es=>es.map(e=>e.dataset.date)'))
 expect(entries.first).to_contain_text('架空12日')
 expect(entries.first).to_contain_text('架空西チーム')
 expect(entries.first).to_contain_text('09:30')
 expect(entries.first).to_contain_text('対象のお子さん：架空 Ａ')
 expect(entries.nth(3)).to_be_hidden()
 assert sum(1 for e in entries.all() if e.is_visible())==3
 assert a.joint_reads[-4:]==[(TEAM_A,'events'),(TEAM_A,'scope'),(TEAM_B,'events'),(TEAM_B,'scope')]
 reads_before=list(a.joint_reads)
 print('PASS compact',width,scale,'height',h.evaluate('e=>e.getBoundingClientRect().height'),flush=True)
 expand=joint.locator('details summary');expect(expand).to_contain_text('あと9件')
 expand.click()
 expect(entries.last).to_be_visible()
 e18=entries.filter(has_text='架空18日');expect(e18).to_contain_text('対象のお子さん：架空きょうだい');expect(e18).not_to_contain_text('架空 Ａ')
 e20=entries.filter(has_text='架空20日');expect(e20).to_contain_text('架空 Ａ');expect(e20).to_contain_text('架空きょうだい')
 expand.click();expect(entries.last).to_be_hidden()
 assert a.joint_reads==reads_before
 a.fail={TEAM_B};p.locator('#homeTab45').click()
 expect(h.get_by_text('合同練習を確認できません',exact=False)).to_be_visible()
 expect(entries).to_have_count(6);expect(joint).not_to_contain_text('架空西チーム')
 a.fail={TEAM_A};p.locator('#homeTab45').click()
 expect(h.get_by_text('合同練習を確認できません',exact=False)).to_be_visible()
 expect(entries).to_have_count(6);expect(joint).not_to_contain_text('架空東チーム')
 a.fail={TEAM_A,TEAM_B};p.locator('#homeTab45').click()
 expect(h.get_by_text('合同練習を確認できません',exact=False)).to_be_visible();expect(joint).to_have_count(0)
 a.fail.clear();a.excluded=True;before=len(a.joint_reads);p.locator('#homeTab45').click()
 for _ in range(100):
  if len(a.joint_reads)>=before+4:break
  p.wait_for_timeout(50)
 assert len(a.joint_reads)==before+4
 p.wait_for_function("!document.querySelector('[data-parent-joint-ux315]') && !document.querySelector('#homeMenus45').textContent.includes('合同練習を確認できません')")
 expect(joint).to_have_count(0)
 a.excluded=False;a.reduced=True;p.locator('#homeTab45').click()
 expect(entries).to_have_count(2);expect(joint.locator('details')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1') and not a.writes
 p.locator('#logout20').click();expect(h).to_be_empty()
 p.close()

if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for width,scale in ((320,125),(390,200)):
    for role in (('parent',) if BASE else ('parent','athlete','coach')):run(b,role,width,scale)
