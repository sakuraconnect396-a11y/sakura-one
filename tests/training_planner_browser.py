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
        self.revoke_denied = True
        self.publishes = []
        self.publish_denied = True
        self.accept_denied = True
        self.member_menu_response = "published"
        self.accept_calls = 0
        self.signups = 0
        self.recovery_verifications = 0
        self.recovery_updates = 0
        self.conflict_id = None
        self.patches = []
        self.diary = []
        self.diary_wrong_scope = False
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
        if url.path == "/auth/v1/token":
            route.fulfill(json={"access_token": "fixture-token", "user": {"id": "fixture-user"}})
            return
        if url.path == "/auth/v1/signup":
            assert request.post_data_json == {
                "email": "new@example.invalid", "password": "fixture-password"
            }
            self.signups += 1
            route.fulfill(json={"user": {"id": "fixture-signup"}})
            return
        if url.path == "/auth/v1/recover":
            assert "authorization" not in request.headers
            assert request.post_data_json == {"email": "recovery@example.invalid"}
            route.fulfill(json={})
            return
        if url.path == "/auth/v1/verify":
            assert "authorization" not in request.headers
            data = request.post_data_json
            assert data["type"] == "recovery" and data["email"] == "recovery@example.invalid"
            self.recovery_verifications += 1
            if data["token"] != "123456":
                route.fulfill(status=403, json={"error_code": "otp_expired"})
            else:
                route.fulfill(json={"access_token": "fixture-recovery-token"})
            return
        if url.path == "/auth/v1/user" and request.method == "PUT":
            assert request.headers["authorization"] == "Bearer fixture-recovery-token"
            self.recovery_updates += 1
            if self.recovery_updates == 1:
                route.fulfill(status=422, json={"error_code": "same_password"})
            else:
                assert request.post_data_json == {"password": "new-fixture-password"}
                route.fulfill(json={"id": "fixture-user"})
            return
        if url.path == "/auth/v1/logout" and request.headers.get("authorization") == "Bearer fixture-recovery-token":
            assert url.query == "scope=local"
            route.fulfill(status=204)
            return
        assert request.headers["authorization"] == "Bearer fixture-token"
        if url.path == "/auth/v1/logout":
            route.fulfill(status=204)
        elif url.path == "/rest/v1/team_members":
            route.fulfill(json=[
                {"role": self.role, "teams": {"id": team, "name": team}}
                for team in self.athletes
            ])
        elif url.path == "/rest/v1/athletes":
            filters = parse_qs(url.query)
            team = filters["team_id"][0].removeprefix("eq.")
            if "user_id" in filters:
                assert self.role == "athlete" and filters["user_id"] == ["eq.fixture-user"]
                route.fulfill(json=[{
                    "id": "a", "team_id": team, "user_id": "fixture-user", "status": "active",
                }] if team == "fixture-team" else [])
            else:
                route.fulfill(json=self.athletes[team])
        elif url.path == "/rest/v1/training_logs":
            self.training_logs(route, parse_qs(url.query))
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
        elif url.path == "/rest/v1/rpc/publish_training_draft":
            payload = request.post_data_json
            assert self.role == "coach" and payload["p_team"] == "fixture-team"
            self.publishes.append(payload)
            if self.publish_denied:
                route.fulfill(status=403, json={"code": "42501"})
            else:
                row = next(row for row in self.rows if row["id"] == payload["p_menu"])
                assert row["draft"]
                row["draft"] = False
                route.fulfill(status=204)
        elif url.path == "/rest/v1/training_menus":
            self.training_menus(route, parse_qs(url.query))
        else:
            raise AssertionError(f"Unexpected mock endpoint: {url.path}")

    def training_logs(self, route, query):
        request = route.request
        assert self.role == "athlete"
        if request.method == "POST":
            assert query["on_conflict"] == ["team_id,athlete_id,log_date"]
            assert "resolution=ignore-duplicates" in request.headers["prefer"]
            data = request.post_data_json
            assert set(data) == {"team_id", "athlete_id", "log_date", "detail", "distance_km"}
            assert data["team_id"] == "fixture-team" and data["athlete_id"] == "a"
            record = dict(data, id="new-diary")
            self.diary.append(record)
            route.fulfill(json=[record])
            return

        assert query["team_id"] == ["eq.fixture-team"] and query["athlete_id"] == ["eq.a"]
        rows = [row for row in self.diary if "eq." + row["log_date"] == query["log_date"][0]]
        if request.method == "GET":
            if self.diary_wrong_scope and rows:
                route.fulfill(json=[dict(rows[0], athlete_id="other", detail="他の選手の記録")])
            else:
                route.fulfill(json=rows)
        else:
            assert request.method == "PATCH" and rows
            assert query["id"] == ["eq.new-diary"]
            rows[0].update(request.post_data_json)
            route.fulfill(json=rows)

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

        if self.role in ("parent", "athlete"):
            assert request.method == "GET"
            assert query["draft"] == ["eq.false"]
            assert query["select"] == ["id,team_id,training_date,detail,draft"]
            if self.member_menu_response == "denied":
                route.fulfill(status=403, json={"code": "42501"})
                return
            team = query["team_id"][0].removeprefix("eq.")
            if team == "fixture-other-team":
                route.fulfill(json=[])
                return
            assert team == "fixture-team"
            first, end = query["training_date"]
            published = {
                "id": "published", "team_id": team, "training_date": TRAINING_DAY,
                "detail": "配信された練習", "draft": False,
            }
            if self.member_menu_response == "invalid":
                route.fulfill(json=[published, dict(published, draft=True, detail="下書き本文")])
                return
            if self.member_menu_response == "wrong-team":
                route.fulfill(json=[dict(published, team_id="foreign", detail="別チームの本文")])
                return
            route.fulfill(json=[
                published
            ] if first.removeprefix("gte.") <= TRAINING_DAY < end.removeprefix("lt.") else [])
            return

        if query["team_id"] == ["eq.fixture-other-team"]:
            assert request.method == "GET"
            route.fulfill(json=[])
            return
        assert query["team_id"] == ["eq.fixture-team"]
        if "id" in query:
            row_id = query["id"][0].removeprefix("eq.")
            row = next(item for item in self.rows if item["id"] == row_id)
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
        first, end = query["training_date"]
        offset = int(query["offset"][0])
        limit = int(query["limit"][0])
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


