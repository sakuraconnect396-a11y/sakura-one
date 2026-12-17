"""Run as a non-root user with PostgreSQL tools on PATH and psycopg 3."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from unittest import TestCase

import psycopg

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()
team = '00000000-0000-0000-0000-000000000001'
coach = '10000000-0000-0000-0000-000000000001'
backup = '10000000-0000-0000-0000-000000000004'
fees = [f'90000000-0000-0000-0000-00000000000{i}' for i in (1, 2)]
receipts = """select payment_status, paid_at, confirmed_by::text
              from public.monthly_fees order by id"""


def seed(db):
    for path in ('tests/fixtures/legacy_catalog_platform.sql',
                 'tests/fixtures/legacy_catalog_schema.sql',
                 'tests/recovery_existing_rows.sql',
                 'drafts/fee_confirmation_guard_052.sql'):
        # Same as the PGlite fixture. UUID generation is built in.
        db.execute((ROOT / path).read_text().replace(
            'create extension pgcrypto with schema extensions;', ''))
    db.execute("insert into public.team_members(team_id,user_id,role) values (%s,%s,'coach')",
               (team, backup))
    db.execute("""insert into public.athletes(id,team_id,status,name,event,grade)
        values ('20000000-0000-0000-0000-000000000002',%s,'active','Synthetic B','100m','中1')""",
               (team,))
    db.execute("""insert into public.monthly_fees
        (id,team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,payment_method)
        select (array[%s,%s]::uuid[])[row_number() over(order by id)],team_id,id,
               '2099-01-01','Fixture',12000,0,'bank' from public.athletes where team_id=%s""",
               (*fees, team))


def begin_as(db, actor):
    db.execute("begin")
    db.execute("set local role authenticated")
    db.execute("select set_config('request.jwt.claim.sub',%s,true)", (actor,))


def confirm(db, actor, ids):
    begin_as(db, actor)
    return db.execute("select public.confirm_monthly_fees(%s,%s::uuid[])",
                      (team, ids)).fetchone()[0]


def blocked_confirmation(first, second, rollback):
    return wait_for_lock(first, second, rollback, lambda: confirm(second, backup, fees[::-1]))


def wait_for_lock(first, second, rollback, action, *, while_blocked=None):
    pid = second.info.backend_pid
    with ThreadPoolExecutor(1) as pool:
        pending = pool.submit(action)
        try:
            deadline = monotonic() + 5
            while not first.execute("select pg_backend_pid() = any(pg_blocking_pids(%s))",
                                    (pid,)).fetchone()[0]:
                if pending.done():
                    raise AssertionError(f'Unexpected early result: {pending.result()}')
                check.assertLess(monotonic(), deadline, 'No observed lock wait')
                sleep(.02)
            if while_blocked is not None:
                while_blocked()
        finally:
            first.execute('rollback' if rollback else 'commit')
        return pending.result()


def changed_method(first, second):
    # A stale pre-lock validation would allow a mixed batch after the wait.
    first.execute('begin')
    first.execute("update public.monthly_fees set payment_method='cash' where id=%s", (fees[1],))
    with check.assertRaisesRegex(psycopg.errors.RaiseException, 'Payment method or month mismatch'):
        blocked_confirmation(first, second, False)
    second.execute('rollback')
    check.assertEqual(first.execute(receipts).fetchall(), [('unpaid', None, None)] * 2)
    print('PASS method change while waiting rejects entire batch')


def race(first, second, rollback):
    check.assertEqual(confirm(first, coach, fees), 2)
    original = first.execute(receipts).fetchall()
    count = blocked_confirmation(first, second, rollback)
    check.assertEqual(count, 2 if rollback else 0)
    second.execute('commit')
    saved = first.execute(receipts).fetchall()
    check.assertEqual(len(saved), 2)
    for status, paid, actor in saved:
        check.assertEqual(status, 'paid')
        check.assertIsNotNone(paid)
        check.assertEqual(actor, backup if rollback else coach)
    if not rollback:
        check.assertEqual(saved, original)
    print('PASS blocked retry after', 'rollback' if rollback else 'commit')
    return saved


def revoked_coach(first, second):
    def cancel(db, actor):
        begin_as(db, actor)
        return db.execute('select public.cancel_fee_confirmation(%s,%s)', (team, fees[0])).fetchone()[0]

    for action in ('confirm', 'cancel'):
        if action == 'cancel':
            check.assertEqual(confirm(first, coach, fees), 2)
            first.execute('commit')
        before = first.execute(receipts).fetchall()
        first.execute('begin')
        first.execute('select id from public.monthly_fees where id=%s for update', (fees[0],))
        first.execute("delete from public.team_members where team_id=%s and user_id=%s and role='coach'",
                      (team, backup))
        with check.assertRaises(psycopg.errors.InsufficientPrivilege):
            wait_for_lock(first, second, False, lambda:
                          confirm(second, backup, fees) if action == 'confirm' else cancel(second, backup))
        second.execute('rollback')
        check.assertEqual(first.execute(receipts).fetchall(), before)
        first.execute("insert into public.team_members(team_id,user_id,role) values (%s,%s,'coach')",
                      (team, backup))
        print('PASS revoked coach cannot', action, 'after waiting')
    check.assertTrue(cancel(first, coach))
    first.execute('commit')
    check.assertFalse(cancel(second, backup))
    second.execute('commit')
    check.assertEqual(first.execute(receipts).fetchall(), [('unpaid', None, None), before[1]])
    print('PASS cancellation retry preserves the other receipt')


def rehearse(directory):
    def connect(name):
        return psycopg.connect(host=directory, port=5432, user='postgres', dbname=name,
                               autocommit=True, options='-c statement_timeout=10000')

    with connect('postgres') as admin:
        for name in ('aborted', 'restored'):
            admin.execute(f'create database {name}')
        with connect('aborted') as db:
            seed(db)
        admin.execute('create database committed template aborted')
        admin.execute('create database mixed template aborted')
        admin.execute('create database revoked template aborted')
    with connect('revoked') as first, connect('revoked') as second:
        revoked_coach(first, second)
    with connect('mixed') as first, connect('mixed') as second:
        changed_method(first, second)
    for name in ('aborted', 'committed'):
        with connect(name) as first, connect(name) as second:
            expected = race(first, second, name == 'aborted')
    archive = directory + '/fees.dump'
    args = ['-h', directory, '-p', '5432', '-U', 'postgres']
    run(['pg_dump', *args, '-Fc', '-f', archive, 'committed'], check=True)
    run(['pg_restore', *args, '-1', '-d', 'restored', archive], check=True)
    with connect('restored') as db:
        check.assertEqual(db.execute(receipts).fetchall(), expected)
        check.assertEqual(confirm(db, backup, fees), 0)
        db.execute('commit')
        check.assertEqual(db.execute(receipts).fetchall(), expected)
    print('PASS restored receipts and retry')


def isolated_cluster(run_tests):
    with TemporaryDirectory(prefix='fees-', dir='/tmp') as tmp:
        data = tmp + '/data'
        run(['initdb', '-D', data, '-U', 'postgres', '-A', 'trust', '-E', 'UTF8',
             '--no-locale'], check=True, capture_output=True)
        ctl = ['pg_ctl', '-D', data, '-w']
        run([*ctl, '-o', f"-h '' -k {tmp} -p 5432", 'start'], check=True)
        try:
            run_tests(tmp)
        finally:
            run([*ctl, '-m', 'fast', 'stop'], check=True)


if __name__ == '__main__':
    isolated_cluster(rehearse)
