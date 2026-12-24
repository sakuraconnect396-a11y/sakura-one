"""Current beta candidate UI + actual local SQL RPCs. All web requests intercepted.
Synthetic Auth identity, not an actual Supabase/PostgREST/JWT service.
"""
import json, os, subprocess, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture

root=Path(sys.argv[1]).resolve()
base=Path(__file__).resolve().parent
metric='metric:00000000-0000-0000-0000-000000000031'
team='fixture-team'
class Bridge:
    def __enter__(self):
        self.p=subprocess.Popen(['node',str(base/'reflection-052/ranking-sql-loopback.mjs')],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        assert json.loads(self.p.stdout.readline())=={'ready':True}
        return self
    def __exit__(self,*exc):
        self.p.stdin.close()
        try:self.p.wait(timeout=10)
        except subprocess.TimeoutExpired:self.p.kill()
    def request(self,actor,name,params):
        self.p.stdin.write(json.dumps(dict(actor=actor,name=name,params=params),ensure_ascii=False)+'\n')
        self.p.stdin.flush()
        line=self.p.stdout.readline()
        assert line, 'SQL bridge stopped'
        r=json.loads(line)
        assert r['status']!=500,r
        return r
    def check(self,actor,name,params,expected=200):
        r=self.request(actor,name,params)
        assert r['status']==expected,(actor,name,r)
        return r['data']

class API(DiaryCalendarAPI):
    def __init__(self,role,bridge):
        super().__init__(role)
        self.bridge=bridge;self.linked_sibling=role=='parent';self.writes=0;self.calls=[];self.lost=False;self.fail_read=False
    def respond(self,route):
        req=route.request;path=urlsplit(req.url).path
        if path.startswith('/rest/v1/rpc/ranking_'):
            assert req.headers['authorization']=='Bearer fixture-token' and req.method=='POST'
            name=path.rsplit('/',1)[-1];args=req.post_data_json
            self.calls.append((name,args))
            if self.fail_read:
                self.fail_read=False
                return route.fulfill(status=503,json={'code':'503'})
            r=self.bridge.request(self.role,name,args)
            if name=='ranking_set_visibility_v1' or (name=='ranking_own_consent_v1' and args['v'] is not None):
                self.writes+=1
                if self.lost:
                    self.lost=False;self.fail_read=True
                    return route.fulfill(status=503,json={'code':'503'})
            return route.fulfill(status=r['status'],json=r['data'])
        assert not path.endswith('shared_distance_ranking') and not path.endswith('/training_ranking_preferences'),path
        return super().respond(route)

def get(b,role,bridge):
    p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block',timezone_id='Pacific/Honolulu')
    p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
    p.set_default_timeout(12000);a=API(role,bridge);fixture(p,a,root,True);p.locator('#recordsTab49').click()
    panel=p.locator('#rankingShareCoachV1') if role=='coach' else p.locator('#member22 details').filter(has=p.get_by_text('チームランキング・自分の共有設定' if role=='athlete' else 'お子さんのランキング共有設定',exact=True))
    panel.locator(':scope > summary').click()
    return p,a,panel

def setting(panel,name='走行距離'):return panel.locator('.rank-v1-setting').filter(has_text=name)
def change(panel,value,name='走行距離'):
    s=setting(panel,name);s.locator('select').select_option(str(value).lower());s.get_by_role('button',name='変更を保存').click()
def reload(panel):panel.get_by_role('button',name='公開設定を更新').click()
def consent(bridge,actor,athlete,key,v=True):return bridge.check(actor,'ranking_own_consent_v1',dict(t=team,a=athlete,k=key,v=v))
def select_rank(panel,k):
    panel.get_by_label('ランキング',exact=True).select_option(k)
    if k=='competition':panel.get_by_label('種目',exact=True).select_option(label='1500m（タイム）')
    panel.get_by_role('button',name='ランキングを表示').click()

with Bridge() as db,sync_playwright() as pw:
    with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']) as b:
        # Diary RLS is distinct from ranking consent, even for actual RPC writes.
        args=dict(t=team,a='a')
        assert db.check('parent','fixture_diary_count',args)==0
        assert db.check('athlete','fixture_diary_count',args)==1
        assert db.check('coach','fixture_diary_count',args)==1
        assert db.check('outside','fixture_diary_count',args)==0
        for who in ('anonymous','outside','parent','athlete'):
            db.check(who,'ranking_set_visibility_v1',dict(t=team,k='distance',v=True),403)
        db.check('athlete','fixture_old_API',{},403)
        p,a,coach=get(b,'coach',db);expect(setting(coach).locator('p')).to_have_text('コーチのみ')
        a.lost=True;change(coach,True);expect(coach.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible();reload(coach)
        expect(setting(coach).locator('p')).to_have_text('選手に公開中')
        expect(coach.get_by_text('現在の設定が選択内容と一致することを確認しました。')).to_be_visible();assert a.writes==1
        for k in ('競技記録','投てき回数'):
            change(coach,True,k);expect(setting(coach,k).locator('p')).to_have_text('選手に公開中')
        s,sa,athlete=get(b,'athlete',db)
        for k in ('走行距離','競技記録','投てき回数'):
            change(athlete,True,k);expect(setting(athlete,k).locator('p')).to_have_text('同意済み')
        select_rank(athlete,'distance');expect(athlete.get_by_text('表示できる記録がありません。')).to_be_visible()
        # Additional fictional athletes consent using the same real RPC.
        for who in ('sibling','c','d'):
            for k in ('distance','competition',metric):assert consent(db,who,who,k)
        # Two linked athletes excluded until their own parent consents.
        select_rank(athlete,'distance');expect(athlete.get_by_text('表示できる記録がありません。')).to_be_visible()
        pp,pa,parent=get(b,'parent',db);expect(parent.get_by_role('button',name='ランキングを表示')).to_have_count(0)
        for k in ('走行距離','競技記録','投てき回数'):
            change(parent,True,k);expect(setting(parent,k).locator('p')).to_have_text('同意済み')
        for k in ('distance','competition',metric):
            select_rank(athlete,k);expect(athlete.locator('[data-ranking-card]')).to_have_count(3)
        assert db.check('parent','fixture_diary_count',args)==0
        assert db.check('athlete','fixture_parent_diary_consent',{'enabled':True})
        assert db.check('parent','fixture_diary_count',args)==1
        # Sibling remains independently opted out; granting diary sharing did
        # not grant sibling ranking consent or access to other diaries.
        pp.get_by_label('表示するお子さん').select_option('sibling');parent.locator(':scope > summary').click()
        expect(setting(parent).locator('p')).to_have_text('同意していません')
        change(parent,True);expect(setting(parent).locator('p')).to_have_text('同意済み')
        select_rank(athlete,'distance');expect(athlete.locator('[data-ranking-card]')).to_have_count(4)
        change(coach,False);expect(setting(coach).locator('p')).to_have_text('コーチのみ')
        select_rank(athlete,'distance');expect(athlete.get_by_text('公開されていないか、全件取得できませんでした。',exact=False)).to_be_visible()
        expect(athlete.locator('[data-ranking-card]')).to_have_count(0)
        assert db.check('parent','fixture_diary_count',args)==1
        for who in ('parent','outside','anonymous'):
            db.check(who,'ranking_read_rows_v1',dict(t=team,k='competition',d1='2026-12-01',d2='2026-12-31',ev='1500m',un='seconds',loc=None),403)
        db.check('athlete','ranking_read_settings_v1',dict(t='fixture-other-team'),403)
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        assert s.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        p.close();s.close();pp.close()
print('PASS actual PGlite SQL ranking UI: coach save ACK recovery, athlete three metrics, four athletes, sibling consent, unchanged diary RLS, disable clears results, role and team rejection')
