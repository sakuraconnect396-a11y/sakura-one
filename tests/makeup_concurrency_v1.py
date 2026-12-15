"""Check makeup decisions on two connections in a disposable PostgreSQL cluster."""
import psycopg
from fee_concurrency_v1 import ROOT, check, isolated_cluster, wait_for_lock

team = '10000000-0000-0000-0000-000000000001'
athlete = '20000000-0000-0000-0000-000000000001'
source = '30000000-0000-0000-0000-000000000001'
target = '30000000-0000-0000-0000-000000000002'


def begin(db, user):
    db.execute('begin')
    db.execute('set local role authenticated')
    db.execute("select set_config('request.jwt.claim.sub',%s,true)",
               (f'00000000-0000-0000-0000-{user:012}',))


def submit(db):
    begin(db, 3)
    return db.execute('select public.submit_makeup_request(%s,%s,%s,%s)',
                      (team, athlete, source, target)).fetchone()[0]


def decide(db, request, approve):
    begin(db, 1)
    return db.execute('select public.decide_makeup_request(%s,%s,%s)',
                      (team, request, approve)).fetchone()[0]


def race(first, second, change, action, expected):
    first.execute('begin')
    first.execute(change)
    try:
        with check.assertRaisesRegex(psycopg.errors.RaiseException, expected):
            wait_for_lock(first, second, False, action)
    finally:
        second.execute('rollback')


def rehearse(directory):
    def connect():
        return psycopg.connect(host=directory, port=5432, user='postgres', dbname='postgres',
                               autocommit=True, options='-c statement_timeout=10000')

    with connect() as first, connect() as second:
        for file in ('tests/makeup_fixture.sql', 'drafts/makeup_requests_schema.sql',
                     'drafts/makeup_request_submit.sql', 'drafts/makeup_request_decide.sql'):
            first.execute((ROOT / file).read_text())
        seed = (ROOT / 'tests/makeup_checks.sql').read_text().split('set role authenticated;', 1)[0]
        first.execute(seed.removeprefix('\\set ON_ERROR_STOP on'))
        for role in ('anon', 'authenticated'):
            check.assertFalse(first.execute(
                "select has_function_privilege(%s, 'sakura_private.check_makeup_events(uuid,uuid,uuid,uuid)', 'execute')",
                (role,)).fetchone()[0])
        print('PASS internal event validation is not directly callable')
        lock = 'select * from public.event_attendance for update; '
        race(first, second, lock+'delete from public.parent_links', lambda: submit(second), 'Access denied')
        check.assertEqual(first.execute('select count(*) from public.makeup_requests').fetchone(), (0,))
        check.assertEqual(first.execute('select count(*) from public.notifications').fetchone(), (0,))
        print('PASS parent unlinked during submission')
        first.execute("insert into public.parent_links values(%s,%s,'00000000-0000-0000-0000-000000000003')",
                      (team, athlete))
        race(first, second, lock+f"update public.team_events set cancelled=true where id='{source}'",
             lambda: submit(second), 'Absence required')
        check.assertEqual(first.execute('select count(*) from public.makeup_requests').fetchone(), (0,))
        check.assertEqual(first.execute('select count(*) from public.notifications').fetchone(), (0,))
        print('PASS source practice cancelled during submission')
        first.execute('update public.team_events set cancelled=false where id=%s', (source,))
        # Non-key updates can commit even after the request's foreign key checks.
        gate = 'lock table public.notifications in share mode; '
        for event, error in [(source, 'Absence required'), (target, 'Invalid target')]:
            race(first, second, gate+f"update public.team_events set cancelled=true where id='{event}'",
                 lambda: submit(second), error)
            check.assertEqual(first.execute('select count(*) from public.makeup_requests').fetchone(), (0,))
            check.assertEqual(first.execute('select count(*) from public.notifications').fetchone(), (0,))
            first.execute('update public.team_events set cancelled=false where id=%s', (event,))
        print('PASS either practice cancelled during notification write')
        race(first, second, gate+f"insert into public.event_attendance values "
             f"('{team}','{target}','{athlete}','attending',null)",
             lambda: submit(second), 'Already assigned to target')
        check.assertEqual(first.execute('select count(*) from public.makeup_requests').fetchone(), (0,))
        check.assertEqual(first.execute('select count(*) from public.notifications').fetchone(), (0,))
        first.execute('delete from public.event_attendance where event_id=%s', (target,))
        print('PASS target assigned during notification write')
        request = submit(first)
        with check.assertRaises(psycopg.errors.UniqueViolation):
            wait_for_lock(first, second, False, lambda: submit(second))
        second.execute('rollback')
        check.assertEqual(first.execute('select count(*) from public.notifications').fetchone(), (1,))
        print('PASS concurrent duplicate submission')
        race(first, second, """select * from public.makeup_requests for update;
             delete from public.team_members where role='coach'""",
             lambda: decide(second, request, True), 'Access denied')
        check.assertEqual(first.execute('select status from public.makeup_requests').fetchall(), [('pending',)])
        check.assertEqual(first.execute('select count(*) from public.event_attendance').fetchone(), (1,))
        print('PASS coach removed during approval')
        first.execute("insert into public.team_members values(%s,'00000000-0000-0000-0000-000000000001','coach')",
                      (team,))
        check.assertEqual(decide(first, request, True), 'approved')
        with check.assertRaisesRegex(psycopg.errors.RaiseException, 'No pending request'):
            wait_for_lock(first, second, False, lambda: decide(second, request, False))
        second.execute('rollback')
        check.assertEqual(first.execute('select status from public.makeup_requests').fetchall(), [('approved',)])
        check.assertEqual(first.execute('select status from public.event_attendance where event_id=%s',
                                       (target,)).fetchall(), [('attending',)])
        check.assertEqual(first.execute('select count(*) from public.notifications').fetchone(), (3,))
        print('PASS conflicting coach decisions')


if __name__ == '__main__':
    isolated_cluster(rehearse)
