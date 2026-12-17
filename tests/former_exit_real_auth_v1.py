"""Disposable GoTrue/PostgREST exit confirmation with fictional records only."""
import json
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener
from uuid import UUID

AUTH = 'http://127.0.0.1:9999'
API = 'http://127.0.0.1:3000'
TEAM = '00000000-0000-0000-0000-000000000098'
ATHLETE = '20000000-0000-0000-0000-000000000098'
SIBLING = '20000000-0000-0000-0000-000000000099'
OPENER = build_opener(ProxyHandler({}))


def exchange(url, payload=None, token=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    body = None if payload is None else json.dumps(payload).encode()
    try:
        response = OPENER.open(Request(url, data=body, headers=headers), timeout=5)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


def login(role):
    code, result = exchange(AUTH + '/token?grant_type=password', {
        'email': f'diary-role-{role}@example.invalid', 'password': 'diary-fixture-password',
    })
    assert code == 200, ('fixture login', role, code)
    return result['access_token']


def rpc(name, payload, token):
    return exchange(API + '/rpc/' + name, payload, token)


def denied(name, payload, token, expected=(401, 403)):
    code, _ = rpc(name, payload, token)
    assert code in expected, (name, code)


mode = sys.argv[1] if len(sys.argv) == 2 else 'standalone'
assert mode in ('standalone', 'before-browser', 'after-browser')
if mode != 'after-browser':
    coach, athlete, parent, outsider, second_coach = map(login, (1, 2, 3, 4, 5))
    prepare, confirm = 'fixture_prepare_exit_v1', 'fixture_confirm_exit_v1'
    target = dict(p_team=TEAM, p_athlete=ATHLETE, p_status='graduated')
    for _ in range(12):
        try:
            status, prepared = rpc(prepare, target, coach)
            if status == 200:
                break
            assert status in (404, 503), ('prepare', status, (prepared or {}).get('code'))
        except URLError:
            pass
        time.sleep(1)
    else:
        raise AssertionError('Fixture schema unavailable after reload')

    assert set(prepared) == {'ticket', 'expires_at', 'impact'}
    assert UUID(prepared['ticket']).version == 4
    assert prepared['impact']['current_status'] == 'active'
    assert prepared['impact']['requested_status'] == 'graduated'
    assert prepared['impact']['guardian_links'] == 1
    assert prepared['impact']['guardians_with_other_enrolled_athletes'] == 1
    assert prepared['impact']['pending_invites'] == 1
    proof = dict(p_ticket=prepared['ticket'])
    for other in (athlete, parent, outsider, second_coach, None):
        denied(prepare, target, other)
        denied(confirm, proof, other)
    denied(prepare, dict(target, p_athlete=SIBLING), coach)
    denied(confirm, dict(proof, p_status='withdrawn'), coach, expected=(404,))
    denied('confirm_former_athlete_exit_ticket_v1', proof, coach, expected=(404,))

    if mode == 'before-browser':
        print('Real GoTrue/PostgREST: representative-only preview and write guards PASS')
        sys.exit(0)
    code, decision = rpc(confirm, proof, coach)
    assert code == 200 and decision == {
        'status': 'graduated', 'already_applied': False, 'guardian_links_removed': 1,
        'pending_invites_revoked': 1,
    }
    assert rpc(confirm, proof, coach) == (200, {'status': 'graduated', 'already_applied': True})
else:
    athlete, parent = map(login, (2, 3))

code, links = exchange(API + f'/parent_links?team_id=eq.{TEAM}&select=athlete_id', token=parent)
assert code == 200 and links == [{'athlete_id': SIBLING}]
code, records = rpc('former_athlete_archive_v1', {
    'p_kind': 'diary', 'p_team': TEAM, 'p_athlete': ATHLETE,
}, athlete)
assert code == 200 and [row['detail'] for row in records] == ['Synthetic Exit REST Diary']
print('Real GoTrue/PostgREST: sibling link and personal diary retained after reviewed exit PASS')
