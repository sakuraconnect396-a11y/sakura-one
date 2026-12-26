"""Disposable local socket only. Synthetic legacy catalog and identities."""
import psycopg
from fee_concurrency_v1 import ROOT, seed, isolated_cluster, begin_as, check, team

guard = (ROOT / 'drafts/v1_legacy_fee_read_guard.sql').read_text()
tables = ['monthly_fees', 'athlete_fee_settings', 'fee_courses', 'fee_deadlines', 'monthly_fee_status']


def verify(directory):
    with psycopg.connect(host=directory, port=5432, user='postgres',
                         dbname='postgres', autocommit=True) as db:
        seed(db)
        db.execute('create role service_role')
        audit = (ROOT / 'scripts/check_v1_beta222_access.sql').read_text()
        db.execute(audit)
        db.execute("""create view public.monthly_fee_status with (security_invoker=true)
                      as select team_id,athlete_id,amount from public.monthly_fees;
                      grant select on public.monthly_fee_status to authenticated""")
        db.execute("insert into public.fee_deadlines(team_id,payment_method) values (%s,'bank')", (team,))
        db.execute("""with c as (insert into public.fee_courses(team_id,name,monthly_fee)
                      values (%s,'Fixture',12000) returning id,team_id)
                      insert into public.athlete_fee_settings(team_id,athlete_id,course_id,payment_method)
                      select c.team_id,a.id,c.id,'bank' from c join public.athletes a using(team_id)""", (team,))

        def counts(actor):
            begin_as(db, f'10000000-0000-0000-0000-{actor:012}')
            try:
                return [db.execute('select count(*) from public.' + t).fetchone()[0] for t in tables]
            finally:
                db.execute('rollback')

        check.assertEqual(counts(2), [1]*5)
        # A failed rehearsal restores the original catalog, including grants.
        db.execute(guard.replace('commit;', 'rollback;'))
        check.assertEqual(counts(2), [1]*5)
        db.execute(guard)
        with check.assertRaisesRegex(psycopg.errors.RaiseException, 'already installed'):
            db.execute(guard)
        db.execute('rollback')
        check.assertEqual(counts(1), [2,2,1,1,2])
        check.assertEqual(counts(2), [0]*5)
        check.assertEqual(counts(3), [1]*5)
        check.assertEqual(counts(5), [0]*5)
        def linked(actor):
            begin_as(db, f'10000000-0000-0000-0000-{actor:012}')
            try:
                return [db.execute('select count(*) from public.' + t).fetchone()[0]
                        for t in ('parent_links', 'athletes', 'training_logs')]
            finally:
                db.execute('rollback')

        def attendance(actor):
            begin_as(db, f'10000000-0000-0000-0000-{actor:012}')
            try:
                return db.execute('select public.can_manage_attendance(%s,%s)',
                                  (team, '20000000-0000-0000-0000-000000000001')).fetchone()[0]
            finally:
                db.execute('rollback')

        def role(value):
            db.execute('update public.team_members set role=%s where team_id=%s and user_id=%s',
                       (value, team, '10000000-0000-0000-0000-000000000003'))

        # Minimal legacy consent table, distinct from the beta album model.
        media = (ROOT / 'drafts/v1_legacy_media_role_guard.sql').read_text()
        db.execute('''create table public.media_consents(
                       team_id uuid, athlete_id uuid, parent_user_id uuid,
                       internal_photo boolean, internal_video boolean,
                       external_photo boolean, external_video boolean, updated_at timestamptz,
                       primary key(team_id,athlete_id,parent_user_id))''')
        db.execute(media.split('$before$')[1])
        db.execute('revoke all on function public.set_media_consent from public')
        db.execute('grant execute on function public.set_media_consent to authenticated')

        def consent(actor, child=1):
            begin_as(db, f'10000000-0000-0000-0000-{actor:012}')
            try:
                return db.execute('select public.set_media_consent(%s,%s,true,false,false,false)',
                                  (team, f'20000000-0000-0000-0000-{child:012}')).fetchone()[0]
            finally:
                db.execute('rollback')

        role('athlete')
        check.assertTrue(consent(3))
        db.execute(media)
        for actor in (1, 2, 3, 5):
            with check.assertRaisesRegex(psycopg.errors.RaiseException, 'Access denied'):
                consent(actor)
        check.assertEqual(linked(3), [1,1,1])  # stale link before the candidate
        check.assertEqual(counts(3), [0]*5)
        check.assertTrue(attendance(3))
        acl = "select proacl from pg_proc where oid='public.can_manage_attendance(uuid,uuid)'::regprocedure"
        before = db.execute(acl).fetchone()
        links = (ROOT / 'drafts/v1_current_parent_read_guard.sql').read_text()
        db.execute(links.replace('commit;', 'rollback;'))
        check.assertEqual(linked(3), [1,1,1])
        db.execute(links)
        check.assertEqual(db.execute(acl).fetchone(), before)
        check.assertFalse(attendance(3))
        check.assertTrue(attendance(2))
        check.assertFalse(attendance(5))
        with check.assertRaisesRegex(psycopg.errors.RaiseException, 'already installed'):
            db.execute(links)
        db.execute('rollback')
        check.assertEqual(linked(3), [0,0,0])
        check.assertEqual(linked(2), [0,1,1])
        check.assertEqual(linked(1), [1,2,1])
        check.assertEqual(linked(5), [0,0,0])
        role('parent')
        check.assertTrue(consent(3))
        with check.assertRaisesRegex(psycopg.errors.RaiseException, 'Access denied'):
            consent(3, 2)
        print('PASS legacy consent rejects stale role and unrelated child')
        check.assertTrue(attendance(3))
        check.assertEqual(linked(3), [1,1,1])
        check.assertEqual(counts(3), [1]*5)
        db.execute(audit)
        print('PASS stale parent role, personal details and diary isolation')
        db.execute("delete from public.parent_links where team_id=%s", (team,))
        check.assertEqual(counts(3), [0]*5)
        check.assertEqual(counts(1), [2,2,1,1,2])
        print('PASS legacy fee exposure, rollback, guard, replay rejection, linked-only and revocation')


if __name__ == '__main__':
    isolated_cluster(verify)
