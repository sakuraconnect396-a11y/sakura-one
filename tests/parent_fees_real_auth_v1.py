"""Contract for the parent panel's exact GET using isolated GoTrue and PostgREST."""
import json
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, Request, build_opener

AUTH = "http://127.0.0.1:9999"
API = "http://127.0.0.1:3000"
CLIENT = build_opener(ProxyHandler({}))
TEAM = "00000000-0000-0000-0000-000000000001"
OTHER_TEAM = "00000000-0000-0000-0000-000000000002"
FEE = "90000000-0000-0000-0000-000000000001"
FIELDS = "billing_month,amount,payment_method,due_date,payment_status"
BANK = dict(billing_month="2026-12-01", amount=12000, payment_method="bank",
            due_date="2026-11-30", payment_status="unpaid")
CASH = dict(billing_month="2026-12-01", amount=0, payment_method="cash",
            due_date=None, payment_status="waived")


def call(url, token=None, payload=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(url, headers=headers, data=None if payload is None else json.dumps(payload).encode())
    try:
        response = CLIENT.open(req, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        body = response.read()
        return response.status, json.loads(body) if body else None


def login(number):
    code, auth = call(AUTH + "/token?grant_type=password", payload={
        "email": f"fees-test-{number}@example.invalid", "password": "synthetic-fees-password",
    })
    assert code == 200, ("fixture login", number, code)
    return auth["access_token"]


def fees(token, student=1, team=TEAM, *, legacy_bill_only=False):
    query = dict(team_id="eq." + team, athlete_id=f"eq.20000000-0000-0000-0000-{student:012}",
                 select=FIELDS, order="billing_month.desc", limit=24)
    if legacy_bill_only:
        query["billing_month"] = "eq.2026-12-01"
    return call(API + "/monthly_fees?" + urlencode(query), token)


def confirm(token):
    return call(API + "/rpc/confirm_monthly_fees", token, dict(p_team_id=TEAM, p_fee_ids=[FEE]))


def cancel(token):
    return call(API + "/rpc/cancel_fee_confirmation", token, dict(p_team_id=TEAM, p_fee_id=FEE))


def wait_for_api(parent):
    for _ in range(20):
        try:
            if fees(parent)[0] == 200:
                return
        except URLError:
            pass
        time.sleep(1)
    raise AssertionError("Local catalog not available")


def main():
    phase = sys.argv[1]
    assert phase in ("before-revocation", "after-revocation")
    parent = login(3)
    wait_for_api(parent)
    if phase == "after-revocation":
        old_coach = login(6)
        assert fees(parent, legacy_bill_only=True) == (200, [])
        assert fees(parent, 2, legacy_bill_only=True) == (200, [CASH])
        assert fees(old_coach) == (200, [])
        assert confirm(old_coach)[0] == 403
        assert cancel(old_coach)[0] == 403
        assert fees(login(1), legacy_bill_only=True) == (200, [BANK])
        print("Link removal hides only the unlinked invoice; revoked coach cannot read or confirm")
        return

    coach, athlete, unlinked, other_coach = map(login, (1, 2, 4, 5))
    assert fees(parent) == (200, [BANK])
    assert fees(parent, 2) == (200, [CASH])
    assert fees(parent, 3) == (200, [])
    assert fees(parent, 4, OTHER_TEAM) == (200, [])
    assert fees(unlinked) == (200, [])
    assert fees(other_coach) == (200, [])
    assert fees(other_coach, 4, OTHER_TEAM)[1][0]["amount"] == 8000
    assert fees(None)[0] in (401, 403)
    # Preserve the catalog's existing athlete self-read; never allow writes or sibling reads.
    assert fees(athlete) == (200, [BANK])
    assert fees(athlete, 2) == (200, [])
    for read_only in (parent, athlete, unlinked, other_coach, None):
        assert confirm(read_only)[0] in (401, 403)
        assert cancel(read_only)[0] in (401, 403)
    assert confirm(coach) == (200, 1)
    assert fees(parent) == (200, [dict(BANK, payment_status="paid")])
    assert fees(parent, 2) == (200, [CASH])
    assert confirm(coach) == (200, 0)
    assert cancel(coach) == (200, True)
    assert fees(parent) == (200, [BANK])
    assert cancel(coach) == (200, False)
    assert fees(parent, 2) == (200, [CASH])
    assert fees(login(6)) == (200, [BANK])
    print("Coach confirm/cancel visible on independent guardian GET; sibling, waived and tenant isolation retained")


if __name__ == "__main__":
    main()
