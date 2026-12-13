"""Exercise Reflection RPCs with GoTrue password sessions and local PostgREST only."""
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

AUTH = "http://127.0.0.1:9999"
API = "http://127.0.0.1:3000"
TEAM = "00000000-0000-0000-0000-000000000001"
ATHLETE = "20000000-0000-0000-0000-000000000001"
FIELDS = [dict(id="reflection", label="振り返り", type="text", mode="required")]


def exchange(url, payload, access=None):
    headers = {"Content-Type": "application/json"}
    if access:
        headers["Authorization"] = "Bearer " + access
    request = Request(url, headers=headers, data=json.dumps(payload).encode())
    try:
        stream = urlopen(request, timeout=5)
    except HTTPError as error:
        stream = error
    with stream:
        raw = stream.read()
        return stream.status, json.loads(raw) if raw else None


def token(role):
    code, body = exchange(AUTH + "/token?grant_type=password", {
        "email": f"diary-role-{role}@example.invalid",
        "password": "diary-fixture-password",
    })
    assert code == 200, ("Fixture Auth rejected user", role, code)
    return body["access_token"]


coach, self_, parent, another_team, unlinked = map(token, (1, 2, 3, 4, 5))
who = dict(p_team=TEAM, p_athlete=ATHLETE)
target = dict(**who, p_period="monthly", p_target="2026-12")


def rpc(name, access, payload):
    return exchange(API + "/rpc/reflection_" + name + "_052", payload, access)


def ok(name, access, payload):
    status, content = rpc(name, access, payload)
    assert status == 200, (name, status, str(content)[:240])
    return content


def rejected(name, access, payload):
    status, content = rpc(name, access, payload)
    assert status in (400, 401, 403), (name, status, str(content)[:240])


for _ in range(12):
    try:
        if rpc("history", self_, who)[0] == 200:
            break
    except URLError:
        pass
    time.sleep(1)
else:
    raise AssertionError("Reflection RPCs unavailable after schema reload")

settings = dict(p_team=TEAM, p_period="monthly", p_enabled=True, p_fields=FIELDS,
                p_metrics=["trainingDays"], p_feedback=False, p_expected_version=0,
                p_submission_mode="submission")
assert ok("settings_save", coach, settings) == 1
rejected("settings_save", another_team, settings)
rejected("history", None, who)
due = dict(p_team=TEAM, p_period="monthly", p_target="2026-12",
           p_due="2026-12-28", p_remind=True)
rejected("deadline_save", parent, due)
assert ok("deadline_save", coach, due) is True
assert ok("deadline_load", self_, target)["dueOn"] == "2026-12-28"
rejected("deadline_load", parent, target)

draft = dict(**target, p_answers={"reflection": "Synthetic first draft"},
             p_submit=False, p_expected_revision=None)
assert ok("save", self_, draft)["status"] == "draft"
assert ok("load", coach, target) is None
assert ok("load", parent, target) is None
rejected("save", parent, draft)
draft.update(p_answers={"reflection": "Synthetic submitted"}, p_submit=True, p_expected_revision=1)
assert ok("save", self_, draft)["status"] == "submitted"
assert ok("load", coach, target)["answers"] == draft["p_answers"]
roster = dict(**who, p_search="")
assignment = dict(**who, p_coach="10000000-0000-0000-0000-000000000005", p_assigned=True)
assert ok("assignment_roster", unlinked, roster) is None
assert ok("assignment_roster", another_team, roster) is None
rejected("assignment_save", unlinked, assignment)
rejected("assignment_save", parent, assignment)
rejected("assignment_save", None, assignment)
assert any(row["id"] == assignment["p_coach"] and not row["assigned"]
           for row in ok("assignment_roster", coach, roster)["items"])
assert ok("load", unlinked, target) is None
assert ok("assignment_save", coach, assignment) is True
assert ok("load", unlinked, target)["answers"] == draft["p_answers"]
assert ok("assignment_save", coach, dict(assignment, p_assigned=False)) is True
assert ok("load", unlinked, target) is None
assert ok("history", parent, who) == []
prefs = dict(**who, p_monthly=True, p_annual=False, p_competition=False, p_camp=False)
assert ok("privacy_save", self_, prefs) is True
assert ok("load", parent, target)["status"] == "submitted"
assert ok("load", unlinked, target) is None
assert ok("load", another_team, target) is None
prefs["p_monthly"] = False
assert ok("privacy_save", self_, prefs) is True
assert ok("history", parent, who) == []

assert ok("settings_save", coach, dict(settings, p_expected_version=1, p_submission_mode="memo")) == 2
memo_target = dict(target, p_target="2026-10")
memo = dict(**memo_target, p_answers={"reflection": "Synthetic memo"}, p_submit=False, p_expected_revision=None)
assert ok("save", self_, memo)["status"] == "memo"
memo.update(p_answers={"reflection": "Synthetic updated memo"}, p_expected_revision=1)
assert ok("save", self_, memo)["revision"] == 2
assert ok("load", coach, memo_target)["answers"] == memo["p_answers"]
prefs["p_monthly"] = True
assert ok("privacy_save", self_, prefs) is True
assert ok("load", parent, memo_target) is None
assert [row["status"] for row in ok("history", parent, who)] == ["submitted"]
assert ok("deadline_load", self_, memo_target) is None
rejected("deadline_save", coach, dict(due, p_target="2026-10"))
assert ok("coach_status", coach, dict(p_team=TEAM, p_period="monthly", p_target="2026-10")) == []
print("Real GoTrue + PostgREST: deadline, draft/submit, parent share/revoke, assignment add/revoke, memo edit and role isolation PASS")