def check_password_recovery(page, api):
    recovery = page.locator("#passwordRecovery37")
    recovery.locator("summary").click()
    recovery.locator("#recoveryEmail37").fill("recovery@example.invalid")
    recovery.get_by_role("button", name="確認コードを送る").click()
    expect(recovery.locator("#recoveryStatus37")).to_contain_text("登録済みのアドレスであれば")
    code = recovery.locator("#recoveryCode37")
    password = recovery.locator("#recoveryPassword37")
    update = recovery.get_by_role("button", name="パスワードを再設定")
    code.fill("000000")
    password.fill("fixture-password")
    update.click()
    expect(recovery.locator("#recoveryStatus37")).to_contain_text("確認コードを確認できません")
    assert api.recovery_updates == 0

    code.fill("123456")
    password.fill("fixture-password")
    update.click()
    expect(recovery.locator("#recoveryStatus37")).to_contain_text("別のパスワード")
    expect(code).to_be_hidden()
    password.fill("new-fixture-password")
    update.click()
    expect(recovery.locator("#recoveryStatus37")).to_contain_text("パスワードを変更しました")
    expect(page.locator("#login20")).to_be_visible()
    expect(page.locator("#account20")).to_be_hidden()
    expect(page.locator("#email20")).to_have_value("recovery@example.invalid")
    assert api.recovery_verifications == 2 and api.recovery_updates == 2
    assert page.evaluate(
        """() => ![localStorage, sessionStorage].some(storage =>
          Object.values(storage).some(value => String(value).includes('fixture-recovery-token')))"""
    )
    recovery.locator("summary").click()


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
    cards = page.locator("#list21 .item:visible")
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


