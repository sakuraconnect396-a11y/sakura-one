"""Run against a local server or a commit-pinned preview (fictional data only)."""
import os
from urllib.parse import urlsplit
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {"demo-discipline-ranking-v1.html", "demo-discipline-ranking-v1.mjs", "discipline-ranking-v1.mjs"}
from playwright.sync_api import sync_playwright, expect

remote = os.environ.get('SAKURA_RANK_DEMO')
url = remote or 'https://fixture.example/demo-discipline-ranking-v1.html'
base = urlsplit(url)
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get('SAKURA_TEST_CHROMIUM', '/usr/bin/chromium'),
        args=['--no-sandbox'],
    )
    for width in (320, 390):
        page = browser.new_page(viewport={'width': width, 'height': 800}, is_mobile=True, has_touch=True)
        unauthorized, errors = [], []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        def intercept(route):
            dest = urlsplit(route.request.url)
            if (dest.scheme, dest.netloc) == (base.scheme, base.netloc):
                if remote:
                    route.continue_()
                elif dest.path[1:] in FILES:
                    kind = 'text/html' if dest.path.endswith('.html') else 'text/javascript'
                    route.fulfill(body=(ROOT / dest.path[1:]).read_bytes(), content_type=kind)
                else:
                    route.abort()
            else:
                unauthorized.append(f'{dest.scheme}://{dest.netloc}')
                route.abort()
        page.route('**/*', intercept)
        assert page.goto(url).ok
        role = page.get_by_label('画面の見本')
        event = page.get_by_label('種目', exact=True)
        results = page.locator('#results')
        enabled = page.get_by_label('この種目でランキングを使う')
        visible = page.get_by_label('同じ種目の選手にも表示する')
        save = page.get_by_role('button', name='デモの設定を保存')
        expect(visible).to_be_disabled()
        expect(results).to_contain_text('利用していません')
        enabled.check()
        save.click()
        expect(results).to_contain_text('12 km')
        role.select_option('athlete')
        expect(results).to_contain_text('表示できるランキングはありません')
        role.select_option('coach')
        visible.check()
        save.click()
        role.select_option('athlete')
        expect(results.locator('li')).to_have_count(3)
        expect(results.locator('li').nth(1)).to_contain_text('1位')
        expect(results.locator('li').nth(2)).to_contain_text('3位')
        expect(results).not_to_contain_text('見本選手 1D')
        expect(page.locator('#editor')).to_be_hidden()
        page.get_by_role('button', name='表示の同意を取り消す（デモ）').click()
        expect(results.locator('li')).to_have_count(0)
        page.get_by_role('button', name='今月の表示に同意する（デモ）').click()
        expect(results.locator('li')).to_have_count(3)
        expect(results.locator('li').filter(has_text='見本選手 1A')).to_contain_text('8 km')
        role.select_option('parent')
        expect(results).to_contain_text('表示できるランキングはありません')
        page.get_by_role('button', name='今月の表示に同意する（デモ）').click()
        expect(results.locator('li')).to_have_count(0)
        role.select_option('athlete')
        expect(results.locator('li')).to_have_count(4)
        expect(results).to_contain_text('見本選手 1D')
        role.select_option('parent')
        page.get_by_role('button', name='表示の同意を取り消す（デモ）').click()
        role.select_option('athlete')
        expect(results.locator('li')).to_have_count(3)
        expect(results).not_to_contain_text('見本選手 1D')
        role.select_option('coach')
        event.select_option('throws')
        expect(enabled).not_to_be_checked()
        expect(page.get_by_label('集計する項目')).to_have_value('days')
        enabled.check()
        save.click()
        expect(results).to_contain_text('3 日')
        page.get_by_label('集計する項目').select_option('duration')
        save.click()
        expect(results).to_contain_text('120 分')
        event.select_option('middle_long')
        expect(visible).to_be_checked()
        page.get_by_text('別のコーチと同時に変更した場合（デモ）').click()
        page.get_by_role('button', name='別のコーチが選手表示をオフにする').click()
        save.click()
        expect(page.get_by_role('status')).to_contain_text('上書きせず')
        page.get_by_role('button', name='最新の設定を読み直す').click()
        expect(visible).not_to_be_checked()
        enabled.uncheck()
        expect(visible).to_be_disabled()
        expect(visible).not_to_be_checked()
        save.click()
        role.select_option('athlete')
        expect(results).to_contain_text('表示できるランキングはありません')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors and not unauthorized, (errors, unauthorized)
    browser.close()
print('PASS: 320/390px coach, athlete, parent; toggles, ties, consent, no external requests')
