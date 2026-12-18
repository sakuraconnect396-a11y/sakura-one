"""GoTrue + Mailpit + PostgREST: disposable runner, no external network."""
from html.parser import HTMLParser
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

AUTH = "http://127.0.0.1:9999"
REST = "http://127.0.0.1:3000"
MAIL = "http://127.0.0.1:8025"
APP = "http://127.0.0.1:18766/"
TEAM = "00000000-0000-0000-0000-000000000001"
ATHLETE = "20000000-0000-0000-0000-000000000052"
OTHER_ATHLETE = "20000000-0000-0000-0000-000000000001"
EVENT = "70000000-0000-0000-0000-000000000052"
VENUE = "51000000-0000-0000-0000-000000000001"
EMAIL = "beta-invitee@example.invalid"
CREDENTIALS = {"email": EMAIL, "password": "synthetic-beta-invite-password"}


class StopAtRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class VerifyLink(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        url = dict(attrs).get("href", "")
        parts = urlsplit(url)
        if tag == "a" and f"{parts.scheme}://{parts.netloc}" == AUTH and parts.path == "/verify":
            self.links.append(url)


opener = build_opener(ProxyHandler({}), StopAtRedirect())


def request(url, payload=None, bearer=None, expected=200, *, method=None):
    headers = {"Content-Type": "application/json"}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    if method == "PATCH":
        headers["Prefer"] = "return=representation"
    req = Request(url, data=None if payload is None else json.dumps(payload).encode(), headers=headers, method=method)
    try:
        stream = opener.open(req, timeout=5)
    except HTTPError as exc:
        stream = exc
    with stream:
        allowed = expected if isinstance(expected, tuple) else (expected,)
        assert stream.status in allowed, ("Unexpected HTTP status", urlsplit(url).path, stream.status)
        if 300 <= stream.status < 400:
            return stream.headers.get("Location", "")
        return json.load(stream) if stream.headers.get_content_type() == "application/json" else None


def rpc(name, values, bearer=None, expected=200):
    return request(REST + "/rpc/" + name, values, bearer, expected)


def password_login(credentials, expected=200):
    return request(AUTH + "/token?grant_type=password", credentials, expected=expected)


def confirmation_message():
    for _ in range(15):
        try:
            inbox = request(MAIL + "/api/v1/messages")
        except URLError:
            inbox = {}
        matches = [row for row in inbox.get("messages", [])
                   if any(x["Address"] == EMAIL for x in row.get("To", []))]
        if matches:
            assert len(matches) == 1
            return request(MAIL + "/api/v1/message/" + matches[0]["ID"])
        time.sleep(1)
    raise AssertionError("Confirmation mail not captured in the isolated mailbox")


def rows(path, athlete, fields):
    return REST + "/" + path + "?" + urlencode({
        "team_id": "eq." + TEAM,
        "athlete_id": "eq." + athlete,
        "select": fields,
        **({"event_id": "eq." + EVENT} if path == "event_attendance" else {}),
    })


DIARY = rows("training_logs", ATHLETE, "id,log_date,detail,distance_km,location_id,session_kind,duration_minutes")
ATTENDANCE = rows("event_attendance", ATHLETE, "status,reason")
DIARY_ENTRY = dict(
    p_request_id="60000000-0000-0000-0000-000000000052",
    p_team_id=TEAM, p_athlete_id=ATHLETE, p_log_date="2026-12-14", p_detail="Fictional first diary",
    p_metrics={}, p_scores={"distance_km": 4.25}, p_environment={"weather":"sunny"},
    p_location_id=VENUE, p_session_kind="morning", p_duration=25, p_edit=False,
)
ABSENT = {"status":"absent","reason":"都合：架空の連絡"}


def verify_daily_workflows(first, second, coach, other):
    assert rpc("save_training_session_039", DIARY_ENTRY, first) == DIARY_ENTRY["p_request_id"]
    # A retry after a lost save response must not duplicate the diary.
    assert rpc("save_training_session_039", DIARY_ENTRY, first) == DIARY_ENTRY["p_request_id"]
    expected_diary = [{
        "id": DIARY_ENTRY["p_request_id"], "log_date": DIARY_ENTRY["p_log_date"],
        "detail": DIARY_ENTRY["p_detail"], "distance_km":4.25, "location_id":VENUE,
        "session_kind":"morning", "duration_minutes":25,
    }]
    assert request(DIARY, bearer=second) == expected_diary
    assert request(DIARY, bearer=coach) == expected_diary
    assert request(DIARY, bearer=other) == []
    assert request(ATTENDANCE, bearer=first) == [{"status":"attending","reason":None}]
    assert request(ATTENDANCE, ABSENT, first, method="PATCH") == [ABSENT]
    assert request(ATTENDANCE, bearer=second) == [ABSENT]
    assert request(ATTENDANCE, bearer=other) == []
    assert request(ATTENDANCE, {"status":"attending","reason":None}, other, method="PATCH") == []
    assert request(rows("event_attendance", OTHER_ATHLETE, "status,reason"), ABSENT, first, method="PATCH") == []
    assert request(ATTENDANCE, bearer=second) == [ABSENT]


def main():
    coach = password_login({"email": "diary-role-1@example.invalid",
                            "password": "diary-fixture-password"})["access_token"]
    code = rpc("create_invite", {"p_team_id": TEAM, "p_athlete_id": ATHLETE, "p_role": "athlete"}, coach)
    assert isinstance(code, str) and len(code) == 36
    result = request(AUTH + "/signup?" + urlencode({"redirect_to": APP}), CREDENTIALS)
    assert not result.get("access_token")
    pending = password_login(CREDENTIALS, expected=400)
    assert pending.get("error_code") == "email_not_confirmed"
    rpc("accept_invite", {"p_code": code}, expected=(400, 401, 403))
    parser = VerifyLink()
    parser.feed(confirmation_message()["HTML"])
    assert len(parser.links) == 1
    link = parser.links[0]
    assert parse_qs(urlsplit(link).query).get("redirect_to") == [APP]
    assert code not in link
    returned = urlsplit(request(link, expected=(302, 303)))
    expected = urlsplit(APP)
    assert (returned.scheme, returned.netloc, returned.path) == (expected.scheme, expected.netloc, expected.path)
    assert "access_token" in parse_qs(returned.fragment)

    first = password_login(CREDENTIALS)["access_token"]
    roster = REST + "/team_members?select=team_id,role"
    assert request(roster, bearer=first) == []
    assert request(DIARY, bearer=first) == []
    assert request(ATTENDANCE, bearer=first) == []
    rpc("save_training_session_039", DIARY_ENTRY, first, expected=403)
    assert request(ATTENDANCE, ABSENT, first, method="PATCH") == []
    denied_target = dict(p_team=TEAM, p_athlete=ATHLETE, p_period="monthly", p_target="2026-12")
    assert rpc("reflection_load_052", denied_target, first) is None
    rpc("reflection_save_052", dict(denied_target, p_answers={"reflection":"Do not save"},
        p_submit=False, p_expected_revision=None), first, expected=403)
    assert rpc("accept_invite", {"p_code": code}, first) == TEAM
    assert request(roster, bearer=first) == [{"team_id": TEAM, "role": "athlete"}]
    rpc("accept_invite", {"p_code": code}, first, expected=400)
    # The other integration test set this team to monthly memo mode.
    target = dict(p_team=TEAM, p_athlete=ATHLETE, p_period="monthly", p_target="2026-12")
    memo = {"reflection": "Fictional student memo"}
    saved = rpc("reflection_save_052", dict(target, p_answers=memo, p_submit=False, p_expected_revision=None), first)
    assert saved["status"] == "memo"
    second = password_login(CREDENTIALS)["access_token"]
    assert rpc("reflection_load_052", target, second)["answers"] == memo
    assert rpc("reflection_load_052", dict(target, p_athlete=OTHER_ATHLETE), second) is None
    other = password_login({"email": "diary-role-2@example.invalid",
                            "password": "diary-fixture-password"})["access_token"]
    verify_daily_workflows(first, second, coach, other)
    # Disposable loopback-only account. Mailpit captures every outgoing message.
    import base64, hashlib, secrets
    verifier = secrets.token_urlsafe(32)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    request(AUTH + "/recover?" + urlencode({"redirect_to": APP}), {
        "email": EMAIL, "code_challenge": challenge, "code_challenge_method": "s256"})
    recovery = VerifyLink()
    for _ in range(15):
        for item in request(MAIL + "/api/v1/messages")["messages"]:
            if any(x["Address"] == EMAIL for x in item["To"]):
                recovery.feed(request(MAIL + "/api/v1/message/" + item["ID"])["HTML"])
        links = [u for u in recovery.links if parse_qs(urlsplit(u).query).get("type")==["recovery"]]
        if links:
            break
        time.sleep(1)
    callback = urlsplit(request(links[0], expected=(302,303)))
    assert not callback.fragment and callback.netloc == urlsplit(APP).netloc
    exchange = {"auth_code": parse_qs(callback.query)["code"][0], "code_verifier": verifier}
    session = request(AUTH + "/token?grant_type=pkce", exchange)
    assert session["user"]["email"] == EMAIL
    request(AUTH + "/token?grant_type=pkce", exchange, expected=(400,403,404,422))
    new_password = secrets.token_urlsafe(24)
    request(AUTH + "/user", {"password":new_password}, session["access_token"], method="PUT")
    password_login(CREDENTIALS, expected=400)
    fresh = password_login({"email":EMAIL,"password":new_password})["access_token"]
    assert rpc("reflection_load_052", target, fresh)["answers"] == memo
    print("PASS isolated PKCE recovery, one-use code, password change and record continuity")
    print("PASS isolated new student: email, invite, diary retry, attendance, saved memo, and peer isolation")


if __name__ == "__main__":
    main()