def check_invites(page, api):
    invite = page.get_by_label("生徒用招待コード（7日間・1回限り）")
    issue = page.locator("#list21 .item").filter(has_text="架空 Ａ").get_by_role(
        "button", name="生徒用招待コード"
    )
    issue.click()
    expect(invite).to_have_value(INVITE_CODE)
    page.locator("#refresh21").click()
    expect(invite).to_have_value(INVITE_CODE)
    page.locator("#team21").select_option("fixture-other-team")
    expect(page.locator("#list21")).to_contain_text("別チーム選手")
    expect(invite).to_have_count(0)
    page.locator("#team21").select_option("fixture-team")
    expect(invite).to_have_value(INVITE_CODE)
    page.get_by_role("button", name="招待を取消").click()
    expect(page.get_by_text("招待を取り消せませんでした。", exact=False)).to_be_visible()
    expect(invite).to_have_value(INVITE_CODE)
    api.revoke_denied = False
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


def check_views(page):
    expect(page.locator("#plannerPeriod26")).to_have_text("2026年12月")
    expect(page.locator(".planner-day")).to_have_count(31)
    expect(page.locator(".planner-date").first).to_have_attribute("datetime", "2026-12-01")
    expect(page.locator(".planner-menu p").first).to_have_text(LONG_MENU)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    page.get_by_role("button", name="翌月").click()
    expect(page.locator("#plannerPeriod26")).to_have_text("2027年1月")
    expect(page.locator("#menuStatus23")).to_contain_text("ありません")
    page.get_by_role("button", name="前月").click()
    expect(page.locator(".planner-menu p").first).to_have_text(LONG_MENU)
    page.get_by_role("button", name="週間一覧").click()
    expect(page.locator(".planner-day")).to_have_count(7)
    page.get_by_role("button", name="カレンダー").click()
    expect(page.locator("#plannerGrid26")).to_be_visible()
    expect(page.locator(".planner-menu p").first).to_have_text(LONG_MENU)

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


def check_publish_controls(page, api):
    menu = page.locator("#training-day-" + TRAINING_DAY).locator(".planner-menu").first
    menu.get_by_role("button", name="配信先を指定").click()
    form = page.locator("#plannerPublishForm36")
    status = page.locator("#plannerPublishStatus36")
    review = form.get_by_role("button", name="配信内容を確認")
    send = form.get_by_role("button", name="この宛先に公開する")

    review.click()
    expect(status).to_contain_text("配信先を選んでください")
    form.get_by_label("選手を指定").check()
    review.click()
    expect(status).to_contain_text("1名以上")
    form.get_by_label("架空 Ａ", exact=False).check()
    expect(form.get_by_label("架空B", exact=False)).to_have_count(0)
    review.click()
    expect(form.locator("#plannerPublishSummary36")).to_contain_text("1名：架空 Ａ")
    assert api.publishes == []

    form.get_by_label("チーム全体").check()
    expect(send).to_be_hidden()
    review.click()
    expect(form.locator("#plannerPublishSummary36")).to_contain_text("配信先：チーム全体")
    send.click()
    expect(status).to_contain_text("アクセス権限")
    assert api.publishes[-1]["p_selected"] == []
    assert api.rows[0]["draft"]

    api.publish_denied = False
    form.get_by_label("選手を指定").check()
    review.click()
    send.click()
    expect(status).to_contain_text("練習メニューを公開しました")
    expect(menu.get_by_role("button", name="配信先を指定")).to_have_count(0)
    assert api.publishes[-1] == {
        "p_team": "fixture-team", "p_menu": "initial", "p_audience": "selected", "p_selected": ["a"],
    }


