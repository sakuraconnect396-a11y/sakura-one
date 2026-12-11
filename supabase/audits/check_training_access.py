"""Verify read access to synthetic training-menu fixtures in a test Supabase project."""

import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID

PRODUCTION_HOST = "svpuclllwqcyqyvfsrse.supabase.co"
MENU_NAMES = ("team_menu", "targeted_menu", "other_menu", "draft_menu")
EXPECTED = {
    "coach": set(MENU_NAMES),
    "athlete": {"team_menu", "targeted_menu"},
    "parent": {"team_menu", "targeted_menu", "other_menu"},
    "other_athlete": {"team_menu", "other_menu"},
    "other_team_coach": set(),
    "revoked": set(),
}


class AuditError(Exception):
    pass


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, new_url):
        return None


def get_json(base, key, path, token=None):
    headers = {"apikey": key, "Cache-Control": "no-store"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = None
    try:
        response = build_opener(NoRedirects()).open(Request(base + path, headers=headers), timeout=15)
    except HTTPError as error:
        response = error
    except URLError as error:
        raise AuditError("テスト環境との通信に失敗しました。") from error
    with response:
        try:
            return response.status, json.load(response)
        except ValueError:
            raise AuditError("テスト環境からJSON応答を取得できませんでした。") from None


def run(base, key, fixtures):
    parsed = urlsplit(base)
    if (
        parsed.scheme != "https" or not parsed.hostname
        or not parsed.hostname.endswith(".supabase.co")
        or parsed.hostname == PRODUCTION_HOST
        or parsed.netloc != parsed.hostname or parsed.path or parsed.query or parsed.fragment
    ):
        raise AuditError("本番と異なるテスト用SupabaseプロジェクトのHTTPS URLを指定してください。")
    if not key.startswith("sb_publishable_"):
        raise AuditError("テスト環境の公開可能キー（sb_publishable_）を指定してください。")

    fixture_ids = {name: str(UUID(fixtures[name])) for name in MENU_NAMES}
    if len(set(fixture_ids.values())) != len(fixture_ids):
        raise AuditError("テストメニューには互いに異なるIDを指定してください。")

    tokens = {role: os.environ["SAKURA_TEST_TOKEN_" + role.upper()] for role in EXPECTED}
    identities = set()
    for role, token in tokens.items():
        code, profile = get_json(base, key, "/auth/v1/user", token)
        if code != 200 or not isinstance(profile, dict) or not profile.get("id"):
            raise AuditError(f"{role}: テスト用セッションを確認できませんでした（HTTP {code}）。")
        if profile["id"] in identities:
            raise AuditError(f"{role}: ロールごとに別のテストアカウントを使用してください。")
        identities.add(profile["id"])

    identifiers = ",".join(fixture_ids.values())
    query = urlencode({"select": "id", "id": f"in.({identifiers})"})
    path = "/rest/v1/training_menus?" + query
    failed = False
    for role, expected in (("anonymous", set()), *EXPECTED.items()):
        code, result = get_json(base, key, path, tokens.get(role))
        if code == 200 and isinstance(result, list):
            returned = {row["id"] for row in result}
            passed = returned == {fixture_ids[name] for name in expected}
        else:
            # Anonymous users may be denied at the grant layer rather than see an empty result.
            passed = (
                role == "anonymous" and code in (401, 403)
                and isinstance(result, dict) and result.get("code") == "42501"
            )
        print(f"{role}: {'PASS' if passed else 'FAIL'} (HTTP {code})")
        failed |= not passed
    return int(failed)


def main():
    try:
        return run(
            os.environ["SAKURA_TEST_SUPABASE_URL"].rstrip("/"),
            os.environ["SAKURA_TEST_SUPABASE_PUBLISHABLE_KEY"],
            json.loads(os.environ["SAKURA_TEST_MENU_FIXTURES"]),
        )
    except AuditError as error:
        print(error, file=sys.stderr)
    except (KeyError, ValueError, TypeError):
        print("テスト環境の設定、セッション、メニューIDを確認してください。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
