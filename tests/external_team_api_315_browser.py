"""Read synthetic credentials on stdin inside the isolated restore namespace only."""
import json, os, socket, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

assert socket.if_nameindex()==[(1,'lo')] and os.getuid()!=0
dist=Path(os.environ['SAKURA_BETA_DIST'])
site='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
accounts=json.load(sys.stdin)

def exercise(browser,n):
    context=browser.new_context(service_workers='block',viewport={'width':390,'height':844})
    page=context.new_page()
    page.set_default_timeout(9000)
    calls=[]
    def route(r):
        req=r.request
        u=urlsplit(req.url)
        if u.hostname=='ueyiqauadzsghsvwchhj.supabase.co':
            if req.method=='OPTIONS':
                return r.fulfill(status=204,headers={'access-control-allow-origin':site,'access-control-allow-headers':'*','access-control-allow-methods':'GET,POST,PATCH,DELETE,OPTIONS'})
            port,path=next(((port,u.path[len(prefix):]) for prefix,port in [('/auth/v1',9999),('/rest/v1',3000)] if u.path.startswith(prefix+'/')),(None,None))
            # The isolated GoTrue/PostgREST cluster has no note-image Edge Function.
            # Only its empty availability probe is simulated. No image or Push calls.
            if (u.path=='/functions/v1/note-images-v1/ready' and not u.query
                    and req.method=='POST' and req.post_data_json=={}):
                return r.fulfill(json={'ready':False},headers={'cache-control':'no-store',
                    'access-control-allow-origin':site,'content-type':'application/json'})
            if not port:
                calls.append(('unexpected API',0))
                return r.abort()
            headers={k:v for k,v in req.headers.items() if k in ('prefer','accept','authorization','content-type','range')}
            if port==9999 and path=='/token':headers.pop('authorization',None)
            res=context.request.fetch(f'http://127.0.0.1:{port}'+path+('?'+u.query if u.query else ''),method=req.method,headers=headers,data=req.post_data_buffer,max_redirects=0)
            calls.append((path,res.status))
            return r.fulfill(status=res.status,body=res.body(),headers={'content-type':res.headers.get('content-type','application/json'),'access-control-allow-origin':site})
        f=dist/(u.path.lstrip('/') or 'index.html')
        if req.url.startswith(site+'/') and f.parent==dist and f.is_file():
            return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
        return r.abort()
    page.route('**/*',route)
    try:
        page.goto(site+'/index.html')
        page.locator('#email20').fill(accounts[str(n)]['email'])
        page.locator('#password20').fill(accounts[str(n)]['password'])
        page.locator('#login20 button[type=submit]').click()
        expect(page.locator('#account20')).to_be_visible()
        page.wait_for_function("document.querySelector('#status20').dataset.authReady==='true'")
        assert ('/token',200) in calls
        panel=page.locator('#scopedCoach315')
        if n==301:
            expect(panel).to_be_visible()
            panel.get_by_label('担当チーム').select_option('81000000-0000-4000-8000-000000000402')
            panel.get_by_role('button',name='選手',exact=True).click()
            expect(panel.get_by_text('架空選手501',exact=True)).to_be_visible()
            expect(panel.get_by_text('架空選手509',exact=True)).to_have_count(0)
            panel.get_by_text('練習日誌・競技記録と指導',exact=True).first.click()
            panel.locator('summary',has_text='／ 練習日誌').first.click()
            panel.get_by_label('選手への指導コメント').first.fill('架空の連携試験')
            panel.get_by_role('button',name='コメントを送る').first.click()
            expect(panel.get_by_text('指導コメントを送りました。')).to_be_visible()
        else:
            expect(panel).to_be_hidden()
            expect(page.locator('#cloudNav49')).to_be_visible()
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(550)
        expect(page.locator('#firstPush215,#chatPushPanelV1')).to_have_count(0)
        if n != 301:
            page.locator('#contactTab49').click()
            expect(page.locator('#notices48 > summary')).to_be_visible()
            page.wait_for_load_state('networkidle')
            assert ('/notifications',200) in calls
        assert not any('chat_push_' in path for path,_ in calls)
        page.locator('#logout20').click()
        expect(page.locator('#email20')).to_be_visible()
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(550)
        required={301:'/rpc/external_location_guide_315',101:'/rpc/coach_practice_exclusions_118',
                  1101:'/diary_parent_grants',1201:'/parent_links'}
        assert (required[n],200) in calls and ('/logout',204) in calls
        assert all(200<=status<300 for _,status in calls)
        print('PASS',browser.browser_type.name,n,flush=True)
    finally:
        print('API errors',n,[(path,status) for path,status in calls if not 200<=status<300],flush=True)
        page.unroute_all(behavior='wait')
        context.close()

with sync_playwright() as pw:
    for engine in ['chromium','webkit']:
        with getattr(pw,engine).launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {})) as browser:
            for n in [301,101,1101,1201]:
                exercise(browser,n)
