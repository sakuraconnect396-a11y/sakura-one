"""HTTP tests that run inside the fixture database's isolated network namespace."""

import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import hmac
import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

BASE = "http://127.0.0.1:3000"
CLIENT = build_opener(ProxyHandler({}))
MEMBER_MENU_QUERY = (
    "/menus?select=id,team_id,training_date,detail,draft"
    "&team_id=eq.1&draft=eq.false&training_date=gte.2026-12-01"
    "&training_date=lt.2027-01-01&order=training_date.asc,id.asc"
)
PUBLISH = "/rpc/publish_training_draft"


def token_for(identity, secret):
    def encode(value):
        return base64.urlsafe_b64encode(value).rstrip(b"=")

    header = encode(b'{"alg":"HS256","typ":"JWT"}')
    claims = encode(json.dumps({
        "sub": identity,
        "role": "sakura_fixture_authenticated",
        "exp": int(time.time()) + 120,
    }).encode())
    unsigned = header + b"." + claims
    signed = hmac.new(secret.encode(), unsigned, hashlib.sha256).digest()
    return (unsigned + b"." + encode(signed)).decode()


def call(path, token=None, body=None, *, method=None, prefer=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    if prefer:
        headers["Prefer"] = prefer
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    request = Request(BASE + path, data=data, headers=headers, method=method)
    try:
        response = CLIENT.open(request, timeout=2)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


def wait_for_api():
    for _ in range(20):
        try:
            status, _ = call(MEMBER_MENU_QUERY)
            if status in (401, 403):
                return
        except URLError:
            pass
        time.sleep(0.5)
    raise AssertionError("Isolated PostgREST did not become ready")


def assert_menus(token, path, expected):
    status, rows = call(path, token)
    assert status == 200, f"Expected a menu collection, got HTTP {status}"
    assert [row["id"] for row in rows] == expected


def check_diary(users):
    day = "2026-12-05"
    log = dict(team_id=1, athlete_id=1, log_date=day, detail="練習日誌の架空データ", distance_km=5.25)
    read = "/training_logs?select=id,team_id,athlete_id,log_date,detail,distance_km"
    insert = read + "&on_conflict=team_id,athlete_id,log_date"
    preference = "resolution=ignore-duplicates,return=representation"

    def insert_diary():
        return call(insert, users["athlete_a"], log, prefer=preference)

    with ThreadPoolExecutor(max_workers=2) as workers:
        submissions = list(workers.map(lambda _: insert_diary(), range(2)))
    assert all(status == 201 for status, _ in submissions)
    created = [row for _, rows in submissions for row in rows]
    assert len(created) == 1 and created[0]["detail"] == log["detail"]
    row_id = created[0]["id"]
    scoped = read + f"&id=eq.{row_id}&team_id=eq.1&athlete_id=eq.1&log_date=eq.{day}"

    status, duplicates = call(insert, users["athlete_a"], dict(log, detail="別の入力"), prefer=preference)
    assert status == 201 and duplicates == []
    status, rows = call(scoped, users["athlete_a"])
    assert status == 200 and rows[0]["detail"] == log["detail"]
    print("Diary duplicate and concurrent creation: one record, original unchanged")

    for identity in ("athlete_b", "parent", "coach", "other_coach", "retired"):
        status, rows = call(read, users[identity])
        assert status == 200 and rows == [], identity
    status, _ = call(read)
    assert status in (401, 403)
    status, _ = call(insert, users["athlete_b"], log, prefer=preference)
    assert status == 403
    status, rows = call(scoped, users["athlete_b"], {"detail": "拒否される編集"},
                        method="PATCH", prefer="return=representation")
    assert status == 200 and rows == []
    status, _ = call(scoped, users["athlete_a"], {"athlete_id": 2},
                     method="PATCH", prefer="return=representation")
    assert status == 403
    status, rows = call(scoped, users["athlete_a"], {"detail": "編集した練習内容", "distance_km": None},
                        method="PATCH", prefer="return=representation")
    assert status == 200 and len(rows) == 1 and rows[0]["detail"] == "編集した練習内容"
    assert rows[0]["distance_km"] is None
    print("Diary owner-only read/write and immutable ownership: PASS")


def run(secret):
    wait_for_api()
    users = {
        identity: token_for(identity, secret)
        for identity in ("coach", "athlete_a", "athlete_b", "parent", "other_coach", "retired")
    }
    status, _ = call(MEMBER_MENU_QUERY)
    assert status in (401, 403), f"Anonymous access unexpectedly returned HTTP {status}"
    status, _ = call(MEMBER_MENU_QUERY, token_for("coach", "wrong-fixture-signing-key"))
    assert status == 401, "A token with an incorrect signature was accepted"

    for identity, allowed in {
        "athlete_a": ["selected_a", "team"],
        "athlete_b": ["selected_b", "team"],
        "parent": ["selected_a", "selected_b", "team"],
        "other_coach": [],
        "retired": [],
    }.items():
        assert_menus(users[identity], MEMBER_MENU_QUERY, allowed)
        print(f"{identity}: HTTP visibility PASS")

    assert_menus(users["athlete_a"], "/menus?select=id&id=eq.selected_b", [])
    assert_menus(users["athlete_a"], "/menus?select=id&id=eq.draft", [])
    assert_menus(users["other_coach"], "/menus?select=id&id=eq.selected_a", [])
    private_status, _ = call("/targets?select=athlete_id", users["athlete_a"])
    assert private_status == 404

    selected = dict(p_team=1, p_menu="draft", p_audience="selected", p_selected=[1])
    status, _ = call(PUBLISH, users["athlete_a"], selected)
    assert status == 403
    invalid = dict(selected, p_selected=[1, 99])
    status, _ = call(PUBLISH, users["coach"], invalid)
    assert status == 400
    assert_menus(users["coach"], "/menus?select=id&id=eq.draft&draft=eq.true", ["draft"])
    status, _ = call(PUBLISH, users["coach"], selected)
    assert status == 204, f"Publishing returned HTTP {status}"
    assert_menus(users["athlete_a"], MEMBER_MENU_QUERY, ["draft", "selected_a", "team"])
    assert_menus(users["athlete_b"], MEMBER_MENU_QUERY, ["selected_b", "team"])
    assert_menus(users["parent"], MEMBER_MENU_QUERY, ["draft", "selected_a", "selected_b", "team"])
    status, _ = call(PUBLISH, users["coach"], dict(selected, p_audience="team", p_selected=[]))
    assert status >= 400
    assert_menus(users["athlete_b"], MEMBER_MENU_QUERY, ["selected_b", "team"])
    print("Training publication and denial over real PostgREST: PASS")
    check_diary(users)


if __name__ == "__main__":
    run(os.environ["SAKURA_FIXTURE_JWT_KEY"])
