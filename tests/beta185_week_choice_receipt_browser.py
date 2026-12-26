"""Synthetic family calendar: exact weekly settings receipt/readback and new weekdays."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1])
class API(DiaryCalendarAPI):
 def __init__(self,role,store=None):
  super().__init__(role);self.linked_sibling=role=='parent';self.mode='bad-team';self.old_schema=False
  self.store=store if store is not None else {'row':dict(team_id='fixture-team',athlete_id='a',course='weekly',days=4,age_band='elementary',revision='initial')}
  self.writes=[];self.week_reads=0;self.fee_reads=0;self.held=None
 @property
 def shared(self):return self.store['row']
 @shared.setter
 def shared(self,value):self.store['row']=value
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);method=r.request.method
  if u.path=='/rest/v1/practice_week_090' and self.role!='coach':
   if method=='GET':
    if q.get('athlete_id')==['eq.sibling']:return r.fulfill(json=[])
    assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a']
    self.week_reads+=1
    if self.old_schema and q.get('select')==['age_band']:return r.fulfill(status=400,json={'code':'42703'})
    if self.old_schema:return r.fulfill(json=[{k:v for k,v in self.shared.items() if k!='age_band'}] if self.shared else [])
    return r.fulfill(json=[self.shared] if self.shared else [])
   d=r.request.post_data_json;self.writes.append((method,d,dict(q)))
   if method=='PATCH':
    assert self.shared and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['revision']==['eq.'+self.shared['revision']]
    result=dict(self.shared,**d)
   else:
    assert method=='POST' and self.shared is None and d['team_id']=='fixture-team' and d['athlete_id']=='a' and d['revision'];result=dict(d)
   if self.mode=='bad-team':result['team_id']='other-team'
   elif self.mode=='bad-revision':result['revision']='not-the-requested-revision'
   elif self.mode=='lost-ack':self.shared=result;return r.fulfill(status=503,json={})
   elif self.mode=='success':self.shared=result
   elif self.mode=='hold':self.shared=result;self.held=(r,result);return
   return r.fulfill(json=[result])
  if u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and self.role!='coach':
   if q.get('athlete_id')==['eq.sibling']:return r.fulfill(json=[])
   return r.fulfill(json=[dict(event_id='friday',athlete_id='a',status='attending',reason=None,updated_at='2026-12-09T09:00:00Z',team_events=dict(title='架空の金曜練習',event_date='2026-12-11',end_date=None,event_type='practice',notes=None,location='架空会場',calendar_location_id=None,start_time='17:00:00'))])
  if '/monthly_fees' in u.path or '/fee_courses' in u.path or '/athlete_fee_settings' in u.path:
   self.fee_reads+=1;assert self.role=='parent';return r.fulfill(json=[])
  return super().respond(r)
def mount(b,role,empty=False,store=None):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role,store);a.shared=None if empty else a.shared;cal=fixture(p,a,root,True)
 week=cal.locator('.week90');expect(week.locator('summary')).to_be_visible()
 if not week.evaluate('x=>x.open'):week.locator('summary').click()
 return p,a,cal,week
def choose(week,course='free',age='secondary_plus',days=('火曜','金曜')):
 week.get_by_label('通い方（必須）').select_option(course);week.get_by_label('対象区分').select_option(age)
 for day in days:week.get_by_label(day,exact=True).check()
def save(w):return w.get_by_role('button',name='曜日を保存')
def reload(w):return w.get_by_role('button',name='曜日と出欠を再取得')
def baseline(b):
 p,a,cal,w=mount(b,'athlete')
 choose(w);save(w).click();expect(w.locator('summary')).to_contain_text('フリー・中学生以上')
 assert a.shared['course']=='weekly' and not a.fee_reads
 p.close();print('BASELINE wrong-team receipt falsely shows shared setting saved',flush=True)
def candidate(b,role):
 p,a,cal,w=mount(b,role)
 expect(cal.locator('.upcoming97')).not_to_contain_text('架空の金曜練習')
 choose(w);save(w).click();expect(w.locator('summary')).to_contain_text('保存結果の確認が必要')
 expect(save(w)).to_be_disabled();expect(w.get_by_label('通い方（必須）')).to_be_disabled()
 assert len(a.writes)==1 and a.shared['course']=='weekly'
 # Different parent change arrives; read-only confirmation displays canonical
 # latest and offers an explicit restore using fresh revision.
 a.shared=dict(team_id='fixture-team',athlete_id='a',course='weekly',days=8,age_band='elementary',revision='parent-change')
 reload(w).click();expect(w.locator('summary')).to_contain_text('週1・小学生・水')
 expect(w.get_by_role('button',name='送信前の選択に戻す')).to_be_visible();assert len(a.writes)==1
 w.get_by_role('button',name='送信前の選択に戻す').click();expect(w.get_by_label('通い方（必須）')).to_have_value('free')
 expect(w.get_by_label('火曜',exact=True)).to_be_checked();expect(w.get_by_label('金曜',exact=True)).to_be_checked()
 a.mode='bad-revision';save(w).click();expect(w.locator('summary')).to_contain_text('保存結果の確認が必要')
 assert len(a.writes)==2 and a.writes[-1][2]['revision']==['eq.parent-change']
 reload(w).click();expect(w.get_by_role('button',name='送信前の選択に戻す')).to_be_visible()
 w.get_by_role('button',name='送信前の選択に戻す').click()
 a.mode='lost-ack';save(w).click();expect(save(w)).to_be_disabled()
 expect(w.locator('summary')).to_contain_text('保存結果の確認が必要')
 before=len(a.writes);reload(w).click();expect(w.locator('summary')).to_contain_text('フリー・中学生以上・火・金')
 expect(cal.locator('.upcoming97')).to_contain_text('架空の金曜練習');assert len(a.writes)==before and a.shared['days']==36
 # After successful exact receipt the schedule is read again, using new weekdays.
 if not w.evaluate('x=>x.open'):w.locator('summary').click()
 choose(w,'weekly','elementary',('火曜',));a.mode='success';previous_reads=a.week_reads;save(w).click();expect(w.locator('summary')).to_contain_text('週1・小学生・火')
 expect(cal.locator('.upcoming97')).not_to_contain_text('架空の金曜練習');assert a.week_reads>previous_reads
 if role=='athlete':assert a.fee_reads==0
 p.locator('#logout20').click();expect(cal.locator('.week90')).to_have_count(0);p.close()
 # First-time row insert has explicit revision and exact readback.
 p,a,cal,w=mount(b,role,True)
 choose(w,'weekly','secondary_plus',('金曜',));a.mode='success';save(w).click()
 expect(w.locator('summary')).to_contain_text('週1・中学生以上・金')
 assert len(a.writes)==1 and a.writes[0][0]=='POST' and a.writes[0][1]['revision']==a.shared['revision']
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role=='athlete':assert a.fee_reads==0
 p.close();print('PASS',role,'scope/revision rejection, read-only recovery, restore + CAS, lost ACK, policy refresh, new insert, no athlete fees',flush=True)
def late_response(b):
 p,a,cal,w=mount(b,'parent');a.mode='hold';choose(w);save(w).click()
 for _ in range(50):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
 expect(w.locator('summary')).not_to_contain_text('架空 Ａの通い方')
 r,result=a.held;r.fulfill(json=[result]);expect(w.locator('summary')).not_to_contain_text('フリー・中学生以上・火・金')
 assert len(a.writes)==1
 p.locator('#logout20').click();expect(cal.locator('.week90')).to_have_count(0);p.close()
 print('PASS delayed write receipt cannot restore old child settings after sibling switch',flush=True)
def shared_roles(b):
 store={'row':dict(team_id='fixture-team',athlete_id='a',course='weekly',days=4,age_band='elementary',revision='initial')}
 p,a,cal,w=mount(b,'athlete',store=store);q,g,other,v=mount(b,'parent',store=store)
 a.mode='success';choose(w);save(w).click();expect(w.locator('summary')).to_contain_text('フリー・中学生以上・火・金')
 reload(v).click();expect(v.locator('summary')).to_contain_text('フリー・中学生以上・火・金')
 if not v.evaluate('x=>x.open'):v.locator('summary').click()
 g.mode='success';choose(v,'weekly','elementary',('金曜',));save(v).click();expect(v.locator('summary')).to_contain_text('週1・小学生・金')
 if not w.evaluate('x=>x.open'):w.locator('summary').click()
 reload(w).click();expect(w.locator('summary')).to_contain_text('週1・小学生・金')
 if not w.evaluate('x=>x.open'):w.locator('summary').click()
 a.old_schema=True;reload(w).click();expect(w.locator('summary')).to_contain_text('週1・金')
 if not w.evaluate('x=>x.open'):w.locator('summary').click()
 expect(w.get_by_label('対象区分')).to_have_count(0);expect(w.get_by_text('この環境では対象区分の設定をまだ利用できません。')).to_be_visible()
 assert not a.fee_reads;p.close();q.close();print('PASS independent linked accounts share one row in both directions, older age schema supported',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   if '--baseline' in sys.argv:baseline(b)
   else:
    for role in ['athlete','parent']:candidate(b,role)
    shared_roles(b);late_response(b)
