"""Offline UI contract for the origin-pinned beta build."""
import base64
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright, expect
from test_beta_build_052 import build, fixture_key, FIXTURE_URL, FIXTURE_SITE

with TemporaryDirectory() as d, sync_playwright() as pw:
    out=Path(d)/'app'
    build(FIXTURE_URL,fixture_key(),FIXTURE_SITE,out)
    for engine,width in [(pw.webkit,375),(pw.chromium,360),(pw.chromium,1280)]:
        browser=engine.launch()
        page=browser.new_page(viewport={'width':width,'height':812},service_workers='block')
        page.set_default_timeout(6000)
        calls=[]
        def offline(route):
            req=route.request
            url=urlsplit(req.url)
            if req.url.startswith(FIXTURE_SITE+'/'):
                file=out/(url.path.lstrip('/') or 'index.html')
                if file.is_file() and file.resolve().parent==out:
                    return route.fulfill(path=file)
            if not req.url.startswith(FIXTURE_URL+'/auth/v1/'):
                return route.abort()
            headers={'Access-Control-Allow-Origin':FIXTURE_SITE,'Access-Control-Allow-Methods':'POST,PUT','Access-Control-Allow-Headers':'apikey,authorization,content-type'}
            if req.method=='OPTIONS':
                return route.fulfill(status=204,headers=headers)
            data=req.post_data_json
            reply={}
            if url.path.endswith('/recover'):
                assert parse_qs(url.query)['redirect_to']==[FIXTURE_SITE+'/']
                calls.append(data['code_challenge'])
            elif url.path.endswith('/token'):
                assert url.query=='grant_type=pkce'
                assert base64.urlsafe_b64encode(hashlib.sha256(data['code_verifier'].encode()).digest()).decode().rstrip('=')==calls[0]
                reply={'user':{'email':'fixture@example.invalid'},'access_token':'synthetic'}
            else:
                assert url.path.endswith('/user') and req.method=='PUT'
                assert req.headers['authorization']=='Bearer synthetic'
                calls.append('updated')
            route.fulfill(json=reply,headers=headers)
        page.route('**/*',offline)
        page.goto(FIXTURE_SITE)
        page.click('#signup23 summary')
        page.fill('#registerPassword23','short')
        assert page.eval_on_selector('#registerPassword23','e=>!e.checkValidity()')
        page.click('#registerToggle84')
        expect(page.locator('#registerPassword23')).to_have_attribute('type','text')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.click('#signup23 summary')
        expect(page.locator('#registerPassword23')).to_have_attribute('type','password')
        page.click('#recovery84 summary')
        page.fill('#recoverEmail84','fixture@example.invalid')
        page.click('#request84 button')
        expect(page.locator('#message84')).to_contain_text('最新のリンク')
        page.goto(FIXTURE_SITE+'/?code=fixture')
        expect(page.locator('#newPassword84')).to_be_visible()
        assert 'code=' not in page.url
        page.fill('#newPassword84','fixture-only')
        page.click('#change84 button[type=submit]')
        expect(page.locator('#message84')).to_contain_text('変更しました')
        assert calls[1:]==['updated']
        page.goto(FIXTURE_SITE+'/?code=fixture')
        expect(page.locator('#message84')).to_contain_text('確認できません')
        expect(page.locator('#newPassword84')).to_be_hidden()
        browser.close()
        print('PASS',engine.name,width)
