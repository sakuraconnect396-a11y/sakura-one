"""Two synthetic workers compete for a single send ticket. No provider or endpoint."""
import psycopg
from fee_concurrency_v1 import ROOT, check, isolated_cluster, wait_for_lock


def seed(db):
    for path in ('tests/fixtures/legacy_catalog_platform.sql',
                 'tests/fixtures/legacy_catalog_schema.sql',
                 'tests/fixtures/legacy_table_grants_v1.sql',
                 'tests/recovery_existing_rows.sql', 'drafts/team_polls_052.sql',
                 'tests/fixtures/legacy_album_v1.sql', 'drafts/legacy_room_access_v1.sql',
                 'drafts/legacy_notice_access_v1.sql', 'tests/fixtures/legacy_push_v1.sql',
                 'drafts/legacy_push_guard_v1.sql'):
        db.execute((ROOT / path).read_text().replace(
            'create extension pgcrypto with schema extensions;', ''))


def race(first, second, rollback):
    first.execute("""
        do $$
        declare
          recipient uuid := '10000000-0000-0000-0000-000000000002';
          notice uuid := gen_random_uuid();
          sub uuid := gen_random_uuid();
        begin
          insert into public.notifications(id,team_id,user_id,notification_type,title,body)
          values(notice,'00000000-0000-0000-0000-000000000001',recipient,'system','Fixture','Fixture');
          insert into public.push_subscriptions values(sub,recipient,true);
          insert into public.push_delivery_queue(notification_id,subscription_id) values(notice,sub);
        end $$;
    """)
    first.execute("set role service_role")
    job, attempt = first.execute("select id,attempt_count from public.claim_push_deliveries(1)").fetchone()

    def authorize(db):
        return db.execute("select public.authorize_push_send_once_v1(%s,%s)",
                          (job, attempt)).fetchone()[0]

    first.execute("begin")
    check.assertTrue(authorize(first))
    granted = wait_for_lock(first, second, rollback, lambda: authorize(second))
    check.assertEqual(granted, rollback)
    check.assertFalse(authorize(first))
    check.assertFalse(authorize(second))
    first.execute("reset role")
    check.assertEqual(first.execute(
        "select count(*) from private.push_send_ticket_v1 where queue_id=%s", (job,)
    ).fetchone()[0], 1)
    print('PASS single committed ticket after', 'rollback' if rollback else 'commit')


def rehearse(directory):
    def connect():
        return psycopg.connect(host=directory, port=5432, user='postgres', dbname='postgres',
                               autocommit=True, options='-c statement_timeout=10000')

    with connect() as first, connect() as second:
        first.execute('create role service_role nologin')
        seed(first)
        second.execute('set role service_role')
        for rollback in (False, True):
            race(first, second, rollback)


if __name__ == '__main__':
    isolated_cluster(rehearse)