def check_member_training(page, api):
    panel = page.locator("#memberPlanner35")
    expect(panel).to_be_visible()
    expect(panel.locator(".planner-day")).to_have_count(31)
    expect(panel).to_contain_text("配信された練習")
    expect(panel.locator("time[datetime='2026-12-05']")).to_have_text("05土")
    expect(panel.get_by_role("button", name="編集", exact=True)).to_have_count(0)
    panel.get_by_role("button", name="翌月").click()
    expect(panel).to_contain_text("2027年1月")
    expect(panel.locator("#memberPlannerStatus35")).to_contain_text("ありません")
    panel.get_by_role("button", name="前月").click()
    expect(panel.locator(".planner-menu")).to_contain_text("配信された練習")

    panel.locator("#memberPlannerTeam35").select_option("fixture-other-team")
    expect(panel.locator("#memberPlannerStatus35")).to_contain_text("ありません")
    expect(panel.locator(".planner-menu")).to_have_count(0)
    panel.locator("#memberPlannerTeam35").select_option("fixture-team")
    expect(panel.locator(".planner-menu")).to_have_count(1)

    api.member_menu_response = "invalid"
    panel.get_by_role("button", name="一覧を更新").click()
    expect(panel.locator("#memberPlannerStatus35")).to_contain_text("取得できませんでした")
    expect(panel.locator(".planner-menu")).to_have_count(0)
    expect(panel).not_to_contain_text("下書き本文")
    api.member_menu_response = "wrong-team"
    panel.get_by_role("button", name="一覧を更新").click()
    expect(panel.locator("#memberPlannerStatus35")).to_contain_text("取得できませんでした")
    expect(panel).not_to_contain_text("別チームの本文")
    api.member_menu_response = "denied"
    panel.get_by_role("button", name="一覧を更新").click()
    expect(panel.locator("#memberPlannerStatus35")).to_contain_text("アクセス権限")
    expect(panel.locator(".planner-menu")).to_have_count(0)
    page.locator("#logout20").click()
    expect(panel).to_be_hidden()
    expect(panel.locator("#memberPlannerRows35")).to_be_empty()


def check_athlete_diary(page, api):
    diary = page.locator("#athleteDiary")
    expect(diary).to_be_visible()
    expect(diary.locator("#athleteDiaryDate")).to_have_value("2026-12-11")
    expect(diary).to_contain_text("日誌はまだありません")
    detail = diary.locator("#athleteDiaryDetail")
    distance = diary.locator("#athleteDiaryDistance")
    save = diary.get_by_role("button", name="練習日誌を保存")
    detail.fill("ジョグと流し")
    distance.fill("5.25")
    save.click()
    expect(diary).to_contain_text("練習日誌を保存しました")
    assert api.diary[0]["distance_km"] == 5.25

    diary.get_by_role("button", name="選んだ日の日誌を読み込む").click()
    expect(detail).to_have_value("ジョグと流し")
    detail.fill("ジョグとストレッチ")
    distance.fill("")
    save.click()
    expect(diary).to_contain_text("練習日誌を保存しました")
    assert api.diary[0]["detail"] == "ジョグとストレッチ"
    assert api.diary[0]["distance_km"] is None

    api.diary_wrong_scope = True
    diary.get_by_role("button", name="選んだ日の日誌を読み込む").click()
    expect(diary).to_contain_text("一意に確認できませんでした")
    expect(diary.locator("#athleteDiaryForm")).to_be_hidden()
    expect(detail).to_have_value("")
    api.diary_wrong_scope = False
    diary.locator("#athleteDiaryTeam").select_option("fixture-other-team")
    expect(diary).to_contain_text("自分の在籍選手情報を確認できませんでした")
    expect(diary.locator("#athleteDiaryForm")).to_be_hidden()

    page.locator("#logout20").click()
    expect(diary).to_be_hidden()
    expect(detail).to_have_value("")


