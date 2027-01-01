"""Browser regressions for the training planner, with all external requests intercepted."""

from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TEST_TIME = datetime(2026, 12, 11, 3, tzinfo=timezone.utc)
TRAINING_DAY = "2026-12-05"
INVITE_CODE = "12345678-1234-1234-1234-123456789abc"
LONG_MENU = "10kmジョグ＋流し200m×2本\n" + "長い練習メニューを全文で表示します。" * 12


class TrainingApi:
    def __init__(self):
        self.role = "coach"
        self.linked_sibling = False
        self.revoke_denied = True
        self.accept_denied = True
        self.accept_calls = 0
        self.signups = 0
        self.practice = None
        self.home_menu_failed = False
        self.home_attendance_failed = False
        self.home_attendance_requests = 0
        self.sites = ["横浜","世田谷","未使用拠点"]
        self.event_detail_last_page_failed = True
        self.event_candidates_failed = True
        self.event_attendance_reads = 0
        self.event_registrations = []
        self.event_registered_fixture_athletes = set()
        self.calendar_menu_failed = False
        self.makeup_saved = False
        self.makeup_failure = False
        self.makeup_removed_absence = False
        self.makeup_submissions = []
        self.diary_rows = []
        self.diary_read_failure = False
        self.diary_requests = []
        self.conflict_id = None
        self.patches = []
        self.athlete_creates = []
        self.athlete_checks = []
        self.large_roster = False
        self.roster_failed = False
        self.roster_offsets = []
        self.competition_picker = False
        self.competition_history_offsets = []
        self.fail_competition_history = True
        self.competition_offsets = []
        self.athletes = {
            "fixture-team": [
                dict(id="a", name="架空 Ａ", grade="中1", event="短距離", status="active"),
                dict(id="b", name="架空B", grade="中2", event="長距離", status="paused"),
                dict(id="c", name="架空C", grade="中2", event="短距離", status="active"),
            ],
            "fixture-other-team": [
                dict(id="d", name="別チーム選手", grade="高1", event="跳躍", status="active"),
            ],
        }
        self.rows = [
            dict(id="initial", training_date=TRAINING_DAY, detail=LONG_MENU, notes="備考", draft=True),
            dict(id="month-end", training_date="2026-12-31", detail="休み", notes=None, draft=False),
        ]

    def respond(self, route):
        request = route.request
        url = urlsplit(request.url)
        if url.path == "/rest/v1/team_notes_052" and parse_qs(url.query).get("select")==["audience"]:
            return route.fulfill(status=400,json={"code":"42703"})
        if url.path == "/auth/v1/token":
            route.fulfill(json={"access_token": "fixture-token",
                              "user": {"id": "fixture-user", "email": "new@example.invalid"}})
            return
        if url.path == "/auth/v1/signup":
            assert request.post_data_json == {
                "email": "new@example.invalid", "password": "fixture-password"
            }
            self.signups += 1
            route.fulfill(json={"user": {"id": "fixture-signup"}})
            return
        assert request.headers["authorization"] == "Bearer fixture-token"
        # Historical regression identities have no scoped-coach grants.
        # The external-team review overlay discovers scope on login; its
        # dedicated fixtures override these endpoints to test explicit access.
        if url.path == "/rest/v1/rpc/external_my_location_teams_315":
            assert request.method=="POST" and request.post_data_json=={}
            return route.fulfill(json=[])
        if url.path == "/rest/v1/rpc/external_manager_location_coaches_315":
            assert request.method=="POST" and self.role=="coach" and set(request.post_data_json)=={"p_team"}
            return route.fulfill(status=403,json={"code":"42501"})
        # Default synthetic environment is the currently unconnected beta.
        # Dedicated feature fixtures override these calls to exercise writes.
        if url.path in ("/rest/v1/rpc/get_coach_practice_week_v1","/rest/v1/rpc/coach_lesson_bookings_read_v1"):
            assert self.role=="coach" and request.method=="POST"
            return route.fulfill(status=404,json={"code":"PGRST202"})
        if url.path=="/rest/v1/rpc/get_family_course_preference_for_coach_v1":
            assert self.role=="coach" and request.method=="POST"
            return route.fulfill(json=None)
        if url.path == "/rest/v1/staff_feedback_040" and "own_receipt" in parse_qs(url.query):
            q=parse_qs(url.query)
            assert request.method=="GET" and self.role=="athlete" and q["author"]==["neq.fixture-user"] and q["own_receipt"]==["is.null"] and q["own_receipt.reader"]==["eq.fixture-user"]
            assert q["team_id"]==["eq.fixture-team"] and q["athlete_id"]==["eq.a"] and q["log_id"]==["not.is.null"]
            return route.fulfill(json=[])
        if url.path == "/rest/v1/rpc/get_chat_unread_total_v1":
            assert request.method=="POST" and request.post_data_json=={}
            return route.fulfill(json=0)
        if url.path == "/auth/v1/logout":
            route.fulfill(status=204)
        elif url.path == "/rest/v1/team_members":
            route.fulfill(json=[
                {"role": self.role, "teams": {"id": team, "name": team}}
                for team in self.athletes
            ])
        elif url.path == "/rest/v1/athletes":
            if request.method == "POST":
                assert self.role == "coach"
                athlete = request.post_data_json
                self.athlete_creates.append(athlete)
                # First attempt committed; the second distinct creation did not.
                if len(self.athlete_creates) == 2:
                    route.abort()
                    return
                team_rows = self.athletes[athlete["team_id"]]
                assert not any(row["id"] == athlete["id"] for row in team_rows)
                team_rows.append(dict(athlete))
                if len(self.athlete_creates) == 1:
                    route.abort()
                    return
                route.fulfill(json=[{"id": athlete["id"]}])
                return
            team = parse_qs(url.query)["team_id"][0].removeprefix("eq.")
            rows = self.athletes[team]
            query = parse_qs(url.query)
            if query.get("select") in (["id,name,grade,event,status,competition_category"],["id,name,grade,event,status,competition_category,user_id,team_id"]):
                assert self.role == "coach"
                assert query["order"] == ["name.asc,id.asc"]
                assert query["limit"] == ["200"]
                offset = int(query["offset"][0])
                if self.large_roster and team == "fixture-team":
                    self.roster_offsets.append(offset)
                    if offset == 1000 and not self.roster_failed:
                        self.roster_failed = True
                        route.fulfill(status=503, json={"message": "fixture roster outage"})
                        return
                    rows = [
                        dict(id=f"roster-{i:04d}", name=f"架空選手{i:04d}", grade="高1", event="長距離",
                             status="graduated" if i == 1003 else "withdrawn" if i == 1002 else "active")
                        for i in range(1, 1004)
                    ]
                route.fulfill(json=[dict(r,team_id=team,user_id=r.get("user_id")) for r in rows[offset:offset+200]] if "user_id,team_id" in query["select"][0] else rows[offset:offset+200])
                return
            if query.get("select") == ["id"] and "id" in query:
                athlete_id = query["id"][0].removeprefix("eq.")
                self.athlete_checks.append((team, athlete_id))
                if len(self.athlete_checks) == 1:
                    route.fulfill(status=503, json={})
                    return
                route.fulfill(json=[{"id": row["id"]} for row in rows if row["id"] == athlete_id])
                return
            if query.get("select") in (["id,name"],["id,name,grade,event"]) and query.get("status") == ["eq.active"] and self.role == "coach":
                assert request.method == "GET"
                if self.competition_picker:
                    assert query["limit"] == ["200"] and query["order"] == ["name.asc,id.asc"]
                    offset = int(query["offset"][0])
                    self.competition_offsets.append((team, offset))
                    if team == "fixture-team":
                        if offset == 1000 and self.competition_offsets.count((team, 1000)) == 1:
                            route.fulfill(status=503, json={"message": "fixture roster outage"})
                            return
                        rows = [dict(id=f"result-{i:04d}", name=f"架空選手{i:04d}") for i in range(1, 1004)]
                    else:
                        rows = [{"id": "d", "name": "別チーム選手"}]
                    route.fulfill(json=rows[offset:offset + 200])
                    return
                if team == "fixture-team" and query.get("order") == ["name.asc,id.asc"]:
                    offset = int(query["offset"][0])
                    assert query["limit"] == ["200"]
                    if offset == 1000 and self.event_candidates_failed:
                        self.event_candidates_failed = False
                        route.fulfill(status=503, json={"message": "fixture roster outage"})
                        return
                    rows = [dict(id=f"fictional-{i:04d}", name=f"架空{i:04d}") for i in range(1003)]
                    route.fulfill(json=rows[offset:offset + 200])
                    return
            if self.role in ("athlete", "parent"):
                rows = [dict(rows[0], user_id="fixture-user" if self.role == "athlete" else "fixture-athlete")] if team == "fixture-team" else []
                if rows and self.role == "parent" and self.linked_sibling:
                    rows += [dict(id="sibling", name="架空のとても長いお子さんの名前" * 6,
                                  grade="高1", event="跳躍", status="active")]
            route.fulfill(json=rows)
        elif url.path == "/rest/v1/parent_links":
            filters = parse_qs(url.query)
            if filters.get("select")==["team_id,athlete_id"]:
                assert self.role=="coach" and filters.get("order")==["athlete_id.asc,parent_user_id.asc"]
                return route.fulfill(json=[])
            assert filters["parent_user_id"] == ["eq.fixture-user"]
            ids = ["a"] + (["sibling"] if self.linked_sibling else [])
            route.fulfill(json=[{"athlete_id": athlete_id} for athlete_id in ids]
                          if filters["team_id"] == ["eq.fixture-team"] else [])
        elif url.path == "/rest/v1/rpc/register_event_athletes":
            assert request.method == "POST" and self.role == "coach"
            first = not self.event_registrations
            assert request.post_data_json == {
                "p_team_id": "fixture-team", "p_event_id": "ongoing",
                "p_athlete_ids": ["fictional-1001", "fictional-1002"] if first else ["fictional-1002"],
            }
            self.event_registrations.append(request.post_data_json)
            # First commit only one eligible row, then lose the response. The
            # following verification read also fails once. No blind POST retry.
            if first:
                self.event_registered_fixture_athletes.add(1001)
                self.event_detail_last_page_failed = True
                route.abort()
            else:
                assert len(self.event_registrations) == 2
                self.event_registered_fixture_athletes.add(1002)
                route.fulfill(json=1)
        elif url.path == "/rest/v1/rpc/accept_invite":
            assert request.post_data_json == {"p_code": INVITE_CODE}
            self.accept_calls += 1
            if self.accept_denied:
                route.fulfill(status=400, json={"code": "P0001"})
            else:
                route.fulfill(status=204)
        elif url.path == "/rest/v1/rpc/create_invite":
            assert request.post_data_json == {
                "p_team_id": "fixture-team", "p_athlete_id": "a", "p_role": "athlete"
            }
            route.fulfill(json=INVITE_CODE)
        elif url.path == "/rest/v1/rpc/revoke_invite":
            assert request.post_data_json == {"p_code": INVITE_CODE}
            route.fulfill(json=not self.revoke_denied)
        elif url.path == "/rest/v1/notifications":
            assert parse_qs(url.query)["user_id"]==["eq.fixture-user"]
            route.fulfill(json=[dict(id="news",user_id="fixture-user",title="架空の連絡",created_at="2026-12-09T09:00:00Z",
                                     read_at=getattr(self,"notice_read",None))])
        elif url.path == "/rest/v1/rpc/mark_notification_read":
            assert request.method=="POST" and request.post_data_json=={"p_notification_id":"news"}
            self.notice_read="2026-12-11T00:00:00Z"
            route.fulfill(json=True)
        elif url.path == "/rest/v1/event_attendance" and parse_qs(url.query).get("select") == ["event_id,status"]:
            query = parse_qs(url.query)
            assert query["team_id"] == ["eq.fixture-team"] and request.method == "GET"
            if query["athlete_id"] == ["eq.sibling"] and self.linked_sibling:
                route.fulfill(json=[])
                return
            assert query["athlete_id"] == ["eq.a"]
            if self.makeup_failure:
                self.makeup_failure = False
                route.fulfill(status=503,json={"message":"fixture makeup read outage"})
                return
            route.fulfill(json=[
                dict(event_id="practice",status="absent" if self.makeup_saved and not self.makeup_removed_absence else "attending"),
                dict(event_id="already-assigned",status="attending"),
                dict(event_id="not-source",status="absent"),
            ])
        elif url.path == "/rest/v1/team_events" and parse_qs(url.query).get("event_type") == ["in.(practice,makeup)"]:
            query = parse_qs(url.query)
            assert query["team_id"] == ["eq.fixture-team"] and query["cancelled"] == ["eq.false"] and query["attendance_required"] == ["eq.true"]
            route.fulfill(json=[dict(id=i,title=title,event_date=date,event_type=kind,location="架空拠点")
                               for i,title,date,kind in [
                                 ("practice","今日の架空練習","2026-12-11","practice"),
                                 ("target","別の拠点の練習","2026-12-19","makeup"),
                                 ("already-assigned","出欠割当済みの練習","2026-12-19","practice"),
                                 ("already-requested","申請済みの振替先","2026-12-19","makeup"),
                                 ("not-source","通常練習ではない振替枠","2026-12-11","makeup"),
                                 ("past","昨日の練習","2026-12-10","practice"),
                               ]])
        elif url.path == "/rest/v1/makeup_requests" and self.role in ("athlete","parent"):
            query=parse_qs(url.query)
            assert query["team_id"] == ["eq.fixture-team"] and request.method == "GET"
            if query["athlete_id"] == ["eq.sibling"] and self.linked_sibling:
                route.fulfill(json=[])
                return
            assert query["athlete_id"] == ["eq.a"]
            route.fulfill(json=[
                dict(id="history",source_event_id="past",target_event_id="already-requested",status="pending"),
            ] + [dict(id="applied",source_event_id="practice",target_event_id="target",status="pending")
                 for _ in self.makeup_submissions])
        elif url.path == "/rest/v1/rpc/submit_makeup_request":
            assert self.role in ("athlete","parent") and request.method == "POST"
            assert request.post_data_json==dict(p_team="fixture-team",p_athlete="a",p_source="practice",p_target="target")
            self.makeup_submissions.append(request.post_data_json)
            route.fulfill(json="applied")
        elif url.path == "/rest/v1/event_attendance" and request.method=="PATCH":
            assert self.role in ("parent","athlete")
            query=parse_qs(url.query)
            assert query["event_id"]==["eq.practice"] and query["athlete_id"]==["eq.a"]
            assert query["updated_at"]==["eq.2026-12-09T09:00:00Z"]
            assert request.post_data_json==dict(status="absent",reason="学校行事")
            self.makeup_saved = True
            route.fulfill(json=[dict(team_id="fixture-team",event_id="practice",athlete_id="a",updated_at="2026-12-11T00:00:00Z",**request.post_data_json)])
        elif url.path == "/rest/v1/team_events" and request.method=="POST" and request.post_data_json.get("calendar_closure"):
            data=request.post_data_json
            assert self.role=="coach" and data["event_type"]=="other" and not data["attendance_required"]
            self.holidays=[dict(data,id="break1",cancelled=False)]
            route.fulfill(status=201,json=[{"id":"break1"}])
        elif url.path == "/rest/v1/team_events" and "calendar_closure" in parse_qs(url.query).get("select",[""])[0]:
            route.fulfill(json=getattr(self,"holidays",[]))
        elif url.path == "/rest/v1/team_events" and request.method=="PATCH":
            query=parse_qs(url.query)
            assert query["id"]==["eq.new-practice"] and query["notes"]==["eq."+self.practice["notes"]]
            assert list(request.post_data_json)==["notes"]
            self.practice.update(request.post_data_json)
            assert "飲み物" in self.practice["notes"] and "400m × 5本" in self.practice["notes"]
            route.fulfill(json=[{"id":"new-practice"}])
        elif url.path == "/rest/v1/team_events" and parse_qs(url.query).get("event_type")==["eq.practice"]:
            query=parse_qs(url.query)
            assert query["cancelled"]==["eq.false"] and query["calendar_closure"]==["eq.false"]
            include=self.practice and query["event_date"][0][3:]>"2026-12-18" and query["or"][0][14:24]<="2026-12-18" and query.get("team_id")!=["eq.fixture-other-team"]
            route.fulfill(json=[dict(self.practice,team_locations={"name":"世田谷"})] if include else [])
        elif url.path == "/rest/v1/team_events" and request.method == "POST":
            assert request.post_data_json["calendar_location_id"]=="世田谷"
            data=request.post_data_json
            assert data["title"]=="練習" and data["event_type"]=="practice"
            assert data["event_date"]=="2026-12-18" and data["attendance_required"]
            assert "400m × 5本" in data["notes"] and "飲み物" in data["notes"]
            self.practice=dict(data,id="new-practice")
            route.fulfill(status=201,json=[{"id":"new-practice"}])
        elif url.path == "/rest/v1/team_events" and parse_qs(url.query).get("order") == ["event_date,id"] and parse_qs(url.query).get("calendar_closure") in (["eq.true"],["eq.false"]):
            assert self.role == "coach" and request.method == "GET"
            route.fulfill(json=[])
        elif url.path == "/rest/v1/rpc/coach_regular_practice_counts_v1":
            assert self.role == "coach" and request.method == "POST"
            route.fulfill(json=[])
        elif url.path == "/rest/v1/team_events" and "calendar_location_id" in parse_qs(url.query).get("select", [""])[0] and parse_qs(url.query).get("attendance_required") == ["eq.true"]:
            query = parse_qs(url.query)
            assert query["team_id"] in (["eq.fixture-team"], ["eq.fixture-other-team"])
            assert request.method == "GET"
            if query["team_id"] != ["eq.fixture-team"]:
                route.fulfill(json=[])
                return
            first = "2026-12-01" if "event_date" in query else "2026-12-11"
            assert query.get("event_date") == (["lt.2027-01-01"] if first.endswith("01") else None)
            # Match the API's inclusive-overlap contract before returning fixtures.
            if query.get("or") != [f"(end_date.gte.{first},and(end_date.is.null,event_date.gte.{first}))"]:
                route.fulfill(json=[])
                return
            events = [
                ("early", "前月から続く合宿", "2026-11-29", "2026-12-02"),
                ("old", "終了した練習", "2026-12-03", None),
                ("ongoing", "開催中の合宿", "2026-12-10", "2026-12-11"),
                ("today", "今日の練習", "2026-12-11", None),
            ]
            assert query["order"] == ["event_date.asc,id.asc"] and query["limit"] == ["200"]
            events += [(f"future-{i:03d}", f"追加の架空大会{i:03d}", "2026-12-20", None) for i in range(201)]
            offset = int(query["offset"][0])
            if self.practice:
                events.append(("new-practice","練習","2026-12-18",None))
            matching = sorted((e for e in events if (e[3] or e[2]) >= first), key=lambda e: (e[2], e[0]))
            route.fulfill(json=[
                self.practice if i=="new-practice" else dict(id=i, title=title, event_date=start, end_date=end,
                     event_type="camp" if end else "practice", cancelled=False)
                for i, title, start, end in matching[offset:offset + 200]
            ])
        elif url.path == "/rest/v1/event_attendance" and parse_qs(url.query).get("event_id") == ["eq.new-practice"]:
            route.fulfill(json=[dict(athlete_id="fixture",status="absent",reason="学校行事",athletes=dict(name="架空選手",status="active"))])
        elif url.path == "/rest/v1/event_attendance" and parse_qs(url.query).get("event_id") == ["eq.ongoing"]:
            query = parse_qs(url.query)
            self.event_attendance_reads += 1
            assert self.role == "coach" and request.method == "GET"
            assert query["team_id"] == ["eq.fixture-team"]
            assert query["order"] == ["athlete_id"] and query["limit"] == ["200"]
            offset = int(query["offset"][0])
            if offset == 1000 and self.event_detail_last_page_failed:
                self.event_detail_last_page_failed = False
                route.fulfill(status=503, json={"message": "fixture page outage"})
                return
            route.fulfill(json=[
                dict(athlete_id=f"fictional-{i:04d}", status="absent" if i == 1000 else "attending",
                     reason="最後の架空の欠席理由" if i == 1000 else None,
                     athletes=dict(name=f"架空{i:04d}", status="active"))
                for i in range(offset, min(1001 + len(self.event_registered_fixture_athletes), offset + 200))
            ])
        elif url.path == "/rest/v1/event_attendance" and parse_qs(url.query).get("team_events.attendance_required") == ["eq.true"] and self.role in ("athlete", "parent"):
            query = parse_qs(url.query)
            if query["athlete_id"] == ["eq.sibling"] and self.linked_sibling:
                route.fulfill(json=[])
                return
            assert query["team_id"] == ["eq.fixture-team"] and query["athlete_id"] == ["eq.a"]
            assert query["team_events.cancelled"] == ["eq.false"] and request.method == "GET"
            if query.get("team_events.or") != ["(end_date.gte.2026-12-11,and(end_date.is.null,event_date.gte.2026-12-11))"]:
                route.fulfill(json=[])
                return
            events = [
                ("camp", "開催中の架空合宿", "2026-12-09", "2026-12-11", "camp", False),
                ("practice", "今日の架空練習", "2026-12-11", None, "practice", False),
                ("competition", "明日の架空大会", "2026-12-12", None, "competition", False),
                ("old", "終了済みの架空合宿", "2026-12-08", "2026-12-10", "camp", False),
                ("cancelled", "中止の架空大会", "2026-12-12", None, "competition", True),
            ]
            route.fulfill(json=[
                dict(event_id=i, athlete_id="a", status="attending", reason=None, updated_at="2026-12-09T09:00:00Z",
                     team_events=dict(title=title, event_date=start, end_date=end, event_type=kind,notes=self.practice["notes"] if kind=="practice" and self.practice else None))
                for i, title, start, end, kind, cancelled in events
                if (end or start) >= "2026-12-11" and not cancelled
            ])
        elif url.path == "/rest/v1/event_attendance" and parse_qs(url.query).get("team_events.attendance_required") == ["eq.true"]:
            query = parse_qs(url.query)
            assert self.role == "coach" and request.method == "GET"
            self.home_attendance_requests += 1
            if self.home_attendance_failed:
                route.fulfill(status=503, json={"message": "fictional outage"})
                return
            today = "2026-12-11"
            if (query.get("team_events.event_date") != ["lte.2027-01-10"]
                    or query.get("team_events.or") != [f"(end_date.gte.{today},and(end_date.is.null,event_date.gte.{today}))"]):
                route.fulfill(json=[])
                return
            assert query["team_events.cancelled"] == ["eq.false"]
            assert query["order"] == ["event_id,athlete_id"] and query["limit"] == ["200"]
            if query["team_id"] == ["eq.fixture-other-team"]:
                route.fulfill(json=[])
                return
            assert query["team_id"] == ["eq.fixture-team"]
            events = [
                ("camp", "ホームの架空合宿", "2026-12-09", today, "横浜", False, 201),
                ("cancel", "ホームの中止済み", today, None, "横浜", True, 1),
                ("next", "ホームの明日", "2026-12-12", None, "世田谷", False, 1),
                ("old", "ホームの終了済み", "2026-12-08", "2026-12-10", "世田谷", False, 1),
                ("practice", "ホームの通常練習", today, None, "世田谷", False, 1),
            ]
            rows = [
                dict(event_id=key, athlete_id=f"fixture-{i:04d}",
                     status="absent" if key == "camp" and i == 200 else "attending",
                     reason="架空の欠席理由" if key == "camp" and i == 200 else None,
                     athletes=dict(name="架空選手"),
                     team_events=dict(title=title, event_date=start, end_date=end,
                                      location=location, calendar_location_id=location))
                for key, title, start, end, location, cancelled, count in events
                if start <= "2027-01-10" and today <= (end or start) and not cancelled
                for i in range(count)
            ]
            offset = int(query["offset"][0])
            route.fulfill(json=rows[offset:offset + 200])
        elif url.path == "/rest/v1/athlete_locations":
            if parse_qs(url.query).get("select")==["team_id,athlete_id,location_id"]:
                assert self.role=="coach" and request.method=="GET"
                route.fulfill(json=[]);return
            route.fulfill(json=[dict(athlete_id="a",location_id="世田谷")]+[dict(athlete_id="sibling",location_id=n) for n in self.sites])
        elif url.path == "/rest/v1/team_locations":
            if request.method=="PATCH":
                assert self.role=="coach"
                site=parse_qs(url.query)["id"][0][3:]
                self.weekdays[site]=request.post_data_json["practice_days"]
                route.fulfill(json=[dict(id=site,practice_days=self.weekdays[site])])
                return
            if request.method == "POST":
                assert request.post_data_json == {"name":"新拠点","team_id":"fixture-team"}
                self.sites.append("新拠点")
                route.fulfill(status=201,body="")
                return
            assert request.method == "GET"
            names = self.sites if parse_qs(url.query)["team_id"]==["eq.fixture-team"] else ["別チーム拠点"]
            if parse_qs(url.query).get("select") in (["team_id,id,name,is_active"],["team_id,id,name,is_active,practice_days"]):
                assert self.role=="coach"
                team=parse_qs(url.query)["team_id"][0][3:]
                route.fulfill(json=[dict(team_id=team,id=n,name=n,is_active=True,practice_days=getattr(self,"weekdays",{}).get(n)) for n in names]);return
            route.fulfill(json=[dict(id=name, name=name, is_active=True,practice_days=getattr(self,"weekdays",{}).get(name)) for name in names])
        elif url.path == "/rest/v1/competition_records":
            filters = parse_qs(url.query)
            if self.competition_picker:
                assert self.role == "coach"
                assert filters["team_id"] == ["eq.fixture-team"]
                if filters["athlete_id"] != ["eq.result-1003"]:
                    assert request.method == "GET"
                    route.fulfill(json=[])
                    return
                if request.method == "PATCH":
                    assert filters["select"] == ["id,approval_status"]
                    assert filters["id"] == ["eq.fixture-record-pending"]
                    assert filters["approval_status"] == ["eq.pending"]
                    assert request.post_data_json == {"approval_status": "approved"}
                    assert not getattr(self, "competition_approved", False), "approval must not be retried"
                    self.competition_approved = True
                    self.fail_competition_history = True
                    route.fulfill(json=[{"id": "fixture-record-pending", "approval_status": "approved"}])
                    return
                assert request.method == "GET"
                assert filters["order"] == ["competition_date.desc,id.desc"]
                assert filters["limit"] == ["200"]
                offset = int(filters["offset"][0])
                self.competition_history_offsets.append(offset)
                if offset == 1000 and self.fail_competition_history:
                    self.fail_competition_history = False
                    route.fulfill(status=503, json={})
                    return
                rows = [
                    dict(id=f"fixture-record-{i:04d}", competition_date="2026-12-01",
                         competition_name="最近の架空記録" if i == 0 else f"架空記録{i + 1}",
                         event="1500m", result_value=285.11, result_unit="seconds",
                         wind=None, official=True, approval_status="approved")
                    for i in range(1000)
                ] + [
                    dict(id="fixture-record-oldest", competition_date="2025-04-01",
                         competition_name="過去の架空自己ベスト", event="1500m", result_value=270,
                         result_unit="seconds", wind=None, official=True, approval_status="approved"),
                    dict(id="fixture-record-wind", competition_date="2025-03-01",
                         competition_name="対象外の風速", event="1500m", result_value=255,
                         result_unit="seconds", wind=2.1, official=True, approval_status="approved"),
                    dict(id="fixture-record-pending", competition_date="2025-02-01",
                         competition_name="承認待ちの記録", event="1500m", result_value=240,
                         result_unit="seconds", wind=None, official=True,
                         approval_status="approved" if getattr(self, "competition_approved", False) else "pending"),
                ]
                route.fulfill(json=rows[offset:offset + 200])
            else:
                route.fulfill(json=[])
        elif url.path in ("/rest/v1/rpc/team_poll_list_052", "/rest/v1/rpc/team_messages_list_052"):
            assert request.method == "POST"
            assert request.post_data_json["p_team"] in self.athletes
            route.fulfill(json=[])
        elif url.path == "/rest/v1/training_targets" and "training_menus.and" in parse_qs(url.query):
            query = parse_qs(url.query)
            assert self.role in ("athlete", "parent") and request.method == "GET"
            assert query["team_id"] == ["eq.fixture-team"] and query["training_menus.draft"] == ["eq.false"]
            athlete = query["athlete_id"][0].removeprefix("eq.")
            assert athlete == "a" or (athlete == "sibling" and self.linked_sibling)
            first, last = [part.split(".")[-1] for part in query["training_menus.and"][0].strip("()").split(",")]
            if first <= "2026-12-13" < last and not self.calendar_menu_failed:
                self.calendar_menu_failed = True
                route.fulfill(status=503, json={"message": "fixture menu outage"})
                return
            items = []
            def add(id,detail,draft=False,linked=athlete,team="fixture-team"):
                items.append(dict(team_id="fixture-team",athlete_id=linked,training_menus=dict(
                    id=id,team_id=team,training_date="2026-12-13",detail=detail,notes=None,draft=draft)))
            if first <= "2026-12-13" < last:
                if athlete == "a":
                    add("one","架空の公開メニュー\nジョグ30分")
                    add("two","同じ日の別メニュー")
                else:
                    add("sibling-only","きょうだい専用メニュー")
                # A malformed response must still not be displayed.
                add("draft","表示してはいけない下書き",draft=True)
                add("wrong-child","表示してはいけない他の選手",linked="different")
                add("wrong-team","表示してはいけない別チーム",team="fixture-other-team")
            route.fulfill(json=items)
        elif url.path=="/rest/v1/practice_absence_090" and "athletes(name)" in parse_qs(url.query).get("select",[""])[0]:
            assert self.role=="coach"
            route.fulfill(json=[dict(practice_date="2026-12-27",athlete_id="weekly",athletes=dict(name="曜日選手"),reason="学校行事")] if parse_qs(url.query).get("team_id")==["eq.fixture-team"] else [])
        elif url.path in {
            "/rest/v1/practice_week_090", "/rest/v1/practice_absence_090",
            "/rest/v1/athlete_schedule_entries", "/rest/v1/athlete_goals",
            "/rest/v1/training_categories",
            "/rest/v1/training_team_settings",

            "/rest/v1/team_events",

            "/rest/v1/event_attendance",
            "/rest/v1/makeup_requests",
            "/rest/v1/team_notes_052",
            "/rest/v1/training_log_corrections",
            "/rest/v1/training_ranking_preferences",
            "/rest/v1/training_targets",
        }:
            assert request.method == "GET"
            route.fulfill(json=[])
        elif url.path == "/rest/v1/training_metric_definitions":
            route.fulfill(json=[dict(id="duration",label="練習時間",unit="分",active=True)] if self.diary_rows else [])
        elif url.path == "/rest/v1/training_logs":
            filters = parse_qs(url.query)
            assert request.method == "GET"
            if self.role == "coach":
                assert filters.get("select")==["id,athlete_id,log_date,detail,session_kind"]
                assert filters["athlete_id"][0].startswith("eq.") and filters["team_id"][0].startswith("eq.")
                route.fulfill(json=[]);return
            assert filters["team_id"] == ["eq.fixture-team"] and self.role in ("athlete","parent")
            if filters.get("select",[""])[0].startswith("id,athlete_id,log_date,detail,session_kind"):
                if filters["athlete_id"]==["eq.sibling"]:
                    route.fulfill(json=[dict(id="sibling-diary",athlete_id="sibling",log_date="2026-12-10",detail="きょうだい専用の日誌")])
                else:
                    route.fulfill(json=[dict(r,athlete_id="a") for r in self.diary_rows])
                return
            if filters["athlete_id"] == ["eq.sibling"] and self.role == "parent" and self.linked_sibling:
                route.fulfill(json=[dict(id="sibling-diary",team_id="fixture-team",athlete_id="sibling",log_date="2026-12-10",detail="きょうだい専用の日誌",distance_km=0)])
                return
            assert filters["athlete_id"] == ["eq.a"]
            if self.diary_read_failure:
                self.diary_read_failure = False
                route.fulfill(status=503,json={"message":"diary read fixture failure"})
                return
            route.fulfill(json=[dict(r,team_id="fixture-team",athlete_id="a") for r in self.diary_rows])
        elif url.path == "/rest/v1/rpc/read_health_040":
            route.fulfill(json=[])
        elif url.path in {"/rest/v1/rpc/get_training_metric_totals","/rest/v1/rpc/get_training_metric_series"}:
            assert request.method == "POST"
            route.fulfill(json=[])
        elif url.path == "/rest/v1/rpc/save_training_session_039":
            assert self.role == "athlete" and request.method == "POST"
            payload = request.post_data_json
            assert payload["p_athlete_id"] == "a" and payload["p_team_id"] == "fixture-team"
            self.diary_requests.append(payload)
            if len(self.diary_requests) == 1:
                route.fulfill(status=204)
                return
            if payload["p_edit"]:
                route.fulfill(json="wrong-id")
                return
            self.diary_rows.append({
                "id": payload["p_request_id"], "log_date": payload["p_log_date"],
                "detail": payload["p_detail"], "intensity": 6, "condition": None,
                "distance_km": 4.2, "duration_minutes": 25,
                "training_metric_values": [],
            })
            route.fulfill(json=payload["p_request_id"])
        elif url.path == "/rest/v1/training_menus":
            self.training_menus(route, parse_qs(url.query))
        else:
            raise AssertionError(f"Unexpected mock endpoint: {url.path}")

    def training_menus(self, route, query):
        request = route.request
        if request.method == "POST":
            payload = request.post_data_json
            assert isinstance(payload, list)
            assert all(row["team_id"] == "fixture-team" and row["draft"] for row in payload)
            saved = []
            for row in payload:
                stored = dict(row, id=f"new-{len(self.rows)}")
                self.rows.append(stored)
                saved.append({"id": stored["id"]})
            route.fulfill(json=saved)
            return

        if self.home_menu_failed and query.get("select") == ["training_date,detail,notes,team_id"]:
            route.fulfill(status=503, json={"message": "fictional outage"})
            return
        if "team_id" not in query:
            assert request.method == "GET" and query["draft"] == ["eq.false"]
            route.fulfill(json=[
                dict(row, team_id="fixture-team") for row in self.rows if not row["draft"]
            ])
            return
        if query["team_id"] == ["eq.fixture-other-team"]:
            assert request.method == "GET"
            route.fulfill(json=[])
            return
        assert query["team_id"] == ["eq.fixture-team"]
        if "id" in query:
            row_id = query["id"][0].removeprefix("eq.")
            row = next(item for item in self.rows if item["id"] == row_id)
            if row_id=="month-end" and request.method=="PATCH":
                assert query["draft"]==["eq.false"] and query["detail"]==["eq."+row["detail"]]
                row.update(request.post_data_json)
                route.fulfill(json=[{"id":row_id}])
                return
            assert query["draft"] == ["eq.true"]
            if request.method == "GET":
                response = dict(row, notes="他のコーチが更新") if row_id == self.conflict_id else row
                route.fulfill(json=[response])
            else:
                assert request.method == "PATCH" and row["draft"]
                self.patches.append(row_id)
                row.update(request.post_data_json)
                route.fulfill(json=[{"id": row_id}])
            return

        assert request.method == "GET"
        if "and" in query:
            route.fulfill(json=[dict(id="calendar",training_date="2026-12-09",detail="種別：ジョグ\nジョグ20分",notes=None)])
            return
        first, end = query["training_date"]
        offset = int(query.get("offset", ["0"])[0])
        limit = int(query.get("limit", ["1000"])[0])
        assert first.startswith("gte.") and end.startswith("lt.")
        matching = [
            row for row in self.rows
            if first.removeprefix("gte.") <= row["training_date"] < end.removeprefix("lt.")
        ]
        matching.sort(key=lambda item: (item["training_date"], item["id"]))
        route.fulfill(json=matching[offset:offset + limit])


