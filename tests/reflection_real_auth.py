"""Exercise Reflection RPCs with GoTrue password sessions and local PostgREST only."""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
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

# Same immutable FIT bytes in two tabs produce this exact, team-scoped test ID
# (verified in gps-fit-051.test.mjs). Both requests share the same fixture account.
watch_id = "3a265926-96fa-8974-a2c3-4c7d2f0983c4"
watch_api = API + "/rpc/save_training_session_039"
watch_payload = dict(p_edit=False, p_request_id=watch_id, p_team_id=TEAM, p_athlete_id=ATHLETE,
                     p_log_date="2026-12-12", p_detail="Synthetic concurrent FIT training", p_metrics={},
                     p_scores=dict(distance_km=3.125), p_location_id=None, p_environment=None,
                     p_session_kind=None, p_duration=15)
tabs_ready = Barrier(2, timeout=5)

def submit_from_tab(_):
    tabs_ready.wait()
    return exchange(watch_api, watch_payload, self_)

with ThreadPoolExecutor(max_workers=2) as pool:
    results = list(pool.map(submit_from_tab, (1, 2)))
assert results == [(200, watch_id), (200, watch_id)], ("Concurrent watch save", results)
assert exchange(watch_api, watch_payload, self_) == (200, watch_id)
conflict = dict(watch_payload, p_detail="This older tab must not overwrite", p_duration=16)
assert exchange(watch_api, conflict, self_)[0] == 400
for actor in (coach, parent, another_team, None):
    assert exchange(watch_api, watch_payload, actor)[0] in (401, 403)

def saved_watch(access):
    query = ("/training_logs?select=id,detail,distance_km,duration_minutes&id=eq." + watch_id
             + "&team_id=eq." + TEAM + "&athlete_id=eq." + ATHLETE)
    req = Request(API + query, headers={"Authorization": "Bearer " + access})
    with urlopen(req, timeout=5) as response:
        return json.load(response)

assert saved_watch(self_) == [dict(id=watch_id, detail=watch_payload["p_detail"],
                                   distance_km=3.125, duration_minutes=15)]
assert saved_watch(another_team) == []
print("Real PostgREST: concurrent watch imports saved once, replay unchanged, foreign writes denied PASS")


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

# Use the real PostgREST query shape from the browser, with a one-row limit
# to require a second page. Assignment and role checks still run in SQL.
additional_athlete = "11000000-0000-0000-0000-000000000003"
extra_assignment = dict(p_team=TEAM, p_athlete=additional_athlete,
                        p_coach="10000000-0000-0000-0000-000000000001",
                        p_assigned=True)
assert ok("assignment_save", coach, extra_assignment) is True
status_url = API + "/rpc/reflection_coach_status_052?order=athlete_id.asc&limit=1"
report = dict(p_team=TEAM, p_period="monthly", p_target="2026-12")

def status_page(after=""):
    code, rows = exchange(status_url + ("&athlete_id=gt." + after if after else ""), report, coach)
    assert code == 200, ("Paginated status", code)
    return rows

assert status_page() == [dict(athlete_id=additional_athlete, submitted=False)]
assert status_page(additional_athlete) == [dict(athlete_id=ATHLETE, submitted=True)]
assert status_page(ATHLETE) == []
assert exchange(status_url, report, parent)[0] in (401, 403)
assert ok("assignment_save", coach, dict(extra_assignment, p_assigned=False)) is True
print("Real PostgREST: all coach status pages, ordering, and parent denial PASS")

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
# The app's history index reads headings only and relies on the same RLS as the full record.
index_url = (API + "/reflection_records_052?select=id,period,target_key,status,submitted_at,updated_at"
             + "&order=id.asc&status=in.(submitted,memo)&team_id=eq." + TEAM + "&athlete_id=eq." + ATHLETE)
index_fields = {"id", "period", "target_key", "status", "submitted_at", "updated_at"}

def history_index(access):
    req = Request(index_url, headers={"Authorization": "Bearer " + access})
    with urlopen(req, timeout=5) as response:
        return json.load(response)


assert history_index(parent) == []
assert history_index(another_team) == []
assert history_index(unlinked) == []
for actor in (self_, coach):
    heads = history_index(actor)
    assert len(heads) == 1 and set(heads[0]) == index_fields
    assert heads[0]["target_key"] == "2026-12"
prefs = dict(**who, p_monthly=True, p_annual=False, p_competition=False, p_camp=False)
assert ok("privacy_save", self_, prefs) is True
assert ok("load", parent, target)["status"] == "submitted"
assert len(history_index(parent)) == 1 and set(history_index(parent)[0]) == index_fields
assert ok("load", unlinked, target) is None
assert ok("load", another_team, target) is None
prefs["p_monthly"] = False
assert ok("privacy_save", self_, prefs) is True
assert ok("history", parent, who) == []
assert history_index(parent) == []
print("Real PostgREST: history headings exclude reflection body and honor parent sharing and coach assignment PASS")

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


def note_api(method, access, payload=None, filters=""):
    headers = {"Content-Type": "application/json", "Prefer": "return=representation"}
    if access:
        headers["Authorization"] = "Bearer " + access
    req = Request(API + "/team_notes_052?select=id,revision,title,body,pinned" + filters,
                  method=method, headers=headers,
                  data=json.dumps(payload).encode() if payload is not None else None)
    try:
        stream = urlopen(req, timeout=5)
    except HTTPError as error:
        stream = error
    with stream:
        return stream.status, json.load(stream)