def check_pilot_connection_guard(browser, base):
    for settings in (
        None,
        {"url": "https://svpuclllwqcyqyvfsrse.supabase.co", "publishableKey": "sb_publishable_fixture"},
    ):
        blocked = browser.new_page()
        if settings:
            blocked.add_init_script(script=(
                "globalThis.SAKURA_PILOT_SUPABASE = {"
                f"url: '{settings['url']}', publishableKey: '{settings['publishableKey']}'"
                "};"
            ))
        network_requests = []

        def guard_route(route):
            if route.request.url.startswith(base + "/"):
                route.continue_()
            else:
                network_requests.append(route.request.url)
                route.abort()

        blocked.route("**/*", guard_route)
        blocked.goto(base + "/")
        expect(blocked.locator("#pilotConfigStatus")).to_be_visible()
        blocked.locator("#email20").fill("test@example.invalid")
        blocked.locator("#password20").fill("fixture-password")
        blocked.locator("#login20 button[type=submit]").click()
        expect(blocked.locator("#status20")).to_contain_text("接続先が設定されていません")
        assert not network_requests
        blocked.close()


def main():
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            api = TrainingApi()
            browser = pw.chromium.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM"))
            check_pilot_connection_guard(browser, base)
            page = browser.new_page(viewport={"width": 375, "height": 812}, timezone_id="Asia/Tokyo")
            page.add_init_script("""
              globalThis.SAKURA_PILOT_SUPABASE = {
                url: 'https://fixture.supabase.co', publishableKey: 'sb_publishable_fixture'
              };
            """)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def restrict_route(route):
                url = urlsplit(route.request.url)
                if f"{url.scheme}://{url.netloc}" == base:
                    route.continue_()
                elif url.hostname and url.hostname.endswith(".supabase.co"):
                    api.respond(route)
                else:
                    route.abort()

            page.route("**/*", restrict_route)
            page.clock.set_fixed_time(TEST_TIME)
            page.goto(base + "/")
            version = page.locator("footer").inner_text()
            check_login_design(page)
            check_password_recovery(page, api)
            check_signup_invite(page, api)
            login(page)
            expect(page.locator("#athleteDiary")).to_be_hidden()
            check_athlete_filters(page)
            check_invites(page, api)
            check_views(page)
            check_copy_and_bulk_edit(page, api)
            check_publish_controls(page, api)
            page.locator("#logout20").click()
            expect(page.locator("#login20")).to_be_visible()
            login(page)
            expect(page.locator("#list21")).to_contain_text("架空 Ａ")
            expect(page.get_by_label("生徒用招待コード（7日間・1回限り）")).to_have_count(0)
            page.locator("#logout20").click()
            expect(page.locator("#login20")).to_be_visible()
            api.role = "parent"
            login(page)
            expect(page.locator("#planner26")).to_be_hidden()
            expect(page.locator("#athleteFilters30")).to_be_hidden()
            expect(page.locator("#menuList23")).to_be_empty()
            expect(page.locator("#athleteDiary")).to_be_hidden()
            check_member_training(page, api)
            api.role = "athlete"
            api.member_menu_response = "published"
            login(page)
            expect(page.locator("#memberPlannerRows35")).to_contain_text("配信された練習")
            check_athlete_diary(page, api)
            expect(page.locator("#planner26")).to_be_hidden()
            page.evaluate("navigator.serviceWorker.ready")
            page.wait_for_function("Boolean(navigator.serviceWorker.controller)")
            cache = "sakura-one-pilot-" + version.rsplit(" ", 1)[-1].replace(".", "")
            assert cache in page.evaluate("caches.keys()")
            page.context.set_offline(True)
            page.reload()
            expect(page.locator("footer")).to_have_text(version)
            page.wait_for_function("document.querySelector('.login-brand31 img').naturalWidth === 1536")
            assert not errors, errors
        finally:
            server.shutdown()
    print("Training planner browser checks passed.")


if __name__ == "__main__":
    main()
