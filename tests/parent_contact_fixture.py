"""Shared browser helpers for fictional family-contact fixtures."""
from datetime import datetime, timezone
from urllib.parse import urlsplit

from playwright.sync_api import expect
from training_planner_browser import login


def attach(page, base, api):
    def route_all(route):
        url = urlsplit(route.request.url)
        if url.hostname and url.hostname.endswith(".supabase.co"):
            api.respond(route)
        elif f"{url.scheme}://{url.netloc}" == base:
            route.continue_()
        else:
            route.abort()
            raise AssertionError(f"Unexpected browser request: {url.hostname}")
    page.route("**/*", route_all)


def open_home(page, base):
    page.clock.set_fixed_time(datetime(2026, 12, 20, 1, tzinfo=timezone.utc))
    page.goto(base + "/index.html")
    login(page)
    expect(page.get_by_role("heading", name="よく使うメニュー")).to_be_visible()