entry = dict(team_id=TEAM, title="Synthetic team note", body="Bring water.", pinned=True)
for actor in (self_, parent, another_team, None):
    assert note_api("POST", actor, entry)[0] in (401, 403)
status, added = note_api("POST", coach, entry)
assert status == 201 and len(added) == 1 and added[0]["revision"] == 1, (status, added)
team_filter = "&team_id=eq." + TEAM
active_filter = team_filter + "&archived=eq.false"
row_filter = team_filter + "&id=eq." + added[0]["id"] + "&revision=eq."
for actor in (self_, parent):
    assert note_api("GET", actor, filters=active_filter) == (200, added)
assert note_api("GET", another_team, filters=active_filter) == (200, [])
assert note_api("GET", None, filters=active_filter)[0] in (401, 403)
for actor in (self_, parent, another_team):
    assert note_api("PATCH", actor, {"pinned": False}, row_filter + "1") == (200, [])
status, edited = note_api("PATCH", coach, {"body": "Bring water and a cap."}, row_filter + "1")
assert status == 200 and len(edited) == 1 and edited[0]["revision"] == 2, (status, edited)
assert note_api("PATCH", coach, {"body": "Stale overwrite"}, row_filter + "1") == (200, [])
assert note_api("GET", parent, filters=active_filter) == (200, edited)
status, archived = note_api("PATCH", coach, {"archived": True}, row_filter + "2")
assert status == 200 and len(archived) == 1 and archived[0]["revision"] == 3, (status, archived)
assert note_api("GET", parent, filters=team_filter) == (200, [])
assert note_api("GET", coach, filters=active_filter) == (200, [])
assert note_api("GET", coach, filters=team_filter) == (200, archived)
print("Real GoTrue + PostgREST: team note publish/read/pin/edit/archive and stale update rejection PASS")


def poll_api(action, access, **kwargs):
    return exchange(API + "/rpc/team_poll_" + action + "_052",
                    dict(p_team=TEAM, **kwargs), access)


setup = dict(p_title="Synthetic poll", p_options=["Sat", "Sun"], p_multi=True,
             p_deadline="2035-11-22T15:00:00Z")
for actor in (self_, parent, another_team, None):
    assert poll_api("create", actor, **setup)[0] in (401, 403)
status, poll = poll_api("create", coach, **setup)
assert status == 200 and isinstance(poll, str), (status, poll)
assert poll_api("list", another_team) == (200, [])
assert poll_api("vote", another_team, p_poll=poll, p_choices=[1])[0] == 403
for actor, choices in ((self_, [1]), (coach, [2]), (parent, [1, 2])):
    assert poll_api("vote", actor, p_poll=poll, p_choices=choices) == (200, True)
assert poll_api("vote", self_, p_poll=poll, p_choices=[]) == (200, True)
assert poll_api("list", self_)[1][0]["myChoices"] == []
assert poll_api("vote", self_, p_poll=poll, p_choices=[1]) == (200, True)
assert poll_api("list", coach)[1][0]["totals"] is None
assert poll_api("close", self_, p_poll=poll)[0] == 403
assert poll_api("close", coach, p_poll=poll) == (200, True)
result = poll_api("list", parent)[1][0]
assert result["totals"] == [2, 2] and result["myChoices"] == [1, 2]
assert not {"voters", "voter", "votes"} & result.keys()
assert poll_api("vote", parent, p_poll=poll, p_choices=[])[0] == 400
print("Real GoTrue + PostgREST: anonymous poll vote, withdrawal, permission and closed totals PASS")


def chat_api(action, access, **kwargs):
    return exchange(API + "/rpc/team_messages_" + action + "_052",
                    dict(p_team=TEAM, **kwargs), access)


message = dict(p_id="80000000-0000-0000-0000-000000000001",
               p_action="send", p_body="Synthetic chat", p_label="Fixture athlete")
assert chat_api("write", another_team, **message)[0] == 403
assert chat_api("write", self_, **message) == (200, True)
assert chat_api("write", self_, **message) == (200, True)
assert chat_api("list", another_team) == (200, [])
assert chat_api("list", None)[0] in (401, 403)
status, rows = chat_api("list", parent)
assert status == 200 and len(rows) == 1 and rows[0]["mine"] is False
assert rows[0]["role"] == "athlete" and rows[0]["body"] == "Synthetic chat"
assert "author_id" not in rows[0]
edit = dict(p_id=message["p_id"], p_action="edit", p_body="Updated synthetic chat", p_revision=1)
assert chat_api("write", parent, **edit) == (200, False)
assert chat_api("write", self_, **edit) == (200, True)
assert chat_api("write", self_, **edit) == (200, False)
assert chat_api("list", parent)[1][0]["body"] == "Updated synthetic chat"
hide = dict(p_id=message["p_id"], p_action="archive", p_revision=2)
assert chat_api("write", parent, **hide) == (200, False)
assert chat_api("write", coach, **hide) == (200, True)
assert chat_api("list", self_) == (200, [])
print("Real GoTrue + PostgREST: shared chat role access, retry, edit conflict and withdrawal PASS")
