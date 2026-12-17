"""Fictional siblings leaving concurrently in disposable native PostgreSQL."""
from uuid import uuid4

import psycopg
from psycopg.types.json import Jsonb

from fee_concurrency_v1 import ROOT, check, coach, isolated_cluster, team, wait_for_lock

GUARDIAN = '10000000-0000-0000-0000-000000000003'
OTHER_TEAM = '00000000-0000-0000-0000-000000000002'
OTHER_COACH = '10000000-0000-0000-0000-000000000005'


def seed(db):
    paths = ('tests/fixtures/legacy_catalog_platform.sql',
             'tests/fixtures/legacy_catalog_schema.sql',
             'tests/recovery_existing_rows.sql',
             'drafts/invite_expiry_v1.sql',
             'drafts/former_athlete_exit_preview_v1.sql',
             'drafts/former_athlete_exit_rehearsal_v1.sql',
             'drafts/former_athlete_exit_ticket_rehearsal_v1.sql',
             'drafts/former_athlete_team_access_rehearsal_v1.sql')
    for path in paths:
        if path == 'drafts/former_athlete_exit_preview_v1.sql':
            db.execute('create schema if not exists private')
        db.execute((ROOT / path).read_text().replace(
            'create extension pgcrypto with schema extensions;', ''))


def add_athlete(db, club, status):
    athlete = uuid4()
    db.execute('insert into public.athletes(id,team_id,status,name) values (%s,%s,%s,%s)',
               (athlete, club, status, 'Synthetic sibling'))
    db.execute('insert into public.parent_links(team_id,athlete_id,parent_user_id) values (%s,%s,%s)',
               (club, athlete, GUARDIAN))
    return athlete


def set_actor(db, actor):
    db.execute("select set_config('request.jwt.claim.sub',%s,true)", (actor,))


def review(db, club, athlete, action):
    return db.execute('select private.former_athlete_exit_review_v1(%s,%s,%s)',
                      (club, athlete, action)).fetchone()[0]


def apply(db, club, athlete, action, request, proof):
    return db.execute('select private.rehearse_former_athlete_exit_v1(%s,%s,%s,%s,%s)',
                      (club, athlete, action, request, Jsonb(proof))).fetchone()[0]


def race(first, second, rollback):
    # Only the supplied pair shares this parent in the source club.
    first.execute('delete from public.parent_links where team_id=%s and parent_user_id=%s',
                  (team, GUARDIAN))
    a = add_athlete(first, team, 'active')
    b = add_athlete(first, team, 'paused')
    z = add_athlete(first, OTHER_TEAM, 'active')
    b_request = uuid4()
    second.execute("set statement_timeout='8s'")
    second.execute('begin')
    set_actor(second, coach)
    before = review(second, team, b, 'withdrawn')
    check.assertEqual(before['impact']['guardians_with_other_enrolled_athletes'], 1)
    second.execute('commit')

    first.execute('begin')
    set_actor(first, coach)
    first_proof = review(first, team, a, 'graduated')
    check.assertEqual(apply(first, team, a, 'graduated', uuid4(), first_proof)['status'],
                      'graduated')
    # Different club must not have to wait for or inherit the first team's decision.
    second.execute('begin')
    set_actor(second, OTHER_COACH)
    check.assertEqual(apply(second, OTHER_TEAM, z, 'withdrawn', uuid4(),
                            review(second, OTHER_TEAM, z, 'withdrawn'))['status'],
                      'withdrawn')
    second.execute('commit')

    def confirm_sibling():
        second.execute('begin')
        set_actor(second, coach)
        return apply(second, team, b, 'withdrawn', b_request, before)

    if rollback:
        outcome = wait_for_lock(first, second, True, confirm_sibling)
        check.assertEqual(outcome['status'], 'withdrawn')
    else:
        with check.assertRaisesRegex(psycopg.errors.SerializationFailure, 'impact changed'):
            wait_for_lock(first, second, False, confirm_sibling)
        second.execute('rollback')
        check.assertEqual(first.execute(
            'select status from public.athletes where id=%s', (b,)).fetchone(), ('paused',))
        check.assertEqual(first.execute(
            'select count(*) from public.parent_links where athlete_id=%s', (b,)).fetchone(), (1,))
        check.assertEqual(first.execute(
            'select count(*) from private.former_athlete_exit_receipts_v1 where request_id=%s',
            (b_request,)).fetchone(), (0,))
        second.execute('begin')
        set_actor(second, coach)
        refreshed = review(second, team, b, 'withdrawn')
        check.assertEqual(refreshed['impact']['guardians_with_other_enrolled_athletes'], 0)
        check.assertEqual(apply(second, team, b, 'withdrawn', b_request, refreshed)['status'],
                          'withdrawn')
    second.execute('commit')
    first.execute('begin')
    set_actor(first, GUARDIAN)
    check.assertEqual(first.execute('select public.is_team_member(%s)', (team,)).fetchone(),
                      (rollback,))
    first.execute('commit')
    print('PASS sibling exit after first transaction', 'rollback' if rollback else 'commit')


def confirm_same_ticket(first, second, rollback):
    athlete = add_athlete(first, team, 'active')
    first.execute('begin')
    set_actor(first, coach)
    prepared = first.execute(
        "select private.prepare_former_athlete_exit_ticket_v1(%s,%s,'withdrawn')",
        (team, athlete)).fetchone()[0]
    first.execute('commit')
    ticket = prepared['ticket']

    def confirm(db):
        return db.execute('select private.confirm_former_athlete_exit_ticket_v1(%s)',
                          (ticket,)).fetchone()[0]

    first.execute('begin')
    set_actor(first, coach)
    check.assertFalse(confirm(first)['already_applied'])

    def retry():
        second.execute('begin')
        set_actor(second, coach)
        return confirm(second)

    result = wait_for_lock(first, second, rollback, retry)
    check.assertEqual(result['status'], 'withdrawn')
    check.assertEqual(result['already_applied'], not rollback)
    second.execute('commit')
    check.assertEqual(first.execute(
        'select count(*) from private.former_athlete_exit_receipts_v1 where request_id=%s',
        (ticket,)).fetchone(), (1,))
    check.assertEqual(first.execute(
        'select status from public.athletes where id=%s', (athlete,)).fetchone(), ('withdrawn',))
    print('PASS concurrent confirmation of same review after', 'rollback' if rollback else 'commit')


def repeatable_read_is_rejected(db):
    athlete = add_athlete(db, team, 'active')
    db.execute('begin isolation level repeatable read')
    set_actor(db, coach)
    proof = review(db, team, athlete, 'graduated')
    with check.assertRaisesRegex(psycopg.errors.InvalidTransactionState, 'requires read committed'):
        apply(db, team, athlete, 'graduated', uuid4(), proof)
    db.execute('rollback')


def rehearse(directory):
    def connect():
        return psycopg.connect(host=directory, port=5432, user='postgres',
                               dbname='postgres', autocommit=True,
                               options='-c statement_timeout=10000')

    with connect() as first, connect() as second:
        seed(first)
        race(first, second, False)
        race(first, second, True)
        confirm_same_ticket(first, second, False)
        confirm_same_ticket(first, second, True)
        repeatable_read_is_rejected(first)


if __name__ == '__main__':
    isolated_cluster(rehearse)
