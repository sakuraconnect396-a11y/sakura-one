"""Actual competition entry and PB/coach ranking with distinct event/unit preservation."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
UUID=lambda i:f'00000000-0000-0000-0000-{i:012d}'
def rec(id,event,v,unit='seconds',date='2026-12-10',name=None):
 return dict(id=id,competition_date=date,competition_name=name or '架空大会 '+id,event=event,result_value=v,result_unit=unit,wind=None,official=True,approval_status='approved',notes='架空備考')
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.writes=[];self.lost=False
  self.original=[rec('r1','1500',280),rec('r2','１５００Ｍ',270),rec('r3','1500m',275),rec('r4','5km',960),rec('r5','5000m',950),rec('r6','走幅跳び',4.8,'meters'),rec('r7','走幅跳',4.6,'meters'),rec('r8','1マイル',300)]
  self.records={'a':[r.copy() for r in self.original],'c':[rec('c1','1500m',290)],'sibling':[rec('s1','800m',140)]}
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event'] and q.get('status')==['eq.active']:
   assert self.role=='coach';return r.fulfill(json=[dict(id='a',name='架空 Ａ'),dict(id='c',name='架空C')] if q['offset']==['0'] else [])
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,status,competition_category'] and q.get('order')==['id.asc']:
   assert self.role=='coach';return r.fulfill(json=[] if 'id' in q else [dict(id=UUID(1),name='架空 Ａ',grade='中学1年',status='active',competition_category='male'),dict(id=UUID(2),name='架空C',grade='中学2年',status='active',competition_category='male')])
  if u.path=='/rest/v1/competition_records':
   if m=='POST':
    assert self.role in ('coach','athlete');d=r.request.post_data_json
    assert d['team_id']=='fixture-team' and d['athlete_id']=='a' and d['approval_status']==('approved' if self.role=='coach' else 'pending')
    assert d['id'] not in {x['id'] for x in self.records['a']}
    self.writes.append(d);self.records['a'].insert(0,d)
    if self.lost:return r.fulfill(status=503,json={})
    return r.fulfill(json=[dict(id=d['id'])])
   if q.get('select')==['id'] and 'id' in q:
    who=q['athlete_id'][0][3:];id=q['id'][0][3:]
    return r.fulfill(json=[dict(id=id) for row in self.records[who] if row['id']==id])
   if q.get('order')==['competition_date.desc,id.desc']:
    who=q['athlete_id'][0][3:];assert q['team_id']==['eq.fixture-team'] and who in self.records
    if self.role=='parent':assert 'notes' not in q['select'][0]
    fields=q['select'][0].split(',');return r.fulfill(json=[{k:v for k,v in x.items() if k in fields} for x in self.records[who]] if q['offset']==['0'] else [])
   if q.get('order')==['id.asc']:
    assert self.role=='coach' and q['official']==['eq.true'] and q['approval_status']==['eq.approved']
    records=[(UUID(1),'1500',280),(UUID(1),'１５００Ｍ',270),(UUID(2),'1500m',275),(UUID(2),'5000m',950),(UUID(2),'5km',960)]
    return r.fulfill(json=[] if 'id' in q else [dict(rec(UUID(100+i),event,v),athlete_id=a) for i,(a,event,v) in enumerate(records)])
  return super().respond(r)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope>summary').click();panel.locator('#competitionAthlete56').select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope>summary').click()
 expect(panel.locator('[data-competition-record=r1]')).to_be_visible()
 return p,a,panel
def run(b,role):
 p,a,panel=mount(b,role)
 cards=panel.locator('.pb145-card')
 if BASE:
  expect(cards).to_have_count(8)
  if role!='parent':
   entry=panel.locator('.competitionEntry165');entry.locator('summary').click();f=entry.locator('form')
   f.locator('[name=name]').fill('新規表記揺れ');f.locator('[name=event]').fill('１５００');f.locator('[name=result]').fill('4:20.00');f.locator('button[type=submit]').click()
   expect(panel.get_by_text('新規表記揺れ',exact=True)).to_be_visible();assert a.writes[0]['event']=='1500'
  p.close();print('BASELINE duplicate event groups and raw numeric entry',role);return
 expect(cards).to_have_count(5)
 expect(cards.filter(has_text='1500m')).to_have_count(1);expect(cards.filter(has_text='1500m')).to_contain_text('4:30.00')
 expect(cards.filter(has_text='走幅跳')).to_contain_text('4.80 m')
 expect(cards.filter(has_text='5km')).to_have_count(1);expect(cards.filter(has_text='5000m')).to_have_count(1);expect(cards.filter(has_text='1マイル')).to_have_count(1)
 expect(panel.locator('[data-competition-record=r2]')).to_contain_text('１５００Ｍ')
 filt=panel.get_by_label('記録の種目');filt.select_option('1500m');expect(panel.locator('[data-competition-record]:visible')).to_have_count(3);filt.select_option('')
 if role=='parent':
  expect(panel.get_by_label('種目を選ぶ')).to_have_count(0);assert not a.writes
  p.close();print('PASS parent read-only normalized PB, original record text, distinct track/road');return
 entry=panel.locator('.competitionEntry165')
 def openf():
  if not entry.evaluate('e=>e.open'):entry.locator('summary').click()
  return entry.locator('form')
 f=openf();event=f.locator('[name=event]');choice=f.get_by_label('種目を選ぶ');unit=f.locator('[name=unit]');res=f.locator('[name=result]')
 expect(choice.locator('optgroup')).to_have_count(10)
 f.locator('[name=name]').fill('複数種目の誤入力');event.fill('1500.3000');res.fill('4:20');f.locator('button[type=submit]').click()
 expect(f.get_by_text('競技記録は1種目ずつ登録してください。')).to_be_visible();assert not a.writes
 choice.select_option('走幅跳');expect(event).to_have_value('走幅跳');expect(unit).to_have_value('meters')
 f.locator('[name=name]').fill('新規架空跳躍');res.fill('5.20');unit.select_option('points')
 f.locator('button[type=submit]').click();expect(f.get_by_text('選択した種目の記録の種類を確認してください。')).to_be_visible();assert not a.writes
 unit.select_option('meters');f.locator('button[type=submit]').click();expect(panel.get_by_text('新規架空跳躍',exact=True)).to_be_visible();assert a.writes[-1]['event']=='走幅跳' and a.writes[-1]['result_unit']=='meters'
 f=openf();f.locator('[name=name]').fill('新規表記揺れ');event.fill('１５００.');res.fill('4:20.00');expect(event).to_have_value('1500m');expect(choice).to_have_value('1500m');expect(unit).to_have_value('seconds')
 a.lost=True;f.locator('button[type=submit]').click();verify=f.get_by_role('button',name='登録状況を確認する');expect(verify).to_be_visible();expect(choice).to_be_disabled();assert a.writes[-1]['event']=='1500m'
 verify.click();expect(panel.get_by_text('新規表記揺れ',exact=True)).to_be_visible();assert len(a.writes)==2
 f=openf();a.lost=False;f.locator('[name=name]').fill('新規ロード特例');event.fill('2.5kmロード');res.fill('10:00');expect(choice).to_have_value('')
 f.locator('button[type=submit]').click();expect(panel.get_by_text('新規ロード特例',exact=True)).to_be_visible();assert a.writes[-1]['event']=='2.5kmロード'
 # No mutation of previously saved event labels.
 for old in a.original:assert next(x for x in a.records['a'] if x['id']==old['id'])==old
 if role=='coach':
  ranks=p.locator('#rankingMenuV1');ranks.locator(':scope>summary').click();r=ranks.locator('#teamRanking68');r.locator(':scope>summary').click()
  select=r.get_by_label('ランキング種目');expect(select.locator('option')).to_have_count(3)
  select.select_option('["1500m","seconds"]');expect(r.locator('[data-ranking-card]')).to_have_count(2);expect(r.locator('[data-ranking-card]').first).to_contain_text('4:30.00')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('.pb145-card')).to_have_count(0)
 p.close();print('PASS',role,'known aliases/PB/filter, official group choices, unit guard, lost ACK, custom literal and original records unchanged')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
