"""Use only intercepted requests. No actual credentials, email delivery or invitations."""
import os
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright, expect

src = Path(__file__).with_name('beta227_registration_guide_browser.py')
fixture = {'__file__': str(src)}
exec(compile(src.read_text().split('def run(b,role):')[0],str(src),'exec'),fixture)
ui = fixture['ns']

class Mail(fixture['Member']):
    sent = 0
    def respond(self, route):
        url = urlsplit(route.request.url)
        if url.path == '/auth/v1/resend':
            assert parse_qs(url.query) == {'redirect_to':[ui['ORIGIN']+'/']}
            assert route.request.post_data_json == {'email':'new@example.invalid','type':'signup'}
            self.sent += 1
            return route.fulfill(status=429, body='limit',headers={'Retry-After':'120','Access-Control-Expose-Headers':'Retry-After'})
        assert url.path != '/auth/v1/recover'
        return super().respond(route)

def signout_keep_page(page):
    page.locator("#manageTab45").click()
    page.locator("#logout20").click()
    expect(page.locator("#login20")).to_be_visible()
    expect(page.locator("#code22")).to_have_value("")
    ui["no_store"](page)

def run(b):
    api = Mail('athlete')
    page = ui['page'](b,api,ui['ORIGIN']+'/#error_code=otp_expired&type=signup')
    status = page.locator('#status20')
    expect(status).to_contain_text('期限切れ')
    assert not urlsplit(page.url).fragment
    page.goto(ui['url'](ui['INVITE_CODE']))
    page.locator('#inviteLogin196').click()
    page.locator('#email20').fill('new@example.invalid')
    page.locator('#password20').fill('fixture-password')
    page.locator('#login20 button[type=submit]').click()
    resend = page.locator('#confirmAgain231')
    resend.click()
    expect(status).to_contain_text('送信制限中')
    assert page.evaluate("Number(localStorage.getItem('sakura.beta.mail.limit'))-Date.now()") == 120000
    resend.click()
    page.locator('#recovery84 summary').click()
    page.locator('#recoverEmail84').fill('new@example.invalid')
    page.locator('#request84 button').click()
    expect(page.locator('#message84')).to_contain_text('送信制限中')
    assert api.sent == 1 and not api.accept_calls
    api.block_login = False
    ui['login'](page)
    expect(resend).to_be_hidden()
    ui['ready'](page,api)
    ui['join'](page,api)
    signout_keep_page(page)
    ui['login'](page)
    assert api.accept_calls == 1
    print('PASS expired, unconfirmed, resend 429, recovery blocked, explicit join, re-login',flush=True)
    coach = ui['Coach']()
    p = ui['page'](b,coach)
    p.set_viewport_size({'width':1280,'height':890})
    ui['login'](p)
    signout_keep_page(p)
    ui['login'](p)
    print('PASS coach login, logout, login at desktop width')

with sync_playwright() as pw:
    engine = os.environ.get('SAKURA_TEST_ENGINE','chromium')
    opts = {'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
    with getattr(pw,engine).launch(**opts) as browser:
        run(browser)