def login(page):
    page.locator("#email20").fill("test@example.invalid")
    page.locator("#password20").fill("fixture-password")
    page.locator("#login20 button[type=submit]").click()
    expect(page.locator("#account20")).to_be_visible()


def check_login_design(page):
    logo = page.get_by_role("img", name="SAKURA ONE", exact=True)
    expect(logo).to_be_visible()
    assert logo.evaluate("image => image.naturalWidth === 1536 && image.naturalHeight === 1024")
    expect(logo).to_have_attribute("src", "./sakura-one-logo-transparent.png")
    assert logo.evaluate("""image => {
      const canvas = document.createElement('canvas');
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(image, 0, 0);
      return ctx.getImageData(0, 0, 1, 1).data[3] === 0 &&
        ctx.getImageData(650, 250, 1, 1).data[3] === 255;
    }""")
    for width in (320, 375, 412):
        page.set_viewport_size({"width": width, "height": 850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.get_by_role("heading", name="ログイン", exact=True)).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    if os.environ.get("SAKURA_TEST_LOGIN_SCREENSHOT"):
        page.screenshot(path=os.environ["SAKURA_TEST_LOGIN_SCREENSHOT"], full_page=True)
    password = page.locator("#password20")
    password.fill("fixture-password")
    toggle = page.locator("#passwordToggle31")
    toggle.click()
    expect(password).to_have_attribute("type", "text")
    expect(toggle).to_have_attribute("aria-pressed", "true")
    expect(password).to_have_value("fixture-password")
    toggle.click()
    expect(password).to_have_attribute("type", "password")

    page.locator("#signup23 summary").click()
    page.locator("#registerEmail23").fill("new@example.invalid")
    page.locator("#registerPassword23").fill("fixture-password")
    page.locator("#register23 button[type=submit]").click()
    expect(page.locator("#registerStatus23")).to_contain_text("確認メール")
    expect(page.locator("#email20")).to_have_value("new@example.invalid")
    toggle.click()
    page.locator("#demo20").click()
    expect(page.locator("#cloud20")).to_be_hidden()
    page.locator("#back20").click()
    expect(page.locator("#cloud20")).to_be_visible()
    expect(password).to_have_attribute("type", "password")
    expect(password).to_have_value("")


def check_signup_invite(page, api):
    details = page.locator("#signup23")
    if not details.evaluate("node => node.open"):
        details.locator("summary").click()
    page.locator("#registerEmail23").fill("new@example.invalid")
    page.locator("#registerPassword23").fill("fixture-password")
    page.locator("#registerInvite34").fill("invalid")
    page.locator("#register23 button[type=submit]").click()
    expect(page.locator("#registerStatus23")).to_contain_text("形式を確認")
    assert api.signups == 1

    page.locator("#registerInvite34").fill(INVITE_CODE)
    page.locator("#register23 button[type=submit]").click()
    expect(page.locator("#registerStatus23")).to_contain_text("このタブでログイン")
    expect(page.locator("#registerInvite34")).to_have_value("")
    expect(page.locator("#email20")).to_have_value("new@example.invalid")
    page.locator("#password20").fill("fixture-password")
    page.locator("#login20 button[type=submit]").click()
    expect(page.locator("#code22")).to_have_value(INVITE_CODE)
    assert api.accept_calls == 0

    page.locator("#join22 button").click()
    expect(page.locator("#joinStatus22")).to_contain_text("参加を確認できませんでした")
    expect(page.locator("#code22")).to_have_value(INVITE_CODE)
    api.accept_denied = False
    page.locator("#join22 button").click()
    expect(page.locator("#joinStatus22")).to_contain_text("チームに参加しました")
    expect(page.locator("#code22")).to_have_value("")
    assert api.accept_calls == 2
    page.locator("#logout20").click()
    expect(page.locator("#login20")).to_be_visible()


def check_athlete_filters(page):
    cards = page.locator("#list21 > section > div > .item:visible")
    expect(cards).to_have_count(3)
    page.locator("#athleteNameFilter30").fill("架空a")
    expect(cards).to_have_count(1)
    expect(cards.first).to_contain_text("架空 Ａ")
    page.locator("#athleteFilterReset30").click()
    page.locator("#athleteFilterDetails30 summary").click()
    page.locator("#athleteOptions30").get_by_label("中2").check()
    page.locator("#athleteOptions30").get_by_label("在籍", exact=True).check()
    expect(cards).to_have_count(1)
    expect(cards.first).to_contain_text("架空C")
    page.locator("#athleteOptions30").get_by_label("休会").check()
    expect(cards).to_have_count(2)
    page.locator("#athleteOptions30").get_by_label("短距離").check()
    expect(cards).to_have_count(1)
    page.locator("#refresh21").click()
    expect(cards).to_have_count(1)
    expect(page.locator("#athleteCount30")).to_contain_text("取得した選手 3名")
    page.locator("#team21").select_option("fixture-other-team")
    expect(cards).to_have_count(1)
    expect(cards.first).to_contain_text("別チーム選手")
    expect(page.locator("#athleteFilterReset30")).to_be_hidden()
    page.locator("#team21").select_option("fixture-team")
    expect(cards).to_have_count(3)


def check_large_roster(page, api):
    api.large_roster = True
    refresh = page.locator("#refresh21")
    status = page.locator("#message21")
    listing = page.locator("#list21")
    count = page.locator("#athleteCount30")
    refresh.click()
    expect(status).to_contain_text("選手一覧をすべて取得できませんでした")
    expect(listing).to_be_empty()
    expect(page.locator("#athleteFilters30")).to_be_hidden()
    refresh.click()
    expect(count).to_have_text("1003名を表示（取得した選手 1003名）")
    expect(listing.get_by_role("heading", name="卒業生（1名）")).to_be_visible()
    expect(listing.get_by_role("heading", name="退会者（1名）")).to_be_visible()
    page.locator("#athleteNameFilter30").fill("架空選手1003")
    expect(count).to_have_text("1名を表示（取得した選手 1003名）")
    graduate = listing.locator("button:visible").and_(listing.get_by_role("button", name="編集", exact=True))
    expect(graduate).to_have_count(1)
    graduate.click()
    expect(page.locator("#name21")).to_have_value("架空選手1003")
    assert api.roster_offsets == list(range(0, 1001, 200)) * 2
    api.large_roster = False
    page.locator("#team21").select_option("fixture-other-team")
    expect(listing).to_contain_text("別チーム選手")
    expect(listing).not_to_contain_text("架空選手1003")
    page.locator("#team21").select_option("fixture-team")
    expect(count).to_have_text("3名を表示（取得した選手 3名）")


def check_large_competition_picker(page, api):
    api.competition_picker = True
    page.locator("#recordsTab49").click()
    panel = page.locator("#competition56")
    select = panel.locator("#competitionAthlete56")
    panel.locator("summary").click()
    expect(panel.get_by_text("選手一覧をすべて取得できませんでした。")).to_be_visible()
    expect(select).to_be_disabled()
    expect(select.locator("option")).to_have_count(0)
    panel.get_by_role("button", name="選手一覧を再取得").click()
    expect(select.locator("option")).to_have_count(1004)
    select.select_option(label="架空選手1003")
    expect(panel.get_by_role("button", name="競技記録を読み直す")).to_be_visible()
    expect(panel.get_by_text("最近の架空記録", exact=False)).to_have_count(0)
    expect(panel.locator("#competitionPB56")).to_be_empty()
    panel.get_by_role("button", name="競技記録を読み直す").click()
    expect(panel.get_by_text("最近の架空記録", exact=True)).to_be_visible()
    expect(panel.locator("#competitionPB56")).to_contain_text("4:30.00")
    expect(panel.get_by_text("PB候補：4:30.00", exact=True)).to_be_visible()
    expect(panel.get_by_text("全1,003件のうち50件を表示", exact=True)).to_be_visible()
    more = panel.get_by_role("button", name="さらに50件を表示")
    for _ in range(20):
        more.click()
    expect(panel.get_by_text("全1,003件のうち1,003件を表示", exact=True)).to_be_visible()
    expect(panel.get_by_text("過去の架空自己ベスト", exact=True)).to_be_visible()
    expect(more).to_be_hidden()
    target = panel.locator(".item").filter(has_text="承認待ちの記録")
    target.get_by_role("button", name="承認", exact=True).click()
    retry = panel.get_by_role("button", name="競技記録を読み直す")
    expect(panel.get_by_text("最新の状態：承認済。 競技記録をすべて取得できませんでした。")).to_be_visible()
    expect(retry).to_be_focused()
    expect(panel.locator("#competitionPB56")).to_be_empty()
    retry.click()
    expect(panel.get_by_text("全1,003件のうち1,003件を表示", exact=True)).to_be_visible()
    expect(target).to_contain_text("承認済")
    expect(target).to_be_focused()
    expect(panel.locator("#competitionPB56")).to_contain_text("4:00.00")
    assert api.competition_history_offsets == list(range(0, 1001, 200)) * 4
    select.select_option(label="架空選手1002")
    expect(panel.get_by_text("競技記録はありません。")).to_be_visible()
    expect(target).to_have_count(0)
    select.select_option(label="架空選手1003")
    expect(panel.get_by_text("全1,003件のうち50件を表示", exact=True)).to_be_visible()
    expect(target).to_have_count(0)
    page.locator("#team21").select_option("fixture-other-team")
    expect(select.locator("option")).to_have_count(2)
    expect(select).to_have_value("")
    expect(panel.get_by_text("過去の架空自己ベスト", exact=False)).to_have_count(0)
    assert api.competition_offsets == [("fixture-team", i) for i in range(0, 1001, 200)] * 2 + [("fixture-other-team", 0)]
    panel.locator("summary").click()
    expect(select.locator("option")).to_have_count(0)
    api.competition_picker = False
    page.locator("#team21").select_option("fixture-team")
    page.locator("#adminTab51").click()


def check_invites(page, api):
    invite = page.get_by_label("選手用招待コード（7日間・1回限り）")
    card = page.locator("#list21 .rosterCard158, #list21 > section > div > .item").filter(has_text="架空 Ａ")
    issue = card.get_by_role("button", name="選手用招待を発行" if page.locator("#inviteCard197Style").count() else "選手用招待コード", exact=True)
    def open_tools():
        expect(card).to_be_visible(timeout=10000)
        tools=card.locator("details.rosterTools158")
        if tools.count() and tools.get_attribute("open") is None:tools.locator(":scope>summary").click()
    open_tools()
    issue.click()
    expect(invite).to_have_value(INVITE_CODE)
    page.locator("#refresh21").click()
    expect(invite).to_have_value(INVITE_CODE)
    page.locator("#team21").select_option("fixture-other-team")
    expect(page.locator("#list21")).to_contain_text("別チーム選手")
    expect(invite).to_have_count(0)
    page.locator("#team21").select_option("fixture-team")
    expect(invite).to_have_value(INVITE_CODE)
    open_tools()
    page.get_by_role("button", name="招待を取消").click()
    expect(page.get_by_text("招待を取り消せませんでした。", exact=False)).to_be_visible()
    # 取消の結果が未確認の間は、再読み込みしてもコードを再表示しない（取り違えを防ぐ安全側の挙動）。
    expect(invite).to_have_count(0)
    page.locator("#refresh21").click()
    expect(invite).to_have_count(0)
    api.revoke_denied = False
    open_tools()
    page.get_by_role("button", name="招待を取消").click()
    expect(page.get_by_text("招待コードを取り消しました。", exact=True)).to_be_visible()
    expect(invite).to_have_count(0)
    issue.click()
    expect(invite).to_have_value(INVITE_CODE)
    assert page.evaluate(
        """code => ![localStorage, sessionStorage].some(storage =>
          Object.values(storage).some(value => String(value).includes(code)))""",
        INVITE_CODE,
    )


def check_site_days(page,api):
    api.weekdays={}
    page.locator("#scheduleTab49").click()
    cal=page.locator("#seasonSchedule037")
    cal.get_by_role("button",name="拠点ごとの練習曜日を設定").click()
    for site,days in [("世田谷",["火曜","金曜"]),("横浜",["木曜"])]:
        line=page.locator("#locationRows58 .item").filter(has_text=site)
        for day in days:
            line.get_by_label(day).check()
        line.get_by_role("button",name="練習曜日を保存").click()
        expect(line).to_contain_text("保存しました。"+site)
    assert api.weekdays=={"世田谷":36,"横浜":16}
    page.locator("#scheduleTab49").click()
    cal.get_by_label("予定の絞り込み").select_option("site:世田谷")
    expect(cal.locator('[data-log-date="2026-12-01"] .siteDay105')).to_be_visible()
    expect(cal.locator('[data-log-date="2026-12-03"] .siteDay105')).to_have_count(0)
    cal.get_by_label("予定の絞り込み").select_option("site:横浜")
    expect(cal.locator('[data-log-date="2026-12-03"] .siteDay105')).to_be_visible()
    page.locator("#logout20").click()
    api.role="athlete"
    login(page)
    page.locator("#scheduleTab49").click()
    cal.locator(".week90 summary").click()
    cal.get_by_label("通い方（必須）").select_option("weekly")
    expect(cal.get_by_label("木曜",exact=True)).to_be_disabled()
    expect(cal.get_by_label("金曜",exact=True)).to_be_enabled()
    page.locator("#logout20").click()
    api.role="coach"
    api.weekdays={}
    login(page)


def check_holiday(page,api):
    cal=page.locator("#seasonSchedule037")
    shortcut=cal.get_by_role("button",name="練習なしを一括登録")
    form=cal.locator(".schedule-editor037")
    shortcut.click()
    form.get_by_label("休みの名称").select_option("お盆休み")
    form.get_by_label("登録済み拠点").select_option("世田谷")
    form.locator("[name=start]").fill("2026-08-13")
    form.locator("[name=end]").fill("2026-08-12")
    save=form.get_by_role("button",name="休みをカレンダーに掲載")
    save.click()
    expect(form).to_contain_text("確認してください")
    form.locator("[name=end]").fill("2026-08-16")
    save.click()
    expect(cal.locator(".break100")).to_contain_text("世田谷 ／ お盆休み")
    expect(cal.locator("[data-break]")).to_have_count(4)
    expect(page.locator("#menuList23 .daily-break")).to_have_count(4)
    expect(page.locator("#training-day-2026-08-13")).to_contain_text("お盆休み")
    expect(cal.locator(".off102")).to_have_text("休み")
    assert cal.locator(".menu-key98").evaluate("k=>new Set(['[data-kind=jog]','[data-kind=rest]','.off102'].map(s=>getComputedStyle(k.querySelector(s),'::before').color)).size===3")
    shortcut.click()
    form.locator("[name=end]").fill("2026-08-16")
    save.click()
    expect(form).to_contain_text("すでに登録")
    form.get_by_role("button",name="閉じる").click()
    cal.get_by_label("予定の絞り込み").select_option("site:横浜")
    expect(cal.locator("[data-break]")).to_have_count(0)
    cal.get_by_label("予定の絞り込み").select_option("all")
    api.holidays=[]
    cal.get_by_role("button",name="今日へ",exact=True).click()


def check_views(page):
    expect(page.locator("#seasonSchedule037")).to_have_attribute("open","")
    expect(page.locator("#planner26")).to_be_hidden()
    page.locator("#seasonSchedule037 .coach-links98").get_by_role("button",name="練習メニュー管理",exact=True).click()
    page.locator("#plannerListToggle99").click()
    expect(page.locator("#plannerPeriod26")).to_have_text("2026年12月")
    expect(page.locator(".planner-day")).to_have_count(31)
    expect(page.locator(".planner-date").first).to_have_attribute("datetime", "2026-12-01")
    expect(page.locator(".planner-menu p").first).to_have_text(LONG_MENU)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    page.locator("#planner26").get_by_role("button", name="翌月").click()
    expect(page.locator("#plannerPeriod26")).to_have_text("2027年1月")
    expect(page.locator("#menuStatus23")).to_contain_text("ありません")
    page.locator("#planner26").get_by_role("button", name="前月").click()
    expect(page.locator(".planner-menu p").first).to_have_text(LONG_MENU)
    page.get_by_role("button", name="週間一覧").click()
    expect(page.locator(".planner-day")).to_have_count(7)
    expect(page.locator("#plannerGrid26")).to_have_count(0)
    expect(page.locator("#account20 .diary-brand036:visible")).to_have_count(0)
    expect(page.locator("#seasonSchedule037 .schedule-grid037")).to_be_visible()
    expect(page.locator("#planner26 [data-view]")).to_have_count(2)
    page.get_by_role("button", name="月間一覧").click()
    expect(page.locator('#seasonSchedule037 .schedule-grid037 button[aria-label^="2026-12-18"] i[data-kind=rest]')).to_have_count(1)
    published=page.locator("#training-day-2026-12-31 .planner-menu")
    published.locator("summary").click()
    published.get_by_label("練習種別").select_option("quality")
    published.get_by_role("button",name="種別を更新").click()
    expect(page.locator('#seasonSchedule037 .schedule-grid037 button[aria-label^="2026-12-31"] i[data-kind=quality]')).to_have_count(1)
    expect(published.locator("p").first).to_have_text("休み")
    expect(page.locator("#account20 .schedule-grid037:visible")).to_have_count(1)
    expect(page.locator('#seasonSchedule037 .schedule-grid037 button[aria-label^="2026-12-18"]')).to_have_attribute("data-scheduled","true")
    expect(page.locator("#seasonSchedule037 .schedule-grid037 button[aria-current=date]")).to_have_text("11")
    expect(page.locator(".planner-day[aria-current=date]")).to_have_id("training-day-2026-12-11")
    page.locator("#plannerNext26").click()
    expect(page.locator("#seasonSchedule037 .schedule-grid037 button[aria-current=date]")).to_have_count(0)
    page.locator("#plannerToday58").click()
    expect(page.locator("#seasonSchedule037 .schedule-grid037 button[aria-current=date]")).to_have_text("11")
    expect(page.locator(".planner-menu p").first).to_have_text(LONG_MENU)

    calendar=page.locator("#seasonSchedule037")
    page.locator("#calendarBack98").click()
    calendar.locator("[data-log-date='2026-12-18']").click()
    calendar.get_by_role("button",name="この日の練習メニューへ").click()
    expect(page.locator("#training-day-2026-12-18")).to_be_focused()
    page.locator("#calendarBack98").click()
    calendar.get_by_role("button",name="翌月",exact=True).click()
    expect(page.locator("#plannerPeriod26")).to_have_text("2027年1月")
    calendar.get_by_role("button",name="前月",exact=True).click()
    expect(page.locator("#plannerPeriod26")).to_have_text("2026年12月")
    page.locator("#seasonSchedule037 .coach-links98").get_by_role("button",name="練習メニュー管理",exact=True).click()
    page.locator("#plannerListToggle99").click()
    page.locator("#plannerJump28 summary").click()
    page.locator("#plannerJumpMonth28").fill("2030-03")
    page.locator("#plannerJumpForm28 button[type=submit]").click()
    expect(page.locator("#plannerPeriod26")).to_have_text("2030年3月")
    page.locator("#plannerJump28 summary").click()
    page.locator("#plannerCurrent28").click()
    expect(page.locator("#plannerPeriod26")).to_have_text("2026年12月")
    page.get_by_role("button", name="月間一覧").click()


def check_copy_and_bulk_edit(page, api):
    day = page.locator("#training-day-" + TRAINING_DAY)
    day.get_by_role("button", name="編集").click()
    page.locator("#menuDetail24").fill("400m×3本")
    page.locator("#menuKind29").select_option("jog")
    page.locator("#menuForm24 button[type=submit]").click()
    expect(day.locator(".planner-kind")).to_have_text("ジョグ")
    assert api.rows[0]["detail"] == "種別：ジョグ\n400m×3本"

    page.locator("#plannerBulk26 summary").click()
    page.locator("#plannerCopyMonth28").fill("2027-02")
    page.locator("#plannerCopy26").click()
    expect(page.locator("#plannerBulkStatus26")).to_contain_text("1件は対象外")
    expect(page.locator("#plannerPaste26")).to_have_value('2027-02-05\t"種別：ジョグ\n400m×3本"\t"備考"')
    page.locator("#plannerPaste26").fill("2027/02/30\t休み")
    page.locator("#plannerCheck26").click()
    expect(page.locator("#plannerBulkStatus26")).to_contain_text("無効")
    page.locator("#plannerPaste26").fill(
        f'日付\t練習内容\t備考\n{TRAINING_DAY}\t"種別：大会\n1500m"\t"メモ ""確認"""\n'
        f"{TRAINING_DAY}\t休み"
    )
    page.locator("#plannerCheck26").click()
    expect(page.locator("#plannerPreview26 li")).to_have_count(2)
    page.locator("#plannerSave26").click()
    expect(page.locator("#plannerBulkStatus26")).to_contain_text("2件の下書きを保存")
    expect(day.locator(".planner-menu")).to_have_count(3)
    assert api.rows[2]["notes"] == 'メモ "確認"'

    page.locator("#plannerEdit27 summary").click()
    page.locator("#plannerEditLoad27").click()
    edits = page.locator(".planner-edit-row")
    expect(edits).to_have_count(3)
    edits.nth(0).get_by_label("練習内容").fill("45分間ジョグ")
    edits.nth(1).get_by_label("備考").fill("入力した備考")
    edits.nth(2).get_by_label("練習内容").fill("未送信の練習")
    api.conflict_id = "new-2"
    page.locator("#plannerEditForm27 button[type=submit]").click()
    expect(page.locator("#plannerEditStatus27")).to_contain_text("残り1件は未送信")
    expect(edits.nth(2).get_by_label("練習内容")).to_have_value("未送信の練習")
    assert api.patches == ["initial", "initial"]
    assert api.rows[0]["detail"] == "種別：ジョグ\n45分間ジョグ"


def check_member_attendance_dates(page, api, expect_menu_retry=False):
    api.makeup_saved = False
    api.makeup_submissions.clear()
    api.makeup_removed_absence = False
    # Dec 10 in UTC, but already Dec 11 in Japan.
    page.clock.set_fixed_time(datetime(2026, 12, 10, 15, 5, tzinfo=timezone.utc))
    page.locator("#scheduleTab49").click()
    panel = page.locator("#member22 details").filter(
        has=page.get_by_text("架空 Ａ：練習メニュー・出欠", exact=True))
    panel.locator("summary").click()
    camp = panel.locator("form").filter(has_text="開催中の架空合宿")
    expect(camp).to_contain_text("2026-12-09〜2026-12-11")
    expect(camp.get_by_role("button", name="出欠を保存")).to_be_enabled()
    expect(panel.get_by_text("400m × 5本",exact=False)).to_be_visible()
    expect(panel.get_by_text("飲み物",exact=False)).to_have_count(0)
    expect(panel.get_by_text("今日の架空練習", exact=False)).to_be_visible()
    expect(panel.get_by_text("明日の架空大会", exact=False)).to_be_visible()
    expect(panel.get_by_text("終了済みの架空合宿", exact=False)).to_have_count(0)
    expect(panel.get_by_text("中止の架空大会", exact=False)).to_have_count(0)
    expect(panel.get_by_role("button",name="月間一覧")).to_have_attribute("aria-pressed","true")
    date = panel.get_by_label("表示する日付")
    if expect_menu_retry:
        retry = panel.get_by_role("button", name="練習メニューを再取得")
        expect(retry).to_be_visible()
        expect(camp).to_be_visible()
        retry.click()
    panel.get_by_role("button",name="週間一覧").click()
    expect(panel.get_by_text("2026-12-07 の週（回答できる予定）")).to_be_visible()
    expect(panel.get_by_text("今日の架空練習", exact=False)).to_be_visible()
    calendar = panel.get_by_role("group", name="出欠カレンダー")
    expect(calendar.get_by_role("button")).to_have_count(7)
    today = calendar.get_by_role("button", name="2026年12月11日 金曜日、出欠対象2件")
    expect(today).to_have_attribute("aria-current", "date")
    today.click()
    expect(today).to_be_focused()
    expect(today).to_have_attribute("aria-pressed", "true")
    expect(camp).to_be_visible()
    expect(panel.get_by_text("明日の架空大会", exact=False)).to_be_hidden()
    calendar.get_by_role("button", name="2026年12月7日 月曜日、出欠対象0件").click()
    expect(panel.get_by_text("この日に出欠対象の予定はありません。")).to_be_visible()
    panel.get_by_role("button", name="期間内をすべて表示").click()
    expect(panel.get_by_text("明日の架空大会", exact=False)).to_be_visible()
    panel.get_by_role("button", name="次の週", exact=True).click()
    expect(panel.get_by_text("2026-12-14 の週（回答できる予定）")).to_be_visible()
    panel.get_by_role("button", name="前の週", exact=True).click()
    menu_day = calendar.get_by_role("button", name="2026年12月13日 日曜日、出欠対象0件、練習メニュー2件")
    retry = panel.get_by_role("button", name="練習メニューを再取得")
    if retry.is_visible():
        expect(camp).to_be_visible()
        retry.click()
    expect(menu_day).to_be_visible()
    menu_day.click()
    expect(panel.get_by_text("架空の公開メニュー", exact=False).first).to_be_visible()
    expect(panel.get_by_text("2026年12月13日 ／ 同じ日の別メニュー", exact=True)).to_be_visible()
    expect(panel.get_by_text("表示してはいけない", exact=False)).to_have_count(0)
    expect(panel.get_by_role("button", name="出欠を保存")).to_have_count(0)
    if expect_menu_retry:
        panel.get_by_role("button",name="このメニューで日誌を書く").first.click()
        entry=page.locator(".family-diary-v1")
        expect(entry.get_by_label("練習日",exact=True)).to_have_value("2026-12-13")
        expect(entry.get_by_label("練習内容")).to_have_value("架空の公開メニュー\nジョグ30分")
        expect(entry.get_by_label("練習時間（分）")).to_be_hidden()
        expect(entry.locator(".diary-weather036 button")).to_have_count(4)
        entry.get_by_label("実際の練習拠点").select_option(label="合宿")
        entry.locator(":scope > summary").click()
        page.locator("#scheduleTab49").click()
    date.fill("2026-12-21")
    expect(panel.get_by_text("選んだ期間・拠点に出欠対象の予定はありません。")).to_be_visible()
    panel.get_by_role("button",name="月間一覧").click()
    expect(panel.get_by_text("2026年12月（回答できる予定）")).to_be_visible()
    expect(panel.get_by_text("今日の架空練習", exact=False)).to_be_visible()
    expect(calendar.get_by_role("button")).to_have_count(31)
    panel.get_by_role("button", name="次の月", exact=True).click()
    expect(panel.get_by_text("2027年1月（回答できる予定）")).to_be_visible()
    panel.get_by_role("button", name="前の月", exact=True).click()
    panel.get_by_role("button", name="今日", exact=True).click()
    expect(today).to_have_attribute("aria-pressed", "true")
    expect(camp).to_be_visible()
    assert panel.evaluate("el=>el.scrollWidth<=el.clientWidth")
    panel.get_by_role("button", name="振替の申請・確認へ").click()
    makeup = page.locator("#member22 summary").filter(has_text="架空 Ａ：振替申請")
    expect(makeup).to_be_focused()
    expect(makeup.locator("..")).to_have_attribute("open", "")

    practice=panel.locator("form").filter(has_text="今日の架空練習")
    practice.get_by_label("出欠",exact=True).select_option("absent")
    practice.get_by_label("欠席理由",exact=True).select_option("学校行事")
    direct = practice.get_by_role("button", name="この欠席から振替申請")
    expect(direct).to_be_hidden()
    practice.get_by_role("button",name="出欠を保存").click()
    expect(practice).to_contain_text("保存しました。")
    expect(direct).to_be_visible()
    expect(camp.get_by_role("button", name="この欠席から振替申請")).to_have_count(0)
    api.makeup_failure = True
    direct.click()
    expect(makeup).to_be_focused()
    form = makeup.locator("..")
    form.get_by_role("button", name="振替の情報を再取得").click()
    source = form.get_by_label("欠席した予定")
    target = form.get_by_label("振替希望日")
    send = form.get_by_role("button", name="振替を申請", exact=True)
    expect(source).to_have_value("practice")
    expect(target).to_have_value("")
    assert target.locator("option").evaluate_all("options=>options.map(el=>el.value)") == ["", "target"]
    assert source.locator("option").evaluate_all("options=>options.map(el=>el.value)") == ["", "practice"]
    expect(send).to_be_disabled()
    assert not api.makeup_submissions
    api.makeup_removed_absence = True
    direct.click()
    expect(form).to_contain_text("振替元に指定できません")
    expect(source).to_have_value("")
    expect(send).to_be_disabled()
    api.makeup_removed_absence = False
    direct.click()
    expect(source).to_have_value("practice")
    target.select_option("target")
    send.click()
    expect(form).to_contain_text("申請しました。")
    assert len(api.makeup_submissions) == 1
    direct.click()
    expect(form).to_contain_text("承認待ち")
    expect(source).to_have_value("")
    expect(send).to_be_disabled()
    assert len(api.makeup_submissions) == 1
    page.clock.set_fixed_time(TEST_TIME)


def check_diary_roles(page, api):
    api.role = "athlete"
    login(page)
    expect(page.locator("#homeTab45")).to_have_attribute("aria-pressed", "true")
    quick = page.locator("#familyQuickV1")
    expect(quick).to_be_visible()
    assert quick.locator("button").evaluate_all("buttons=>buttons.length===5 && buttons.every(b=>b.offsetHeight>=58 && parseFloat(getComputedStyle(b).fontSize)>=16)")
    quick.get_by_role("button", name="練習日誌").click()
    expect(page.locator("#member22 .family-diary-v1").first).to_have_attribute("open","")
    expect(page.locator("#development038")).to_be_hidden()
    page.locator("#member22 .family-diary-v1 > summary").first.click()
    expect(page.locator("#recordsTab49")).to_have_attribute("aria-pressed", "true")
    expect(quick).to_be_hidden()
    page.locator("#homeTab45").click()
    quick.get_by_role("button", name="練習・大会の出欠").click()
    expect(page.locator("#scheduleTab49")).to_be_focused()
    cal=page.locator("#seasonSchedule037")
    expect(cal).to_have_attribute("open","")
    expect(cal.get_by_label("予定の絞り込み")).to_have_value("site:世田谷")
    week=cal.locator(".week90")
    week.locator("summary").click()
    week.get_by_label("通い方（必須）").select_option("free")
    for label in ("月曜","金曜"):
        week.get_by_text(label,exact=True).click()
        expect(week.get_by_label(label,exact=True)).to_be_checked()
    assert week.locator("fieldset label").evaluate_all("ls=>ls.length===7 && ls.every(l=>l.offsetHeight>=44 && l.firstChild.getBoundingClientRect().right<l.lastChild.getBoundingClientRect().left && l.scrollWidth<=l.clientWidth)")
    week.get_by_label("通い方（必須）").select_option("weekly")
    for label in ("月曜","金曜"):
        week.get_by_text(label,exact=True).click()
    expect(week.get_by_label("月曜",exact=True)).not_to_be_checked()
    expect(week.get_by_label("金曜",exact=True)).to_be_checked()
    week.locator("summary").click()
    upcoming=cal.locator(".upcoming97")
    upcoming.locator("summary").click()
    upcoming.get_by_role("button",name="明日の架空大会").click()
    expect(cal.locator(".absence90")).to_contain_text("2026年12月12日 ／ 参加予定")
    upcoming.locator("summary").click()
    upcoming.get_by_role("button",name="今日の架空練習").click()
    cal.locator('[data-log-date="2026-12-11"]').click()
    expect(cal.locator(".menu-key98 span")).to_have_text(["大会","ポイント練習","ジョグ","休養","合宿"])
    expect(cal.locator('[data-log-date="2026-12-09"] i[data-kind=jog]')).to_have_count(1)
    cal.get_by_role("button",name="出欠確認・欠席連絡").click()
    practice=cal.locator(".absence90").filter(has_text="今日の架空練習")
    practice.get_by_label("欠席理由（必須）").fill("学校行事")
    practice.get_by_role("button",name="欠席を連絡する").click()
    expect(practice).to_contain_text("欠席連絡済み：学校行事")
    practice.get_by_role("button",name="振替希望日を選ぶ").click()
    transfer=page.locator("#member22 details[open]").filter(has=page.get_by_text("架空 Ａ：振替申請",exact=True))
    expect(transfer.get_by_label("欠席した予定")).to_have_value("practice")
    transfer.get_by_label("振替希望日").select_option("target")
    expect(transfer.get_by_role("button",name="振替を申請",exact=True)).to_be_enabled()
    assert not api.makeup_submissions
    transfer.locator("summary").click()
    expect(cal.locator(".absence90").filter(has_text="架空合宿")).not_to_contain_text("学校行事")
    cal.get_by_role("button",name="2026-12-08 0件").click()
    expect(cal.get_by_label("練習内容")).to_have_value("")
    expect(cal.get_by_label("練習日",exact=True)).to_have_value("2026-12-08")
    cal.get_by_role("button",name="2026-12-09 1件").click()
    expect(cal.get_by_label("選手の表示")).to_have_count(0)
    expect(cal.get_by_label("練習内容")).to_have_value("ジョグ20分")
    expect(cal.get_by_label("練習日",exact=True)).to_have_value("2026-12-09")
    cal.get_by_role("button",name="予定に戻る").click()
    page.locator("#homeTab45").click()
    check_member_attendance_dates(page, api, expect_menu_retry=True)
    page.locator("#recordsTab49").click()
    diary = page.locator("#member22 details").filter(has_text="架空 Ａの練習日誌")
    diary.locator(":scope > summary").click()
    expect(diary.get_by_role("heading", name="練習日誌を書く")).to_be_visible()
    past=diary.get_by_role("heading", name="過去の練習日誌")
    expect(past).to_be_visible()
    diary.get_by_role("button", name="過去の日誌へ").click()
    expect(past).to_be_focused()
    diary.get_by_role("button", name="日誌を書く欄へ戻る").click()
    expect(diary.get_by_role("heading", name="練習日誌を書く")).to_be_focused()
    diary.get_by_label("練習内容").fill("架空の選手が保存した日誌")
    diary.get_by_role("button", name="日誌を保存").click()
    expect(diary).to_contain_text("保存結果を確認できませんでした")
    expect(diary.get_by_label("練習内容")).to_have_value("架空の選手が保存した日誌")
    diary.get_by_role("button", name="日誌を保存").click()
    expect(diary).to_contain_text("架空の選手が保存した日誌")
    assert api.diary_requests[0] == api.diary_requests[1]
    card=diary.locator(".family-diary-card-v1")
    expect(card.locator("time")).to_have_attribute("datetime","2026-12-13")
    assert api.diary_requests[0]["p_location_id"] is None
    assert api.diary_requests[0]["p_detail"].startswith("【練習場所：合宿】")
    assert api.diary_requests[0]["p_duration"] is None
    expect(card.get_by_text("実走距離 4.2 km")).to_be_visible()
    expect(card.get_by_text("練習時間 25分")).to_be_visible()
    expect(card.get_by_text("練習強度：6/10")).to_be_hidden()
    card.get_by_text("強度・練習環境など").click()
    expect(card.get_by_text("練習強度：6/10")).to_be_visible()
    expect(diary.get_by_label("集計期間",exact=True)).to_be_hidden()
    diary.get_by_text("練習の集計・グラフ").click()
    expect(diary.get_by_label("集計期間",exact=True)).to_be_visible()
    diary.get_by_role("button", name="編集", exact=True).click()
    editor=card.locator("form")
    expect(editor.get_by_label("実際の練習拠点")).to_have_value("place:合宿")
    expect(editor.get_by_label("練習種別（任意）").locator("option")).to_have_text(["指定なし","ポイント練習","ジョグ","休養","大会","合宿"])
    editor.get_by_label("練習時間（分）").fill("45")
    diary.locator("textarea").filter(visible=True).last.fill("変更中の架空日誌")
    diary.get_by_role("button", name="変更を保存").click()
    expect(diary).to_contain_text("変更結果を確認できませんでした")
    expect(diary.locator("textarea").last).to_have_value("変更中の架空日誌")
    assert api.diary_requests[-1]["p_duration"] == 45
    assert len(api.diary_rows) == 1
    page.locator("#homeTab45").click()
    expect(page.locator("#homeMenus45 .homeDiary93")).to_contain_text("架空の選手が保存した日誌")
    page.locator("#logout20").click()
    expect(page.locator("#login20")).to_be_visible()
    expect(page.locator("#member22")).to_be_empty()

    api.role = "parent"
    login(page)
    expect(page.locator("#homeTab45")).to_have_attribute("aria-pressed", "true")
    expect(quick.get_by_role("button", name="お子さんの練習日誌")).to_be_visible()
    expect(page.locator("#homeMenus45 .homeDiary93")).to_contain_text("架空の選手が保存した日誌")
    quick.get_by_role("button", name="チームからの連絡").click()
    expect(page.locator("#contactTab49")).to_be_focused()
    page.locator("#homeTab45").click()
    quick.get_by_role("button", name="お子さんの練習日誌").click()
    expect(page.get_by_label("表示するお子さん")).to_have_count(0)
    page.locator("#homeTab45").click()
    check_member_attendance_dates(page, api)
    page.locator("#recordsTab49").click()
    api.diary_read_failure=True
    diary.locator(":scope > summary").click()
    diary.get_by_role("button", name="日誌を再取得").click()
    expect(diary).to_contain_text("架空の選手が保存した日誌")
    expect(diary.get_by_text("実走距離 4.2 km")).to_be_visible()
    expect(diary.get_by_text("練習時間 25分")).to_be_visible()
    expect(diary.get_by_role("heading", name="過去の練習日誌")).to_be_visible()
    expect(diary.get_by_role("heading", name="練習日誌を書く")).to_have_count(0)
    expect(diary.get_by_role("button", name="日誌を保存")).to_have_count(0)
    expect(diary.get_by_role("button", name="編集")).to_have_count(0)
    page.locator("#logout20").click()
    expect(page.locator("#login20")).to_be_visible()
    api.linked_sibling = True
    login(page)
    quick.get_by_role("button", name="お子さんの練習日誌").click()
    selector = page.get_by_label("表示するお子さん")
    expect(selector).to_be_visible()
    selector.select_option("sibling")
    expect(page.locator(".family-athlete-identity-v1").first).to_contain_text("架空のとても長い")
    expect(page.get_by_text("架空 Ａの練習日誌", exact=True)).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    child_diary=page.locator("#member22 .family-diary-v1")
    child_diary.locator(":scope > summary").click()
    expect(child_diary.get_by_text("きょうだい専用の日誌")).to_be_visible()
    expect(child_diary.get_by_text("実走距離 0 km")).to_be_visible()
    expect(child_diary.get_by_text("練習時間 25分",exact=False)).to_have_count(0)
    expect(child_diary.locator(".family-diary-card-v1").get_by_text("練習時間",exact=False)).to_have_count(0)
    expect(child_diary.get_by_text("架空の選手が保存した日誌")).to_have_count(0)
    selector.select_option("a")
    expect(child_diary.get_by_text("きょうだい専用の日誌")).to_have_count(0)
    selector.select_option("sibling")
    page.locator("#scheduleTab49").click()
    expect(cal.get_by_label("予定の絞り込み")).to_have_value("affiliation")
    # The repository's ordinary project has not had its restrictive diary
    # consent policy verified. Calendar diary is fail-closed there; existing
    # parent history above still follows backend RLS. Exact beta positive
    # sharing/revocation is covered in diary_calendar_browser.py.
    cal.locator('[data-log-date="2026-12-10"]').click()
    expect(cal.locator(".logs92")).not_to_contain_text("きょうだい専用の日誌")
    expect(cal.locator(".athlete-daily-list-v1")).to_have_count(0)
    sibling_panel=page.locator("#member22 details.family-attendance-v1")
    sibling_panel.locator("summary").click()
    expect(sibling_panel.get_by_role("button",name="このメニューで日誌を書く")).to_have_count(0)
    expect(sibling_panel.get_by_text("2026年12月13日 ／ きょうだい専用メニュー",exact=True)).to_be_visible()
    expect(sibling_panel.get_by_text("架空の公開メニュー",exact=False)).to_have_count(0)
    selector.select_option("a")
    expect(cal.get_by_label("予定の絞り込み")).to_have_value("site:世田谷")
    expect(page.get_by_text("きょうだい専用メニュー",exact=False)).to_have_count(0)



def check_coach_home_attendance(page):
    page.clock.set_fixed_time(datetime(2026, 12, 10, 17, tzinfo=timezone.utc))
    page.locator("#homeTab45").click()
    home = page.locator("#homeMenus45")
    notices=page.locator("#notices48")
    expect(notices).to_contain_text("未読 1件")
    notices.locator("summary").click()
    notices.get_by_role("button",name="既読にする：架空の連絡").click()
    expect(notices.get_by_text("架空の連絡",exact=True)).to_be_visible()
    notices.get_by_role("button",name="通知を読み直す",exact=True).click()
    expect(notices.get_by_text("架空の連絡",exact=True)).to_be_visible()
    expect(notices.locator(":scope > summary")).not_to_contain_text("未読")
    expect(notices.locator("article").get_by_text("既読",exact=True)).to_be_visible()
    notices.locator("summary").click()
    expect(home.locator(".homeHead52")).to_contain_text("12/11")
    expect(home.get_by_role("heading", name="ホームの架空合宿", exact=False)).to_have_text(
        "ホームの架空合宿 ／ 横浜 ／ 2026-12-09〜2026-12-11")
    expect(home.get_by_text("200名", exact=True)).to_be_visible()
    picker=home.get_by_label("出欠を確認する日")
    expect(picker).to_have_value("2026-12-11")
    home.get_by_role("button",name="次の練習日").click()
    expect(picker).to_have_value("2026-12-12")
    home.locator(".more104 button").filter(has_text="12/27").click()
    expect(home.get_by_text("曜日選手：学校行事")).to_be_visible()
    home.locator(".weekly104 button").click()
    expect(home.get_by_text("曜日指定の欠席連絡です。参加予定人数には加算していません。",exact=True)).to_be_visible()
    expect(home.get_by_text("曜日選手：学校行事")).to_have_count(0)
    home.locator(".weekly104 button").click()
    expect(home.get_by_text("曜日選手：学校行事")).to_be_visible()
    picker.select_option("2026-12-11")
    expect(home.get_by_text("曜日選手：学校行事")).to_have_count(0)
    reason=home.get_by_text("架空選手：架空の欠席理由")
    absent=home.locator(".homeStats52 button")
    expect(absent).to_have_count(1)
    expect(absent).to_contain_text("1名")
    expect(reason).to_have_count(0)
    absent.click()
    expect(reason).to_be_visible()
    absent.click()
    expect(reason).to_have_count(0)
    absent.click()
    expect(home.get_by_role("heading", name="ホームの通常練習", exact=False)).to_be_visible()
    for excluded in ("中止済み", "終了済み", "明日"):
        expect(home.get_by_text("ホームの" + excluded, exact=False)).to_have_count(0)
    venue = home.get_by_label("出欠の拠点")
    venue.select_option(label="未使用拠点")
    expect(reason).to_have_count(0)
    expect(home.get_by_text("この拠点には今後31日間の出欠予定・欠席連絡がありません。")).to_be_visible()
    venue.select_option(label="世田谷")
    expect(home.get_by_role("heading", name="ホームの架空合宿", exact=False)).to_have_count(0)
    expect(home.get_by_role("heading", name="ホームの通常練習", exact=False)).to_be_visible()
    venue.select_option(label="全拠点")
    expect(home.get_by_text("200名", exact=True)).to_be_visible()
    page.clock.set_fixed_time(datetime(2026,12,21,1,tzinfo=timezone.utc))
    page.locator("#homeTab45").click()
    expect(picker).to_have_value("2026-12-27")
    expect(home.locator(".weekly104 button")).to_contain_text("1名")
    page.clock.set_fixed_time(TEST_TIME)
    page.locator("#adminTab51").click()
    page.locator("#team21").select_option("fixture-other-team")
    page.locator("#homeTab45").click()
    expect(home.get_by_text("今後31日間の出欠予定・欠席連絡がありません。")).to_be_visible()
    expect(home.get_by_label("出欠の拠点").locator("option")).to_have_text(["全拠点","別チーム拠点"])
    expect(home.get_by_text("架空の欠席理由", exact=False)).to_have_count(0)
    page.locator("#adminTab51").click()
    page.locator("#team21").select_option("fixture-team")
    page.clock.set_fixed_time(TEST_TIME)


def check_home_load_isolation(page, api):
    home = page.locator("#homeMenus45")
    api.home_menu_failed = True
    page.locator("#homeTab45").click()
    expect(home.get_by_text("練習メニューを取得できませんでした。")).to_be_visible()
    home.locator(".homeStats52 button").click()
    expect(home.get_by_text("架空の欠席理由", exact=False)).to_be_visible()
    venue = home.get_by_label("出欠の拠点")
    venue.select_option(label="横浜")
    requests = api.home_attendance_requests
    api.home_menu_failed = False
    home.get_by_role("button", name="練習メニューを再取得").click()
    expect(home.locator("summary").get_by_text("休み", exact=True)).to_be_visible()
    home.get_by_role("button", name="翌月").click()
    expect(home.get_by_text("2027年1月", exact=True)).to_be_visible()
    expect(home.get_by_text("公開済みメニューはありません。")).to_be_visible()
    expect(venue).to_have_value("横浜")
    assert api.home_attendance_requests == requests

    api.home_attendance_failed = True
    page.locator("#homeTab45").click()
    expect(home.get_by_text("出欠を取得できませんでした。")).to_be_visible()
    home.get_by_role("button", name="前月").click()
    expect(home.locator("summary").get_by_text("休み", exact=True)).to_be_visible()
    api.home_attendance_failed = False
    home.get_by_role("button", name="出欠を再取得").click()
    home.locator(".homeStats52 button").click()
    expect(home.get_by_text("架空の欠席理由", exact=False)).to_be_visible()
    expect(home.locator("summary").get_by_text("休み", exact=True)).to_be_visible()

    page.locator("#logout20").click()
    expect(page.locator("#login20")).to_be_visible()
    page.clock.set_fixed_time(datetime(2026, 12, 31, 16, tzinfo=timezone.utc))
    login(page)
    expect(home.get_by_text("2027年1月", exact=True)).to_be_visible()
    expect(home.locator(".homeHead52")).to_contain_text("1/1")
    expect(home.locator("summary").get_by_text("休み", exact=True)).to_have_count(0)
    home.get_by_role("button", name="前月").click()
    expect(home.locator("summary").get_by_text("休み", exact=True)).to_be_visible()
    page.clock.set_fixed_time(TEST_TIME)


def check_coach_attendance_navigation(page, api):
    root = page.locator("#events46")
    expect(root.get_by_text("2026-12-10〜2026-12-11 ／ 開催中の合宿", exact=True)).to_be_visible()
    expect(root.get_by_text("2026-12-20 ／ 追加の架空大会200", exact=True)).to_be_visible()
    expect(root.get_by_text("今日の練習", exact=False)).to_be_visible()
    expect(root.get_by_text("終了した練習", exact=False)).to_have_count(0)
    page.locator("#eventCreate47 > summary").click()
    form=page.locator("#eventForm47")
    kind=form.locator("select[name=kind]")
    title=form.locator("input[name=title]")
    menu=form.locator("textarea[name=practice_menu]")
    for required_kind in ("competition","camp"):
        kind.select_option(required_kind)
        assert title.evaluate("el=>el.required && !el.checkValidity()")
        expect(menu).to_be_hidden()
    kind.select_option("practice")
    assert title.evaluate("el=>!el.required && el.checkValidity()")
    form.locator("input[name=date]").fill("2026-12-18")
    assert form.locator("#eventLocation47").evaluate("el=>el.required && !el.checkValidity()")
    form.locator("#eventLocation47").select_option(label="世田谷")
    form.get_by_label("練習種別").select_option("jog")
    menu.fill("アップ\n400m × 5本")
    form.locator("textarea[name=notes]").fill("飲み物")
    form.get_by_role("button",name="予定を登録").click()
    expect(page.locator("#eventStatus47")).to_contain_text("登録しました")
    expect(menu).to_be_hidden()
    assert title.evaluate("el=>el.required")
    card=root.locator("details").filter(has_text="2026-12-18 ／ 練習")
    expect(card).to_have_count(1)
    expect(card.get_by_label("練習メニュー（任意）")).to_have_value("アップ\n400m × 5本")
    expect(card.get_by_label("備考")).to_have_value("飲み物")
    scheduled=page.locator("#training-day-2026-12-18 .planner-menu").filter(has_text="世田谷")
    expect(scheduled).to_contain_text("400m × 5本")
    expect(scheduled).not_to_contain_text("飲み物")
    expect(scheduled).to_have_attribute("data-kind","jog")
    expect(card.get_by_label("練習種別")).to_have_value("jog")
    page.locator("#seasonSchedule037 .coach-links98").get_by_role("button",name="練習メニュー管理",exact=True).click()
    page.locator("#plannerListToggle99").click()
    scheduled.locator("summary").click()
    scheduled.get_by_label("練習種別").select_option("rest")
    scheduled.get_by_role("button",name="種別を更新").click()
    expect(scheduled).to_have_attribute("data-kind","rest")
    page.locator("#calendarBack98").click()
    expect(card.get_by_label("練習種別")).to_have_value("rest")
    expect(card.get_by_label("備考")).to_have_value("飲み物")
    card.locator(":scope > summary").click()
    expect(card.get_by_text("架空選手 ／ 欠席 ／ 学校行事")).to_be_visible()
    expect(card.locator("[aria-label=参加対象を追加]")).to_have_count(0)
    card.locator(":scope > summary").click()
    page.locator("#eventCreate47 > summary").click()
    month = root.get_by_label("出欠管理の対象月")
    month.fill("2026-12")
    month.blur()  # WebKit commits text-backed month inputs on focus loss.
    if not root.get_by_role("button",name="今日以降に戻す").is_visible():
        month.dispatch_event("change")
    expect(root.get_by_text("2026-11-29〜2026-12-02 ／ 前月から続く合宿", exact=True)).to_be_visible()
    old = root.locator("details").filter(has_text="終了した練習")
    old.locator("summary").click()
    expect(old).to_contain_text("終了済み：出欠履歴のみ表示")
    expect(old.get_by_role("button", name="選択した選手を参加予定に追加")).to_have_count(0)
    root.get_by_role("button", name="今日以降に戻す").click()
    expect(root.get_by_text("前月から続く合宿", exact=False)).to_have_count(0)
    active = root.locator("details").filter(has_text="開催中の合宿")
    active.locator(":scope > summary").click()
    retry = active.get_by_role("button", name="出欠詳細を再取得")
    expect(retry).to_be_visible()
    expect(active.get_by_text("参加予定 1000名", exact=False)).to_have_count(0)
    retry.click()
    expect(active.get_by_text("参加予定 1000名 ／ 欠席 1名 ／ 未定 0名")).to_be_visible()
    expect(active.get_by_text("架空1000 ／ 欠席 ／ 最後の架空の欠席理由")).to_be_visible()
    candidate_retry = active.get_by_role("button", name="追加候補を再取得")
    expect(candidate_retry).to_be_visible()
    expect(active.get_by_role("button", name="出欠詳細を再取得")).to_have_count(0)
    expect(active.get_by_role("button", name="選択した選手を参加予定に追加")).to_have_count(0)
    reads = api.event_attendance_reads
    candidate_retry.click()
    first_candidate = active.get_by_role("checkbox", name="架空1001")
    second_candidate = active.get_by_role("checkbox", name="架空1002")
    expect(first_candidate).to_be_visible()
    expect(second_candidate).to_be_visible()
    assert api.event_attendance_reads == reads
    search = active.get_by_label("追加する選手を氏名で検索")
    search.fill("１００１")
    first_candidate.check()
    search.fill("1002")
    expect(first_candidate).to_have_count(0)
    expect(second_candidate).to_be_visible()
    expect(active.get_by_text("表示 1名 ／ 選択 1名")).to_be_visible()
    second_candidate.check()
    search.fill("見つからない氏名")
    expect(active.get_by_text("一致する選手なし", exact=False)).to_be_visible()
    search.press("Enter")
    assert not api.event_registrations
    active.get_by_role("button", name="選択した選手を参加予定に追加").click()
    verify = active.get_by_role("button", name="登録状況を確認する")
    expect(verify).to_be_focused()
    expect(active.get_by_role("button", name="選択した選手を参加予定に追加")).to_be_disabled()
    expect(active.get_by_text("参加予定 1000名 ／ 欠席 1名 ／ 未定 0名")).to_be_visible()
    verify.click()
    expect(active.get_by_text("登録状況をまだ確認できません。", exact=False)).to_be_visible()
    assert len(api.event_registrations) == 1
    retry.click()
    expect(active.get_by_text("選択したうち 1名の登録を確認しました。未登録 1名", exact=False)).to_be_visible()
    expect(active.get_by_text("参加予定 1001名 ／ 欠席 1名 ／ 未定 0名")).to_be_visible()
    expect(active.get_by_text("架空1001 ／ 参加予定")).to_be_visible()
    expect(first_candidate).to_have_count(0)
    expect(second_candidate).to_be_checked()
    assert len(api.event_registrations) == 1
    active.get_by_role("button", name="選択した選手を参加予定に追加").click()
    expect(active.get_by_text("選択した 1名の登録を確認しました。")).to_be_visible()
    expect(active.get_by_text("参加予定 1002名 ／ 欠席 1名 ／ 未定 0名")).to_be_visible()
    active.locator(":scope > summary").click()
    active.locator(":scope > summary").click()
    expect(active.get_by_text("架空1001 ／ 参加予定")).to_be_visible()
    expect(active.get_by_text("架空1002 ／ 参加予定")).to_be_visible()
    assert len(api.event_registrations) == 2
    root.get_by_role("button", name="選手登録を開く").click()
    expect(page.locator("#adminTab51")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#form21 #name21")).to_be_visible()
    expect(page.locator("#form21")).to_be_focused()
    # Existing names can repeat. Verify by the exact generated ID, not the label.
    form, status = page.locator("#form21"), page.locator("#writeStatus21")
    verify = page.locator("#verifyAthlete21")
    for name in ("架空 Ａ", "架空再試行"):
        form.locator("#name21").fill(name)
        form.get_by_role("button", name="選手を登録").click()
        expect(verify).to_be_visible()
        expect(form.locator("#save21")).to_be_disabled()
        expect(form.locator("#name21")).to_be_disabled()
        expect(page.locator("#team21")).to_be_disabled()
        before = len(api.athlete_creates)
        verify.click()
        if before == 1:
            expect(status).to_contain_text("登録状況を取得できませんでした")
            assert len(api.athlete_creates) == 1
            verify.click()
        else:
            expect(status).to_contain_text("この登録はまだ確認できません")
            assert len(api.athlete_creates) == 2
            form.get_by_role("button", name="同じ内容でもう一度登録").click()
        expect(status).to_have_text("選手を登録しました。")
        expect(form.locator("#name21")).to_have_value("")
        expect(page.locator("#team21")).to_be_enabled()
    assert api.athlete_creates[1] == api.athlete_creates[2]
    assert api.athlete_creates[0]["id"] != api.athlete_creates[1]["id"]
    assert api.athlete_checks == [
        ("fixture-team", api.athlete_creates[i]["id"]) for i in (0, 0, 1)
    ]
    expect(page.locator("#list21").get_by_text("架空再試行", exact=False)).to_have_count(1)
    page.locator("#scheduleTab49").click()


def check_attendance_demo(page, base):
    page.goto(base + "/demo-contact-v1.html")
    large = page.locator("#demo-large-roster")
    large.locator("summary").click()
    expect(large.get_by_role("status")).to_contain_text("すべて取得できませんでした")
    expect(large.get_by_text("1,003名を表示", exact=False)).to_have_count(0)
    large.get_by_role("button", name="一覧を更新（デモ）").click()
    expect(large.get_by_text("1,003名を表示（架空の例）")).to_be_visible()
    large.get_by_label("氏名検索（デモ）").fill("架空選手1003")
    expect(large.get_by_text("卒業生：架空選手1003")).to_be_visible()
    decision = page.locator("#demo-competition-decision")
    decision.locator(":scope > summary").click()
    decision.get_by_text("1,000人を超える場合の選手選択").click()
    expect(decision.get_by_label("選手（デモ）")).to_be_disabled()
    decision.get_by_role("button", name="選手一覧を再取得（デモ）").click()
    decision.get_by_label("選手（デモ）").select_option(label="架空選手1003")
    expect(decision.get_by_text("架空選手1003の競技記録を開きました（デモ）。")).to_be_visible()
    decision.get_by_text("1,000件を超える競技記録・自己ベスト").click()
    expect(decision.get_by_text("PB候補：1500m 4:30.00（デモ）")).to_have_count(0)
    decision.get_by_role("button", name="競技記録を読み直す（デモ）").click()
    expect(decision.get_by_text("PB候補：1500m 4:30.00（デモ）")).to_be_visible()
    decision.get_by_role("button", name="次の50件を表示（デモ）").click()
    expect(decision.get_by_text("全1,003件のうち100件を表示（デモ）")).to_be_visible()
    overview = page.locator("#demo-attendance")
    overview.locator(":scope > summary").click()
    overview.get_by_role("button", name="選手登録を開く").click()
    overview.get_by_role("button", name="選手登録後の通信切断を試す（デモ）").click()
    overview.get_by_role("button", name="選手の登録状況を確認する（デモ）").click()
    expect(overview.get_by_text("架空選手Aの登録を確認しました。", exact=False)).to_be_visible()
    overview.get_by_text("本日の出欠状況の表示例", exact=True).click()
    expect(overview.get_by_text("参加予定2名 ／ 欠席1名", exact=False)).to_be_visible()
    overview.get_by_label("本日の出欠の拠点（デモ）").select_option(label="世田谷")
    expect(overview.get_by_text("参加予定2名 ／ 欠席1名", exact=False)).to_have_count(0)
    expect(overview.get_by_text("架空の通常練習", exact=False)).to_be_visible()
    overview.get_by_role("button", name="練習メニューを再取得（デモ）").click()
    expect(overview.get_by_text("架空の練習メニュー：ジョグ30分")).to_be_visible()
    expect(overview.get_by_label("本日の出欠の拠点（デモ）")).to_have_value("世田谷")
    month = overview.get_by_label("対象月")
    for period in ("2026-11", "2026-12"):
        month.select_option(period)
        expect(overview.get_by_text("11/30〜12/1 ／ 月をまたぐ架空の合宿")).to_be_visible()
    overview.get_by_text("大人数の出欠詳細の表示例", exact=True).click()
    expect(overview.get_by_text("参加予定1000名 ／ 欠席1名 ／ 未定0名")).to_be_visible()
    overview.get_by_role("button", name="追加候補を再取得（デモ）").click()
    demo_search = overview.get_by_label("追加する選手を氏名で検索（デモ）")
    demo_search.fill("A")
    overview.get_by_role("checkbox", name="架空選手A").check()
    demo_search.fill("B")
    expect(overview.get_by_role("checkbox", name="架空選手A")).to_have_count(0)
    expect(overview.get_by_text("表示 1名 ／ 選択 1名")).to_be_visible()
    overview.get_by_role("button", name="通信が途切れた場合を試す（デモ）").click()
    expect(overview.get_by_text("再送せず、最新の登録状況を確認してください。", exact=False)).to_be_visible()
    overview.get_by_role("button", name="登録状況を確認する（デモ）").click()
    expect(overview.get_by_text("選択した 1名の登録を確認しました。", exact=False)).to_be_visible()
    overview.get_by_role("button", name="選手登録を開く").click()
    expect(overview.get_by_text("氏名・競技区分・学年を入力します。", exact=False)).to_be_visible()
    for role in ("選手", "保護者"):
        page.get_by_role("button", name=role, exact=True).click()
        overview.get_by_text("開催中の合宿の表示例", exact=True).click()
        expect(overview.get_by_text("12/1も回答一覧に表示されます。", exact=False)).to_be_visible()


def main():
    # WebKit's set_offline can abort navigation before the service worker
    # runs. Drop the loopback HTTP connection instead, with no response.
    class LocalHandler(SimpleHTTPRequestHandler):
        disconnected = False

        def do_GET(self):
            if self.disconnected:
                self.close_connection = True
                return
            super().do_GET()

    handler = partial(LocalHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            api = TrainingApi()
            browser = (pw.webkit.launch() if os.environ.get("SAKURA_TEST_WEBKIT") == "1"
                       else pw.chromium.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM")))
            page = browser.new_page(viewport={"width": 375, "height": 812}, timezone_id=os.environ.get("SAKURA_TEST_TZ", "Asia/Tokyo"))
            # WebKit can bypass Playwright interception once a service worker controls
            # the page. Keep all API traffic on loopback even if a route is missed.
            page.add_init_script("""
                const originalFetch = window.fetch.bind(window);
                window.fetch = (input, options) => {
                    const url = new URL(input instanceof Request ? input.url : input, location.href);
                    if (url.hostname.endsWith('.supabase.co')) {
                        return originalFetch(location.origin + url.pathname + url.search, options);
                    }
                    return originalFetch(input, options);
                };
                const sw = navigator.serviceWorker;
                const register = sw.register.bind(sw);
                sw.register = (...args) => new Promise(resolve => {
                    window.startOfflineTest = () => resolve(register(...args));
                });
            """)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def restrict_route(route):
                url = urlsplit(route.request.url)
                if f"{url.scheme}://{url.netloc}" == base:
                    if url.path.startswith(("/auth/v1/", "/rest/v1/", "/storage/v1/")):
                        api.respond(route)
                    else:
                        route.continue_()
                else:
                    route.abort()

            page.set_default_timeout(6000)
            page.route("**/*", restrict_route)
            page.clock.set_fixed_time(TEST_TIME)
            page.goto(base + "/")
            version = page.locator("footer").inner_text()
            check_login_design(page)
            check_signup_invite(page, api)
            login(page)
            expect(page.locator("#homeTab45")).to_have_attribute("aria-pressed", "true")
            expect(page.locator("#familyQuickV1 button").first).to_have_text("自己ベストを入力")
            check_site_days(page,api)
            check_coach_home_attendance(page)
            check_home_load_isolation(page, api)
            page.locator("#adminTab51").click()
            # Keep the already mounted athlete control open while registering a site.
            details=page.locator("#list21 details").filter(has_text="所属拠点の設定").first
            details.locator("summary").first.click()
            expect(details.get_by_label("横浜")).to_be_visible()
            details.get_by_label("横浜").check()
            page.locator("#locationName58").fill("新拠点")
            page.locator("#locationCreate58 button").click()
            expect(details.get_by_label("新拠点")).to_be_visible()
            expect(details.get_by_label("横浜")).to_be_checked()
            expect(page.locator("#eventLocation47 option",has_text="新拠点")).to_have_count(1)
            page.locator("#homeTab45").click()
            home = page.locator("#homeMenus45")
            home.get_by_label("出欠の拠点").select_option(label="新拠点")
            expect(home.get_by_text("この拠点には今後31日間の出欠予定・欠席連絡がありません。")).to_be_visible()
            page.locator("#adminTab51").click()
            check_athlete_filters(page)
            check_large_roster(page, api)
            check_invites(page, api)
            check_large_competition_picker(page, api)
            page.locator("#scheduleTab49").click()
            check_holiday(page,api)
            check_coach_attendance_navigation(page, api)
            check_views(page)
            check_copy_and_bulk_edit(page, api)
            page.locator("#logout20").click()
            expect(page.locator("#login20")).to_be_visible()
            login(page)
            expect(page.locator("#list21")).to_contain_text("架空 Ａ")
            expect(page.get_by_label("選手用招待コード（7日間・1回限り）")).to_have_count(0)
            page.locator("#logout20").click()
            expect(page.locator("#login20")).to_be_visible()
            check_diary_roles(page, api)
            expect(page.locator("#planner26")).to_be_hidden()
            expect(page.locator("#athleteFilters30")).to_be_hidden()
            expect(page.locator("#menuList23")).to_be_empty()
            page.evaluate("window.startOfflineTest()")
            page.evaluate("navigator.serviceWorker.ready")
            page.wait_for_function("Boolean(navigator.serviceWorker.controller)")
            # キャッシュ名は「sakura-one-<スコープ>:<版>」の形。スコープは配置先で変わる。
            tag = version.rsplit(" ", 1)[-1].replace(".", "")
            assert any(
                key.startswith("sakura-one-") and tag in key
                for key in page.evaluate("caches.keys()")
            ), (tag, page.evaluate("caches.keys()"))
            LocalHandler.disconnected = True
            if os.environ.get("SAKURA_TEST_WEBKIT") != "1":
                page.context.set_offline(True)
            page.reload()
            expect(page.locator("footer")).to_have_text(version)
            page.wait_for_function("document.querySelector('.login-brand31 img').naturalWidth === 1536")
            LocalHandler.disconnected = False
            if os.environ.get("SAKURA_TEST_WEBKIT") != "1":
                page.context.set_offline(False)
            check_attendance_demo(page, base)
            assert not errors, errors
        finally:
            server.shutdown()
    print("Training planner browser checks passed.")


if __name__ == "__main__":
    main()
