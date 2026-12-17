"""Compete for a single synthetic invite using two real PostgreSQL sessions."""
from uuid import uuid4

import psycopg

from fee_concurrency_v1 import ROOT, check, coach, isolated_cluster, team, wait_for_lock


def seed(db):
    for path in ('tests/fixtures/legacy_catalog_platform.sql',
                 'tests/fixtures/legacy_catalog_schema.sql',
                 'tests/recovery_existing_rows.sql', 'drafts/invite_expiry_v1.sql'):
        db.execute((ROOT / path).read_text().replace(
            'create extension pgcrypto with schema extensions;', ''))


def authenticate(db, actor):
    db.execute('begin')
    db.execute('set local role authenticated')
    db.execute("select set_config('request.jwt.claim.sub',%s,true)", (str(actor),))


def accept(db, actor, code):
    authenticate(db, actor)
    return str(db.execute('select public.accept_invite(%s)', (code,)).fetchone()[0])


def race(first, second, role, action, rollback):
    athlete, early, late = uuid4(), uuid4(), uuid4()
    first.execute('insert into auth.users(id) values (%s),(%s)', (early, late))
    first.execute("""insert into public.athletes(id,team_id,status,name)
                     values (%s,%s,'active','Fixture')""", (athlete, team))
    authenticate(first, coach)
    def issue():
        return first.execute('select public.create_invite(%s,%s,%s)',
                             (team, athlete, role)).fetchone()[0]

    code = issue()
    competing_code = issue() if action == 'second_code' else code
    first.execute('commit')

    if action == 'revoke':
        authenticate(first, coach)
        check.assertTrue(first.execute('select public.revoke_invite(%s)', (code,)).fetchone()[0])
    elif action == 'pause':
        first.execute('begin')
        first.execute("update public.athletes set status='paused' where id=%s", (athlete,))
    else:
        check.assertEqual(accept(first, early, code), team)

    def compete():
        return wait_for_lock(first, second, rollback, lambda: accept(second, late, competing_code))

    if rollback:
        check.assertEqual(compete(), team)
        second.execute('commit')
        winner = late
    else:
        reason = {'pause': 'Athlete unavailable', 'second_code': 'Already linked'}
        with check.assertRaisesRegex(psycopg.errors.RaiseException, reason.get(action, 'Invite unavailable')):
            compete()
        second.execute('rollback')
        winner = early if action in ('accept', 'second_code') else None

    for candidate in {code, competing_code}:
        invite = first.execute("""select used_by,used_at is not null,revoked_at is not null
                                  from public.team_invites where code=%s""", (candidate,)).fetchone()
        used_by = winner if candidate == (competing_code if rollback else code) else None
        check.assertEqual(invite, (used_by, used_by is not None, action == 'revoke' and not rollback))
    members = first.execute("""select user_id,role from public.team_members
                               where team_id=%s and user_id in (%s,%s)""",
                            (team, early, late)).fetchall()
    check.assertEqual(members, [(winner, role)] if winner else [])
    parents = first.execute('select parent_user_id from public.parent_links where athlete_id=%s',
                            (athlete,)).fetchall()
    check.assertEqual(parents, [(winner,)] if winner and role == 'parent' else [])
    owner = first.execute('select user_id from public.athletes where id=%s', (athlete,)).fetchone()
    check.assertEqual(owner, (winner if role == 'athlete' else None,))
    print('PASS', role, action, 'rollback' if rollback else 'commit')


