"""Course/price changes refresh sibling choices without discarding unsaved input.
All requests use isolated fixture Auth/REST. No live writes.
"""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright,expect
from coach_sibling_fees_browser import CoachApi
from training_planner_browser import login

class API(CoachApi):
    def __init__(self):
        super().__init__();self.courses=[];self.created=[];self.fail_catalog=False;self.held=None;self.hold=False;self.course_writes=0
    def respond(self,route):
        req=route.request;u=urlsplit(req.url);q=parse_qs(u.query)
        if u.path.endswith('/fee_courses'):
            assert req.method=='GET' and q['team_id']==['eq.fixture-team']
            if q['select']==['id,name,monthly_fee,active']:
                if self.fail_catalog:return route.fulfill(status=503,json={})
                if self.hold:self.held=route;return
            return route.fulfill(json=self.courses)
        if u.path.endswith('/rpc/create_fee_course_v1'):
            a=req.post_data_json;assert a['p_team_id']=='fixture-team' and req.method=='POST'
            item=dict(id=a['p_course_id'],name=a['p_name'],monthly_fee=a['p_monthly_fee'],active=True)
            assert not any(c['id']==item['id'] for c in self.courses)
            self.courses.append(item);self.course_writes+=1
            return route.fulfill(json=item)
        if u.path.endswith('/rpc/update_fee_course_price_v1'):
            a=req.post_data_json;assert a['p_team_id']=='fixture-team' and req.method=='POST'
            item=next(c for c in self.courses if c['id']==a['p_course_id'])
            assert a['p_expected_monthly_fee']==item['monthly_fee']
            item['monthly_fee']=a['p_monthly_fee'];self.course_writes+=1
            return route.fulfill(json=item)
        if u.path.endswith('/rpc/set_sibling_fee_settings_v1'):
            raise AssertionError('No sibling settings write in this test')
        return super().respond(route)

def check(browser,root):
    base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'beta' in str(root) else 'https://fixture.invalid'
    p=browser.new_page(viewport={'width':320,'height':740},is_mobile=True,has_touch=True,service_workers='block')
    a=API()
    def route(r):
        u=urlsplit(r.request.url)
        if u.hostname and u.hostname.endswith('.supabase.co'):
            if u.path in ('/rest/v1/rpc/planner_read_120','/rest/v1/rpc/coach_practice_exclusions_118','/rest/v1/rpc/coach_regular_practice_counts_v1') and r.request.method=='POST':return r.fulfill(json=[])
            if u.path in ('/rest/v1/diary_parent_grants','/rest/v1/weekly_attendance_090','/rest/v1/athlete_practice_weekdays_090','/rest/v1/athlete_practice_weekdays_105') and r.request.method=='GET':return r.fulfill(json=[])
            return a.respond(r)
        if f'{u.scheme}://{u.netloc}'==base:
            f=root/(u.path.lstrip('/') or 'index.html')
            if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
        r.abort()
    p.route('**/*',route);p.goto(base);login(p);p.locator('#adminTab51').click()
    box=p.locator('#coachSiblingFeeV1');box.locator(':scope > summary').click()
    toggle=box.get_by_role('checkbox',name='このチームで兄弟割を使う')
    add=box.get_by_role('button',name='コースの組み合わせを追加')
    save=box.get_by_role('button',name='兄弟割の設定を保存')
    refresh=box.get_by_role('button',name='コース・選手一覧を更新')
    status=box.get_by_text('コース・選手一覧を更新しました。入力中の変更は保持しています。')
    expect(add).to_be_hidden();toggle.check()
    box.get_by_role('button',name='月謝コースの設定へ').click()
    name=box.get_by_label('コース名',exact=True);amount=box.get_by_label('月額（円）',exact=True)
    def create(n,v):
        name.fill(n);amount.fill(str(v));box.get_by_role('button',name='コースを追加する').click()
        expect(box.get_by_text('「'+n+'」を追加しました。',exact=False)).to_be_visible()
    create('架空週1',10000);expect(add).to_be_visible();expect(toggle).to_be_checked()
    add.click();first=box.get_by_label('1人目のコース',exact=True);second=box.get_by_label('2人目のコース',exact=True)
    discount=box.get_by_label('2人分の合計から引く額（円）',exact=True)
    first.select_option(label='架空週1（10,000円）');discount.fill('2000')
    create('架空フリー',16000);expect(second.locator('option')).to_contain_text(['月謝コースを選択','架空週1（10,000円）','架空フリー（16,000円）'])
    expect(first).to_have_value(a.courses[0]['id']);expect(discount).to_have_value('2000')
    second.select_option(a.courses[1]['id']);expect(box.locator('.sibling-rule-estimate-v1')).to_contain_text('24,000円')
    # New course amount must also update an already-dirty sibling pair.
    box.get_by_label('変更するコース',exact=True).select_option(a.courses[1]['id'])
    box.get_by_label('変更後の月額（円）',exact=True).fill('17000')
    box.get_by_label('今後発行する月謝の変更を確認しました').check()
    box.get_by_role('button',name='コースの月額を変更する',exact=True).click()
    expect(box.locator('.sibling-rule-estimate-v1')).to_contain_text('25,000円')
    expect(discount).to_have_value('2000');expect(second).to_have_value(a.courses[1]['id'])
    expect(status).to_be_visible();expect(save).to_be_enabled()
    # Failed catalog request preserves the draft and blocks saves until readback.
    a.fail_catalog=True;refresh.click();expect(box.get_by_text('一覧を更新できませんでした。入力は保持しています。',exact=False)).to_be_visible()
    expect(save).to_be_disabled();expect(discount).to_have_value('2000')
    a.fail_catalog=False;refresh.click();expect(status).to_be_visible();expect(save).to_be_enabled()
    # A revision mismatch cannot silently discard the new entry or overwrite another coach.
    a.saved={'enabled':False,'revision':1,'rules':[],'pairs':[]}
    refresh.click();expect(box.get_by_text('別の兄弟割設定が保存されています。',exact=False)).to_be_visible()
    expect(save).to_be_disabled();expect(discount).to_have_value('2000');expect(toggle).to_be_checked()
    box.get_by_role('button',name='未保存の入力を破棄して最新の設定を読み直す').click()
    expect(toggle).not_to_be_checked();expect(discount).to_have_count(0)
    assert a.course_writes==3 and 'save' not in a.requests
    # Late catalog responses cannot expose data after logout.
    a.hold=True;refresh.click();p.wait_for_function("document.querySelector('#coachSiblingFeeV1').textContent.includes('コース・選手一覧を確認中')")
    p.wait_for_timeout(100);assert a.held
    p.locator('#logout20').click();a.held.fulfill(json=a.courses)
    expect(p.locator('#coachSiblingFeeBodyV1')).to_be_empty()
    p.close()

if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    with sync_playwright() as pw,pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
        check(b,root)
    print('PASS no courses → first and second course creation, dirty pair retained, price estimate, failure/retry, revision conflict, logout')
