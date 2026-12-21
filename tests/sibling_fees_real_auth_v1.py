"""Disposable GoTrue/PostgREST/PostgreSQL integration contract, never a live app."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import sys
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode
from uuid import UUID

from parent_fees_real_auth_v1 import API, OTHER_TEAM, TEAM, call, login
FULL = "30000000-0000-0000-0000-000000000001"
WEEKLY = "30000000-0000-0000-0000-000000000002"
A = "20000000-0000-0000-0000-000000000001"
B = "20000000-0000-0000-0000-000000000002"
RULES = [dict(course_a=FULL, course_b=WEEKLY, discount=3000)]
PAIRS = [dict(athlete_a=A, athlete_b=B)]
JST = timezone(timedelta(hours=9))


def month_ahead(offset):
    today = datetime.now(JST).date()
    year, month = divmod(today.month - 1 + offset, 12)
    return today.replace(year=today.year + year, month=month + 1, day=1)


def rpc(name, token, **body):
    return call(API + "/rpc/" + name, token, body)


def get_settings(token, team=TEAM):
    return rpc("get_sibling_fee_settings_v1", token, p_team_id=team)


def save(token, revision, enabled, *, pairs=PAIRS):
    return rpc("set_sibling_fee_settings_v1", token, p_team_id=TEAM,
               p_revision=revision, p_enabled=enabled, p_rules=RULES, p_pairs=pairs)


def issue(token, month):
    return rpc("generate_monthly_fees", token, p_team_id=TEAM, p_billing_month=month.isoformat())


def preview(token, month, team=TEAM):
    return rpc("preview_monthly_fees_v1", token, p_team_id=team, p_billing_month=month.isoformat())


def summary(result):
    status, doc = result
    if status != 200:
        return result
    assert len(doc["snapshot"]) == 64 and int(doc["snapshot"], 16)
    return status, {k:v for k,v in doc.items() if k != "snapshot"}


def receipt(token, key):
    return rpc("get_monthly_fee_issuance_v1", token, p_team_id=TEAM, p_request_id=key)


def confirm_issue(token, month, snapshot, key):
    return rpc("confirm_monthly_fee_issuance_v1", token, p_team_id=TEAM,
               p_billing_month=month.isoformat(), p_snapshot=snapshot, p_request_id=key)


def forecast(month, existing, count, pairs, discount, amount):
    return dict(billing_month=month.isoformat(), existing_count=existing, new_count=count,
                pair_count=pairs, sibling_discount=discount, amount=amount)


def bills(token, athlete, month, team=TEAM):
    # The authenticated parent panel uses this exact projection.
    query = urlencode(dict(team_id="eq." + team, athlete_id="eq." + athlete,
                           order="billing_month.desc", limit=24, select="billing_month,amount,payment_method,due_date,payment_status,"
                           "base_amount,discount_amount,sibling_discount_amount"))
    status, result = call(API + "/monthly_fees?" + query, token)
    if status == 200:
        result = [row for row in result if row["billing_month"] == month.isoformat()]
    return status, result


def expected(month, base, discount, method, due=None, status="unpaid"):
    return dict(billing_month=month.isoformat(), amount=base-discount, payment_method=method,
                due_date=due.isoformat() if due else None, payment_status=status,
                base_amount=base, discount_amount=discount, sibling_discount_amount=discount)


def billing_months():
    first, second = month_ahead(2), month_ahead(3)
    if first <= date(2026, 12, 1) <= second:
        first, second = month_ahead(4), month_ahead(5)
    return first, second


def sibling_checks(phase):
    assert phase in ("sibling-before-revocation", "sibling-after-revocation")
    coach, parent, former = map(login, (1, 3, 6))
    first, second = billing_months()
    key = str(UUID(int=6901))
    a_discounted = expected(first, 20000, 1500, "bank", first-timedelta(days=1))
    b_discounted = expected(first, 12000, 1500, "cash")
    if phase == "sibling-after-revocation":
        assert bills(parent, A, first) == (200, [])
        assert bills(parent, B, first) == (200, [b_discounted])
        assert get_settings(former)[0] == 403
        assert save(former, 2, True)[0] == 403
        assert issue(former, first)[0] == 403
        assert preview(former, first)[0] == 403
        assert receipt(former, key)[0] == 403
        assert confirm_issue(former, second, "0"*64, key)[0] == 403
        assert bills(coach, A, first) == (200, [a_discounted])
        print("Freshly signed-in users are subject to current guardian links and coach memberships")
        return

    for _ in range(20):
        result = get_settings(coach)
        if result[0] == 200:
            break
        time.sleep(1)
    assert result == (200, dict(revision=0, enabled=False, rules=[], pairs=[])), result
    athlete, unlinked, other_coach = map(login, (2, 4, 5))
    for denied in (None, parent, athlete, unlinked, other_coach):
        assert get_settings(denied)[0] in (401, 403)
        assert save(denied, 0, True)[0] in (401, 403)
        assert issue(denied, first)[0] in (401, 403)
        assert preview(denied, first)[0] in (401, 403)
        assert receipt(denied, key)[0] in (401, 403)
        assert confirm_issue(denied, first, "0"*64, key)[0] in (401, 403)
    assert get_settings(other_coach, OTHER_TEAM)[1]["enabled"] is False
    assert save(coach, 0, True, pairs=[dict(athlete_a=A,
                athlete_b="20000000-0000-0000-0000-000000000004")])[1]["code"] == "22023"
    active = dict(revision=1, enabled=True, rules=RULES, pairs=PAIRS)
    assert save(coach, 0, True) == (200, active)
    assert get_settings(former) == (200, active)
    conflict_status, conflict = save(former, 0, False)
    assert conflict_status == 409 and conflict["code"] == "PT409", (conflict_status, conflict)
    assert get_settings(coach) == (200, active)

    assert summary(preview(coach, first)) == (200, forecast(first, 0, 2, 1, 3000, 29000))
    assert summary(preview(other_coach, first, OTHER_TEAM)) == (200, forecast(first, 0, 0, 0, 0, 0))
    assert bills(parent, A, first) == bills(parent, B, first) == (200, [])

    # Independent requests from two synthetic authenticated coaches for the same month.
    barrier = Barrier(2, timeout=5)
    def issue_concurrently(token):
        barrier.wait()
        return issue(token, first)
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(issue_concurrently, (coach, former))) == [(200, 0), (200, 2)]

    assert summary(preview(coach, first)) == (200, forecast(first, 2, 0, 0, 0, 0))
    assert bills(parent, A, first) == (200, [a_discounted])
    assert bills(parent, B, first) == (200, [b_discounted])
    assert bills(athlete, A, first) == (200, [a_discounted])
    for denied in (athlete, unlinked, other_coach):
        assert bills(denied, B, first) == (200, [])
    assert bills(None, B, first)[0] in (401, 403)
    assert bills(parent, B, first, OTHER_TEAM) == (200, [])
    old_second = preview(coach, second)[1]
    assert save(coach, 1, False) == (200, dict(active, revision=2, enabled=False))
    fresh = preview(coach, second)
    assert summary(fresh) == (200, forecast(second, 0, 2, 0, 0, 32000))
    assert confirm_issue(coach, second, old_second["snapshot"], key)[0] == 409
    assert receipt(coach, key) == (200, None)
    expected_receipt = dict(billing_month=second.isoformat(), issued_count=2, amount=32000)
    # Two requests with the same confirmation ID return the same committed receipt.
    start = Barrier(2, timeout=5)
    def guarded_replay(_):
        start.wait()
        return confirm_issue(coach, second, fresh[1]["snapshot"], key)
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(guarded_replay, range(2))) == [(200, expected_receipt)] * 2
    assert receipt(coach, key) == (200, expected_receipt)
    assert receipt(former, key) == (200, None)
    assert issue(coach, second) == (200, 0)
    assert bills(parent, A, second) == (200, [expected(second, 20000, 0, "bank", second-timedelta(days=1))])
    assert bills(parent, B, second) == (200, [expected(second, 12000, 0, "cash")])
    assert issue(coach, first) == (200, 0)
    assert bills(parent, A, first) == (200, [a_discounted])
    assert bills(parent, B, first) == (200, [b_discounted])
    assert bills(parent, A, date(2026, 12, 1))[1][0]["sibling_discount_amount"] == 0
    assert bills(parent, B, date(2026, 12, 1))[1][0]["payment_status"] == "waived"
    print("Sibling discount: real local Auth/REST, separate issuers, linked sibling amounts and preserved bills")


def enrollment_checks():
    coach, athlete, parent, unlinked, other, former = map(login, range(1, 7))
    fixture_course = str(UUID(int=8910))
    course = dict(p_team_id=TEAM, p_course_id=fixture_course, p_name="架空の追加コース", p_monthly_fee=15000)
    read = dict(p_team_id=TEAM, p_athlete_id=B)
    change = dict(**read, p_course_id=fixture_course, p_payment_method="cash")
    for denied in (None, athlete, parent, unlinked, other, former):
        assert rpc("create_fee_course_v1", denied, **course)[0] in (401, 403)
        assert rpc("get_fee_enrollment_v1", denied, **read)[0] in (401, 403)
        assert rpc("save_fee_enrollment_v1", denied, **change, p_expected=None)[0] in (401, 403)
    new = dict(id=fixture_course, name=course["p_name"], monthly_fee=15000)
    assert rpc("create_fee_course_v1", coach, **course) == (200, new)
    assert rpc("create_fee_course_v1", coach, **course) == (200, new)
    old_code, old = rpc("get_fee_enrollment_v1", coach, **read)
    assert old_code == 200 and old["course_id"] == WEEKLY, old
    historic = billing_months()[0]
    old_bills = bills(parent, B, historic)
    updated = dict(course_id=fixture_course, payment_method="cash", discount_amount=old["discount_amount"])
    assert rpc("save_fee_enrollment_v1", coach, **change, p_expected=old) == (200, updated)
    stale_code, stale = rpc("save_fee_enrollment_v1", coach, **change, p_expected=old)
    assert stale_code == 409 and stale["code"] == "PT409"
    assert rpc("get_fee_enrollment_v1", coach, **read) == (200, updated)
    future = month_ahead(9)
    assert bills(parent, B, future) == (200, [])
    code, plan = preview(coach, future)
    assert code == 200 and plan["new_count"] == 2
    code, receipt_result = confirm_issue(coach, future, plan["snapshot"], str(UUID(int=8911)))
    assert code == 200 and receipt_result["issued_count"] == 2
    assert bills(parent, B, future) == (200, [dict(
        expected(future, 15000, 0, "cash"), discount_amount=old["discount_amount"],
        amount=15000-old["discount_amount"])])
    assert bills(parent, B, historic) == old_bills
    assert bills(parent, A, future) == (200, [])
    print("Course onboarding: current coach only; exact read/write; linked parent sees new bill and unchanged history")


if __name__ == "__main__":
    if sys.argv[1] == "billing-months":
        print(*(month.isoformat() for month in billing_months()))
    elif sys.argv[1] == "enrollment":
        enrollment_checks()
    else:
        sibling_checks(sys.argv[1])
