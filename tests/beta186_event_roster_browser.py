"""Synthetic competition creation and attendee selection through actual beta forms."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class Store:
 def __init__(self):self.events={};self.rosters={};self.posts=[];self.calls=[];self.mode='ok';self.rpc_mode='ok';self.wrong=False
class API(DiaryCalendarAPI):
 def __init__(self,role,store):
  super().__init__(role);self.store=store;self.linked_sibling=role=='parent'
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method;s=self.store
  if u.path=='/rest/v1/team_events':
   if m=='POST' and r.request.post_data_json.get('event_type')=='competition':
    assert self.role=='coach';d=r.request.post_data_json
    assert d['team_id']=='fixture-team' and d.get('id') and 'athlete_ids' not in d and d['attendance_required'] and not d['cancelled']
    s.posts.append(d.copy())
    if s.mode=='missing':return r.fulfill(status=503,json={})
    assert d['id'] not in s.events
    s.events[d['id']]=dict(calendar_goal=None,calendar_closure=False,end_time=None,**{k:v for k,v in d.items() if k not in ('calendar_goal','calendar_closure','end_time')})
    s.events[d['id']].update(d);s.rosters[d['id']]=set()
    if s.mode=='lost':return r.fulfill(status=503,json={})
    return r.fulfill(json=[dict(id=d['id'])])
   if m=='GET' and 'id' in q and 'calendar_discipline' in q.get('select',[''])[0]:
    id=q['id'][0][3:];row=s.events.get(id)
    assert self.role=='coach' and q['team_id']==['eq.fixture-team']
    if not row:return r.fulfill(json=[])
    return r.fulfill(json=[dict(row,team_id='wrong-team') if s.wrong else row])
   if m=='GET' and 'calendar_discipline' in q.get('select',[''])[0]:
    return r.fulfill(json=list(s.events.values()) if q.get('team_id')==['eq.fixture-team'] else [])
  if u.path=='/rest/v1/rpc/register_event_athletes':
   assert self.role=='coach';d=r.request.post_data_json;assert d['p_team_id']=='fixture-team'
   ids=d['p_athlete_ids'];assert ids and set(ids)<=set(['a','c']) and len(set(ids))==len(ids)
   id=d['p_event_id'];assert id in s.events;s.calls.append(d.copy())
   if s.rpc_mode=='partial':s.rosters[id].add(ids[0]);return r.fulfill(status=503,json={})
   s.rosters[id].update(ids)
   if s.rpc_mode=='lost':return r.fulfill(status=503,json={})
   return r.fulfill(json=len(ids))
  if u.path=='/rest/v1/event_attendance' and m=='GET':
   if q.get('event_id',[''])[0].startswith('in.(') and q.get('select')==['team_id,event_id,athlete_id,status'] and not q.get('status'):
    assert self.role=='coach' and q['team_id']==['eq.fixture-team'] and q.get('order')==['event_id']
    who=q['athlete_id'][0][3:];ids=q['event_id'][0][4:-1].split(',')
    return r.fulfill(json=[dict(team_id='fixture-team',event_id=id,athlete_id=who,status='attending') for id in ids if who in s.rosters.get(id,set())])
   if 'event_id' in q and q['event_id'][0][3:] in s.events:
    id=q['event_id'][0][3:];assert q['team_id']==['eq.fixture-team']
    if self.role=='coach':assert 'athlete_id' not in q;who=None
    else:
     assert q.get('select')==['team_id,event_id,athlete_id,status']
     who=q['athlete_id'][0][3:];assert who in ('a','sibling')
    rows=[dict(team_id='fixture-team',event_id=id,athlete_id=a,status='attending',reason=None,athletes=dict(name='架空'+a,status='active')) for a in sorted(s.rosters[id]) if who is None or a==who]
    return r.fulfill(json=rows)
   if self.role in ('athlete','parent') and q.get('team_events.attendance_required')==['eq.true']:
    who=q['athlete_id'][0][3:];return r.fulfill(json=[dict(event_id=i,athlete_id=who,team_id='fixture-team',status='attending',reason=None,updated_at='2026-12-11T00:00:00Z',team_events=e) for i,e in s.events.items() if who in s.rosters[i]])
  return super().respond(r)
def mount(b,role,s):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.on('dialog',lambda d:d.accept());api=API(role,s);cal=fixture(p,api,ROOT,True);return p,api,cal
def create(cal,title):
 cal.get_by_role('button',name='予定を作成',exact=True).click()
 f=cal.locator('form.schedule-editor037')
 f.get_by_role('button',name='大会',exact=True).click()
 f.locator('[name=title]').fill(title);f.locator('[name=start]').fill('2026-12-18')
 return f
def pick(f):
 roster=f.locator('.event-roster186');expect(roster).to_be_visible()
 expect(roster.get_by_text('架空B',exact=True)).to_have_count(0);expect(roster.get_by_text('別チーム選手',exact=True)).to_have_count(0)
 roster.get_by_label('選手の氏名で検索').fill('Ａ')
 roster.get_by_label('架空 Ａ').check();roster.get_by_label('選手の氏名で検索').fill('C')
 roster.get_by_label('架空C').check();expect(roster.locator('summary')).to_contain_text('2人選択')
 return roster
def coach(b,s):
 p,a,cal=mount(b,'coach',s);f=create(cal,'架空小学生大会')
 if '--baseline' in sys.argv:
  expect(f.locator('.event-roster186')).to_have_count(0);p.close();print('BASELINE missing multi-select');return
 roster=pick(f);roster.get_by_label('選手の氏名で検索').fill('')
 f.get_by_role('button',name='ジョグ',exact=True).click();expect(roster).to_be_hidden();f.get_by_role('button',name='大会',exact=True).click();expect(roster.locator('summary')).to_contain_text('2人選択')
 f.get_by_role('button',name='下書きとして保存',exact=True).click();expect(f.get_by_text('出場選手は大会を1件ずつ公開するときに登録できます。',exact=False)).to_be_visible();assert not s.posts
 s.mode='lost';s.rpc_mode='lost'
 f.get_by_role('button',name='保存して公開する',exact=True).click()
 expect(cal.get_by_text('大会を登録し、出場選手 2人を参加予定にしました。',exact=True)).to_be_visible()
 assert len(s.posts)==1 and len(s.calls)==1 and set(s.calls[0]['p_athlete_ids'])=={'a','c'}
 first=s.posts[0]['id'];assert s.rosters[first]=={'a','c'}
 # Lost write with no committed event: same ID can be explicitly retried; never auto-repeat.
 f=create(cal,'架空二つ目の大会');pick(f)
 s.mode='missing';s.rpc_mode='ok'
 f.get_by_role('button',name='保存して公開する',exact=True).click()
 expect(cal.get_by_role('button',name='同じ大会の登録を再試行')).to_be_visible();assert len(s.posts)==2 and len(s.calls)==1
 failed=s.posts[-1]['id'];s.mode='ok';s.rpc_mode='partial'
 cal.get_by_role('button',name='同じ大会の登録を再試行').click()
 expect(cal.get_by_role('button',name='未登録の出場選手だけ追加')).to_be_visible();assert len(s.posts)==3 and s.posts[-1]['id']==failed and len(s.rosters[failed])==1
 # Verify-only and tab switch do not repeat either write.
 p.locator('#recordsTab49').click();p.locator('#scheduleTab49').click()
 expect(cal.get_by_role('button',name='大会・出場選手の登録状況を確認')).to_be_visible()
 cal.get_by_role('button',name='大会・出場選手の登録状況を確認').click()
 expect(cal.get_by_role('button',name='未登録の出場選手だけ追加')).to_be_visible();assert len(s.posts)==3 and len(s.calls)==2
 s.rpc_mode='ok';cal.get_by_role('button',name='未登録の出場選手だけ追加').click();expect(cal.get_by_text('大会を登録し、出場選手 2人を参加予定にしました。',exact=True)).to_be_visible()
 expect(cal.get_by_role('button',name='未登録の出場選手だけ追加')).to_have_count(0)
 assert len(s.posts)==3 and len(s.calls)==3 and len(s.calls[-1]['p_athlete_ids'])==1 and s.rosters[failed]=={'a','c'},(s.posts,s.calls,s.rosters)
 # Wrong-scoped readback cannot register any roster.
 f=create(cal,'架空第三大会');pick(f);s.wrong=True
 f.get_by_role('button',name='保存して公開する',exact=True).click();expect(cal.get_by_role('button',name='大会・出場選手の登録状況を確認')).to_be_visible()
 assert len(s.posts)==4 and len(s.calls)==3
 s.wrong=False;cal.get_by_role('button',name='大会・出場選手の登録状況を確認').click();expect(cal.get_by_role('button',name='未登録の出場選手だけ追加')).to_be_visible()
 assert len(s.calls)==3;cal.get_by_role('button',name='未登録の出場選手だけ追加').click();expect(cal.get_by_text('大会を登録し、出場選手 2人を参加予定にしました。',exact=True)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS coach multi-select/search/active only, draft guard, exact create/readback, lost ACK, same-ID and missing-only retry, tab scope')
def legacy(b):
 s=Store();p,a,cal=mount(b,'coach',s)
 panel=p.locator('#eventCreate47');panel.locator(':scope>summary').click();f=p.locator('#eventForm47');roster=f.locator('.event-roster186')
 expect(roster.get_by_label('架空 Ａ')).to_be_visible();pick(f)
 f.locator('[name=title]').fill('架空の出欠管理から大会');f.locator('[name=date]').fill('2026-12-18')
 f.get_by_role('button',name='予定を登録',exact=True).click()
 expect(p.locator('#eventStatus47')).to_contain_text('出場選手 2人を参加予定にしました。')
 assert len(s.posts)==1 and len(s.calls)==1 and set(s.calls[0]['p_athlete_ids'])=={'a','c'}
 p.close();print('PASS legacy coach event-registration form same roster operation')
def member(b,s,role):
 p,a,cal=mount(b,role,s)
 expect(cal.locator('.event-roster186')).to_have_count(0)
 up=cal.locator('.upcoming97');expect(up).to_be_visible();up.locator('summary').click()
 expect(up.get_by_role('button',name='架空小学生大会',exact=False)).to_be_visible()
 up.get_by_role('button',name='架空小学生大会',exact=False).click()
 expect(cal.get_by_text('出場対象',exact=True).first).to_be_visible()
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(cal.locator('.upcoming97').get_by_role('button',name='架空小学生大会',exact=False)).to_have_count(0)
  expect(cal.locator('.athlete-meets-v1').get_by_text('チーム予定（出場対象に未登録）',exact=True).first).to_be_visible()
 p.close();print('PASS member roster and no participant controls',role)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   s=Store();coach(b,s)
   if '--baseline' not in sys.argv:
    legacy(b);member(b,s,'athlete');member(b,s,'parent')
