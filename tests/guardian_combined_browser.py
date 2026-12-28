"""Regression for shared home/contact/records controls after combining guardian changes."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright
from parent_fees_browser import ROOT, ParentFeeApi, attach, open_home


class GuardianApi(ParentFeeApi):
    def respond(self, route):
        path = urlsplit(route.request.url).path
        if path in ("/rest/v1/rpc/team_messages_list_052", "/rest/v1/rpc/list_legacy_team_chat_v1"):
            assert route.request.post_data_json == {"p_team": "fixture-team"}
            rows = [dict(id="fixture-a", role="coach", body="架空のチャット",
                         sentAt="2026-12-19T16:30:00Z", revision=1, mine=False)]
            route.fulfill(json={"read_only": True, "messages": rows} if
                          path.endswith("list_legacy_team_chat_v1") else rows)
        else:
            super().respond(route)


with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT)) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    with pw.chromium.launch(executable_path=os.getenv("SAKURA_TEST_CHROMIUM")) as browser:
        page = browser.new_page(viewport={"width": 320, "height": 740}, is_mobile=True,
                                has_touch=True, service_workers="block")
        page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        api = GuardianApi()
        api.first_error = False
        attach(page, base, api)
        open_home(page, base)
        assert not api.reads
        page.get_by_role("button", name="月謝の確認", exact=True).click()
        detail = page.locator("#member22 details[data-team-fee039]:visible")
        expect(detail.get_by_text("12,000円", exact=True)).to_be_visible()
        page.get_by_label("表示するお子さん").select_option("sibling")
        expect(detail.get_by_text("10,000円", exact=True)).to_be_visible()
        page.locator("#contactTab49").click()
        expect(page.get_by_text("あなた宛ての通知", exact=True)).to_be_visible()
        expect(page.get_by_text("架空の連絡", exact=True)).to_be_visible()
        page.get_by_role("button", name="チームのお知らせへ").click()
        expect(page.get_by_role("heading", name="チームからのお知らせ")).to_be_focused()
        chat = page.locator("#teamChat052")
        chat.get_by_text("全体チャット", exact=True).click()
        expect(chat.get_by_text("架空のチャット", exact=True)).to_be_visible()
        expect(chat.locator("time")).to_have_text("2026年12月20日 01:30")
        page.locator("#homeTab45").click()
        expect(chat).to_have_count(0)
        page.get_by_role("button", name="月謝の確認", exact=True).click()
        expect(detail.get_by_text("10,000円", exact=True)).to_be_visible()
        expect(detail.get_by_text("12,000円", exact=True)).to_have_count(0)
        page.locator("#logout20").click()
        expect(page.locator("#login20")).to_be_visible()
        expect(page.locator("[data-fee-month]")).to_have_count(0)
        assert not errors, errors
        print("PASS: same-session guardian fee sibling → notices/chat → same sibling → logout")
    server.shutdown()