def issuance_after_status_change(first, second, status, rollback):
    athlete = uuid4()
    first.execute("insert into public.athletes(id,team_id,status,name) values (%s,%s,'active','Fixture')",
                  (athlete, team))
    first.execute('begin')
    first.execute('update public.athletes set status=%s where id=%s', (status, athlete))

    def issue():
        authenticate(second, coach)
        return second.execute("select public.create_invite(%s,%s,'parent')", (team, athlete)).fetchone()[0]

    if rollback:
        check.assertIsNotNone(wait_for_lock(first, second, True, issue))
        second.execute('commit')
    else:
        with check.assertRaisesRegex(psycopg.errors.RaiseException, 'Invalid athlete'):
            wait_for_lock(first, second, False, issue)
        second.execute('rollback')
    check.assertEqual(first.execute('select count(*) from public.team_invites where athlete_id=%s',
                                    (athlete,)).fetchone()[0], int(rollback))
    print('PASS issuing during', status, 'rollback' if rollback else 'commit')


def status_and_invite_lock_order(first, second, role, rollback):
    athlete, receiver = uuid4(), uuid4()
    first.execute('insert into auth.users(id) values (%s)', (receiver,))
    first.execute("insert into public.athletes(id,team_id,status,name) values (%s,%s,'active','Fixture')",
                  (athlete, team))
    authenticate(first, coach)
    code = first.execute('select public.create_invite(%s,%s,%s)', (team, athlete, role)).fetchone()[0]
    first.execute('commit')
    first.execute('begin')
    first.execute("update public.athletes set status='graduated' where id=%s", (athlete,))

    def retire_invite():
        # Athlete and invite can be changed together, even with a redemption already queued.
        changed = first.execute("update public.team_invites set revoked_at=now() where code=%s", (code,))
        check.assertEqual(changed.rowcount, 1)

    def compete():
        return wait_for_lock(first, second, rollback, lambda: accept(second, receiver, code),
                             while_blocked=retire_invite)

    if rollback:
        check.assertEqual(compete(), team)
        second.execute('commit')
    else:
        with check.assertRaisesRegex(psycopg.errors.RaiseException, 'Athlete unavailable'):
            compete()
        second.execute('rollback')
    check.assertEqual(first.execute('select used_by, revoked_at is not null from public.team_invites where code=%s',
                                    (code,)).fetchone(), (receiver if rollback else None, not rollback))
    check.assertEqual(first.execute('select role from public.team_members where team_id=%s and user_id=%s',
                                    (team, receiver)).fetchall(), [(role,)] if rollback else [])
    print('PASS athlete then invite lock order', role, 'rollback' if rollback else 'commit')


def issuance_after_coach_removal(first, second):
    athlete = uuid4()
    first.execute("insert into public.athletes(id,team_id,status,name) values (%s,%s,'active','Fixture')",
                  (athlete, team))
    first.execute('begin')
    first.execute('select id from public.athletes where id=%s for update', (athlete,))
    first.execute('delete from public.team_members where team_id=%s and user_id=%s', (team, coach))

    def issue():
        authenticate(second, coach)
        return second.execute("select public.create_invite(%s,%s,'parent')", (team, athlete)).fetchone()

    with check.assertRaisesRegex(psycopg.errors.RaiseException, 'Access denied'):
        wait_for_lock(first, second, False, issue)
    second.execute('rollback')
    check.assertEqual(first.execute('select count(*) from public.team_invites where athlete_id=%s',
                                    (athlete,)).fetchone()[0], 0)
    print('PASS no invite from removed coach after waiting')


def rehearse(directory):
    def connect():
        return psycopg.connect(host=directory, port=5432, user='postgres', dbname='postgres',
                               autocommit=True, options='-c statement_timeout=10000')

    with connect() as first, connect() as second:
        seed(first)
        for role in ('athlete', 'parent'):
            actions = ['accept', 'revoke', 'pause']
            if role == 'athlete':
                actions.append('second_code')
            for action in actions:
                for rollback in (False, True):
                    race(first, second, role, action, rollback)
            for rollback in (False, True):
                status_and_invite_lock_order(first, second, role, rollback)
        for status in ('paused', 'graduated', 'withdrawn'):
            for rollback in (False, True):
                issuance_after_status_change(first, second, status, rollback)
        issuance_after_coach_removal(first, second)


if __name__ == '__main__':
    isolated_cluster(rehearse)
