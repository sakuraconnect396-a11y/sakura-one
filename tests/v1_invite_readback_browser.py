"""Test the beta220 candidate after prepare_v1_invite_readback.py."""
import os
from playwright.sync_api import sync_playwright
from beta177_invite_readback_browser import test as check_invite

with sync_playwright() as pw:
    engine = os.environ.get('SAKURA_TEST_ENGINE', 'chromium')
    options = {'executable_path': os.environ['SAKURA_TEST_CHROMIUM']} if engine == 'chromium' else {}
    with getattr(pw, engine).launch(**options) as browser:
        for role in ('athlete', 'parent'):
            for mode in ('delayed', 'no_commit'):
                check_invite(browser, role, mode, guarded=True)
