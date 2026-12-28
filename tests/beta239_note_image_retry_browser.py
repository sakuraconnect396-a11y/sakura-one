"""Role-scoped note attachment readiness retry without discarding text or reloading notes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
source=Path(__file__).with_name('note_image_edge_beta121_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split("if __name__=='__main__':")[0],str(source),'exec'),ns)
Base=ns['API'];uid=ns['uid'];team=ns['team'];origin=ns['origin']
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.ready_status=503;self.notes_reads=0;self.audience_reads=0;self.image_reads=[]
  self.fixtures=[dict(id=uid(i),team_id=team,archived=False,title=title,body=body,pinned=False,revision=1,updated_at='2026-12-20T01:00:00Z',audience=aud) for i,title,aud,body in [(11,'共通の架空ノート','all','架空の本文'),(12,'選手の架空ノート','athlete','架空の本文'),(13,'保護者の架空ノート','parent','架空の本文')]+[(100+i,'架空のお知らせ '+str(i),'all','長い架空本文。'*60 if i==51 else '架空本文') for i in range(52)]]
 def direct(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/team_note_audience_ready_v1':
   self.audience_reads+=1;return r.fulfill(json=self.mode=='ready')
  if u.path=='/rest/v1/team_notes_052' and q.get('select')!=['audience']:
   self.notes_reads+=1;assert r.request.method=='GET'
   t=q.get('team_id',['eq.'+team])[0][3:];allowed=q.get('audience',['in.(all,athlete,parent)'])[0][4:-1].split(',')
   rows=sorted([x for x in self.fixtures if t==team and x['audience'] in allowed and (self.role=='coach' or x['audience'] in ('all',self.role))],key=lambda x:(x['pinned'],x['updated_at'],x['id']),reverse=True)
   if 'or' in q:
    cursor=q['or'][0].split('id.lt.')[-1].rstrip(')');rows=rows[next(i for i,x in enumerate(rows) if x['id']==cursor)+1:]
   return r.fulfill(json=rows[:51])
  return super().direct(r)
 def image(self,r):
  action=urlsplit(r.request.url).path.rsplit('/',1)[-1];self.image_reads.append(action)
  assert r.request.headers['authorization']=='Bearer fixture-'+self.role
  cors={'Cache-Control':'no-store','Access-Control-Allow-Origin':origin,'Content-Type':'application/json','Access-Control-Allow-Headers':'authorization,apikey,content-type,x-sakura-team,x-sakura-note,x-sakura-revision'}
  if action=='ready':
   if self.hold_ready:self.held_ready=r;return
   return r.fulfill(status=self.ready_status,json={'ready':True} if self.ready_status==200 else {},headers=cors)
  if action=='list':
   d=r.request.post_data_json
   assert d['team']==team and any(x['id']==d['note'] and (self.role=='coach' or x['audience'] in ('all',self.role)) for x in self.fixtures)
   return r.fulfill(json=[],headers=cors)
  raise AssertionError('Unexpected image request: '+action)
ns['API']=API
candidate=(Path(sys.argv[1])/'team-notes-239.js').exists()
def run(b,role):
 p,a,n=ns['mount'](b,role);cards=n.locator('article')
 expect(cards).to_have_count(50)
 expect(n.get_by_text('画像添付を確認できません。',exact=False)).to_be_visible()
 retry=n.get_by_role('button',name='画像だけ再読み込み',exact=True)
 lead=cards.first;lead.get_by_label('本文を読む：架空のお知らせ 51').click()
 expect(lead.get_by_label('本文を閉じる：架空のお知らせ 51')).to_be_visible()
 button_name='画像を追加・確認' if role=='coach' else '画像を表示'
 expect(n.get_by_role('button',name=button_name,exact=True)).to_have_count(0)
 if not candidate:
  expect(retry).to_have_count(0)
  assert a.image_reads==['ready']
  p.close();print('BASELINE image readiness failure requires reloading whole note list',role,flush=True);return
 more=n.get_by_role('button',name='さらにお知らせを見る' if role=='parent' else '続きのノートを表示')
 more.click();total=55 if role=='coach' else 54;expect(cards).to_have_count(total);expect(retry).to_be_visible()
 reads=a.notes_reads;pre=a.audience_reads;a.ready_status=200;retry.click()
 expect(n.get_by_role('button',name=button_name,exact=True)).to_have_count(total)
 expect(cards).to_have_count(total);expect(lead.get_by_label('本文を閉じる：架空のお知らせ 51')).to_be_visible()
 expect(retry).to_be_hidden()
 assert a.notes_reads==reads and a.audience_reads==pre+1 and a.image_reads==['ready','ready'],(a.notes_reads,a.audience_reads,a.image_reads)
 if role!='coach':
  lead.get_by_role('button',name=button_name,exact=True).click();expect(lead.get_by_text('画像はまだありません。')).to_be_visible()
  expect(n.locator('input[type=file]')).to_have_count(0);assert a.image_reads[-1]=='list'
 if role=='coach':expect(n.get_by_text('新しいノートを書く',exact=True)).to_be_visible()
 refresh=n.get_by_role('button',name='お知らせを更新する' if role=='parent' else 'ノートを更新')
 # Audience validation fails before image retry: all prior notes hidden.
 a.ready_status=503;refresh.click();expect(retry).to_be_visible();a.mode='denied'
 calls=len(a.image_reads);retry.click();expect(cards).to_have_count(0);expect(retry).to_be_hidden()
 assert len(a.image_reads)==calls
 # A delayed successful connection check cannot mount after logout.
 a.mode='ready';refresh=n.get_by_role('button',name='お知らせをもう一度読み込む' if role=='parent' else 'ノートを更新')
 refresh.click();expect(retry).to_be_visible()
 a.hold_ready=True;a.held_ready=None;retry.click()
 expect(n.get_by_text('画像添付の接続を確認中',exact=False)).to_be_visible()
 p.wait_for_function("document.querySelector('#teamNotes052') !== null")
 for _ in range(50):
  if a.held_ready:break
  p.wait_for_timeout(50)
 assert a.held_ready
 p.locator('#manageTab45').click();p.locator('#logout20').click()
 a.held_ready.fulfill(status=200,json={'ready':True},headers={'Content-Type':'application/json','Cache-Control':'no-store','Access-Control-Allow-Origin':origin})
 expect(n).to_be_empty()
 assert 'upload' not in a.image_reads and 'withdraw' not in a.image_reads and a.note_writes==0
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS attachment retry only, 50+ note page, open text, audience fail-closed and stale logout, no writes',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('parent','athlete','coach'):run(b,role)
