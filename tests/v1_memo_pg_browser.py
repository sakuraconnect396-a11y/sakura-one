"""Playwright -> intercepted RPC adapter -> fresh PG17. No Supabase credentials or network."""
import os,subprocess
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID
import psycopg
from psycopg.types.json import Jsonb
from playwright.sync_api import sync_playwright,expect
from coach_memo_browser_beta270 import LessonAPI,Lessons,mount,ROOT
from fee_concurrency_v1 import isolated_cluster

repo=Path(__file__).resolve().parents[1]
def uid(n):
 return '00000000-0000-4000-8000-'+str(n).zfill(12)

class Adapter(LessonAPI):
 def respond(self,route):
  req=route.request
  name=urlsplit(req.url).path.split('/')[-1]
  if not name.startswith('coach_lesson_'):return super().respond(route)
  assert self.role=='coach' and req.method=='POST'
  args=req.post_data_json
  assert args.pop('p_team')=='fixture-team'
  params={'p_team':uid(1)}
  for key,val in args.items():
   if key=='p_athlete':assert val is None
   if key=='p_options':val=Jsonb(val)
   if key=='p_id':UUID(val)
   params[key]=val
  from psycopg import sql
  assert name in ('coach_lesson_bookings_read_v2','coach_lesson_booking_read_one_v2','coach_lesson_booking_write_v2')
  call=sql.SQL('select public.{}({})').format(sql.Identifier(name),sql.SQL(',').join(
    sql.SQL('{} => %s').format(sql.Identifier(k)) for k in params))
  with self.store.connect() as db:
   db.execute('set local role authenticated')
   db.execute("select set_config('request.jwt.claim.sub',%s,true), set_config('request.jwt.claim.session_id',%s,true)",(uid(31),uid(131)))
   row=db.execute(call,tuple(params.values())).fetchone()[0]
  def mapped(r):
   assert r['team_id']==uid(1) and r['role']=='coach' and r['athlete_id'] is None
   return dict(r,team_id='fixture-team')
  return route.fulfill(json=list(map(mapped,row)) if isinstance(row,list) else mapped(row))

def run(directory):
 assert 'data-coach-memo-v2="disabled"' in (ROOT/'index.html').read_text()
 s=Lessons();s.connect=lambda:psycopg.connect(host=directory,hostaddr='',dbname='postgres',port=5432,user='postgres')
 seed=subprocess.check_output(['node','-p',"require('./tests/coach_memo_native_beta270.cjs')"],cwd=repo,text=True)
 with s.connect() as db:
  db.execute(seed)
  db.execute((repo/'drafts/coach_lesson_memos_270_review.sql').read_text())
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   def reopen(select_day=False):return mount(b,'coach',s,api_cls=Adapter,select_day=select_day)
   p,cal,panel=reopen(True)
   cal.get_by_text('自分だけの予定メモを登録',exact=True).tap()
   f=panel.locator('form.lesson-editor-v1')
   for label,value in [('予定名','用具の受け取り'),('開始','16:00'),('終了','16:30'),('場所','架空体育館'),('メモ','受付で確認')]:
    f.get_by_label(label,exact=True).fill(value)
   f.get_by_text('保存する').tap()
   expect(cal.locator('[data-lesson-marker-v1]')).to_have_text('16:00 用具の受け取り')
   p.close()
   p,cal,panel=reopen()
   lower=cal.locator('[data-lesson-daily-v1="2027-01-10"]')
   lower.evaluate("el=>el.scrollIntoView({block:'center'})")
   lower.tap()
   dialog=p.get_by_role('dialog',name='予定メモの詳細')
   expect(dialog).to_contain_text('受付で確認')
   dialog.get_by_text('変更する').tap()
   f=panel.locator('form.lesson-editor-v1')
   f.get_by_label('予定名').fill('遠征の打ち合わせ')
   f.get_by_label('開始').fill('16:10')
   f.get_by_text('保存する').tap()
   expect(cal.locator('[data-lesson-marker-v1]')).to_have_text('16:10 遠征の打ち合わせ')
   p.close()
   p,cal,panel=reopen()
   for selector in ['[data-lesson-marker-v1]','[data-lesson-daily-v1="2027-01-10"]']:
    expect(cal.locator(selector)).to_have_text('16:10 遠征の打ち合わせ')
   p.close()
 with s.connect() as db:
  assert db.execute('select title,location,detail,revision from private.coach_lesson_bookings_v2').fetchall()==[('遠征の打ち合わせ','架空体育館','受付で確認',2)]
 print('PASS coach memo v2 real PG17 save, new contexts, daily edit, both markers and revision')
if __name__=='__main__':isolated_cluster(run)
