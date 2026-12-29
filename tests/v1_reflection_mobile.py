"""Emulated profiles only. LINE user agent does not simulate the embedded runtime."""
import os
from playwright.sync_api import sync_playwright
from beta242_reflection_view_browser import parent, coach, athlete


class Mobile:
    def __init__(self, browser, device, line):
        self.browser = browser
        self.device = dict(device)
        self.device.pop("default_browser_type", None)
        if line:
            self.device["user_agent"] += " Line/15.0.0"

    def new_page(self, **options):
        return self.browser.new_page(**{**options, **self.device, "service_workers": "block"})


with sync_playwright() as pw:
    for engine, name, opts in [
        (pw.webkit, "iPhone 13", {}),
        (pw.chromium, "Pixel 5", {"executable_path": os.environ["SAKURA_TEST_CHROMIUM"]}),
    ]:
        with engine.launch(**opts) as browser:
            for line in (False, True):
                profile = Mobile(browser, pw.devices[name], line)
                print(name, "LINE UA" if line else "default UA", flush=True)
                for test in (parent, coach, athlete):
                    test(profile)
