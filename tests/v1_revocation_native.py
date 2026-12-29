"""PG17, disposable UNIX socket. No connection arguments or application data."""
import sys
import psycopg
from fee_concurrency_v1 import ROOT, seed, isolated_cluster, begin_as, check, team, wait_for_lock

sys.path.insert(0, str(ROOT / 'scripts'))
from build_revocation_v1 import CATALOG, PINS, render, restore

def actor(i):
    return f'10000000-0000-0000-0000-{i:012}'

def child(i):
    return f'20000000-0000-0000-0000-{i:012}'

def setup(db, target):
    seed(db)
    db.execute('set search_path=public,pg_catalog')
    db.execute("insert into parent_links values (%s,%s,%s)", (team, child(2), actor(3)))
    db.execute("""insert into notifications(team_id,user_id,notification_type,title,body,reference_id)
                  select team_id,u,'fee','Synthetic','Fixture',id from monthly_fees
                  cross join unnest(%s::uuid[]) u""", ([actor(2), actor(3)],))
    db.execute('create schema storage; create table storage.buckets(id text, public boolean)')
    if target == 'legacy':
        chat = (ROOT/'tests/fixtures/v1_revocation_legacy_chat.sql').read_text()
        definition = (ROOT/'drafts/revocation_v1/legacy_chat_before.txt').read_text()
        db.execute(chat.replace('-- Function loaded from the reviewed legacy definition.', definition+';'))
        db.execute("""create view monthly_fee_status with (security_invoker=true) as
                      select team_id,athlete_id,amount from monthly_fees;
                      grant select on monthly_fee_status to authenticated;
                      create table media_consents(team_id uuid,athlete_id uuid,parent_user_id uuid,
                       internal_photo boolean,internal_video boolean,external_photo boolean,
                       external_video boolean,updated_at timestamptz,primary key(team_id,athlete_id,parent_user_id));
                      alter table media_consents enable row level security;
                      grant select on media_consents to authenticated;
                      create policy media_consent_parent_read on media_consents for select to authenticated
                        using (parent_user_id=auth.uid() and is_team_member(team_id))""")
        db.execute((ROOT/'drafts/v1_legacy_media_role_guard.sql').read_text().split('$before$')[1])
        db.execute('revoke all on function set_media_consent from public')
        db.execute('grant execute on function set_media_consent to authenticated')
        db.execute("""insert into media_consents(team_id,athlete_id,parent_user_id)
                      select team_id,athlete_id,parent_user_id from parent_links""")
    else:
        db.execute((ROOT/'drafts/weekly_attendance_090.sql').read_text())
        db.execute((ROOT/'drafts/family_course_age_v1.sql').read_text())
        db.execute("""create policy fee_notice_guard on notifications as restrictive for select to authenticated
            using (notification_type is distinct from 'fee' or exists
             (select from monthly_fees f where f.id=notifications.reference_id and f.team_id=notifications.team_id))""")

def invoke(db, who, sql, args=()):
    begin_as(db, actor(who))
    try:
        return db.execute(sql, args).fetchall()
    finally:
        db.execute('rollback')

def rehearse(directory, target):
    def connect():
        return psycopg.connect(host=directory, user='postgres', dbname='postgres', port=5432,
                               autocommit=True, options='-c statement_timeout=12000')
    with connect() as db, connect() as other:
        setup(db, target)
        def fingerprint():
            return db.execute(CATALOG).fetchone()[0]

        def visible(who, table='athletes'):
            col = 'id' if table == 'athletes' else 'athlete_id'
            return [str(r[0]) for r in invoke(db,who,f'select {col} from {table} order by 1')]

        def notices(who):
            return invoke(db,who,"select count(*) from notifications where notification_type='fee'")[0][0]

        def reject(sql):
            with check.assertRaisesRegex(psycopg.errors.RaiseException, 'Unreviewed|Incomplete'):
                db.execute(sql)
            db.execute('rollback')

        def room_counts(who):
            return [invoke(db,who,f'select count(*) from {t}')[0][0]
                    for t in ('chat_messages','chat_unread_counts','storage.objects')]

        before = fingerprint()
        # The real environment pins must always reject this synthetic schema.
        reject(render(target,True))
        check.assertEqual(fingerprint(),before)
        if target=='legacy':
            check.assertEqual(visible(2,'monthly_fee_status'),[child(1)])
            check.assertEqual(notices(2),2)
            db.execute('begin')
            db.execute('delete from parent_links')
            db.execute('set local role authenticated')
            db.execute("select set_config('request.jwt.claim.sub',%s,true)", (actor(3),))
            check.assertEqual(db.execute('select count(*) from storage.objects').fetchone()[0],2)
            db.execute('rollback')
        def local(commit):
            return render(target,commit).replace(PINS[target],before)
        db.execute(local(False))
        check.assertEqual(fingerprint(),before)
        sql=local(True)
        for change, undo in [
            ('grant select on monthly_fees to anon','revoke select on monthly_fees from anon'),
            ('alter table athletes disable row level security','alter table athletes enable row level security'),
            ('create policy wrong_scope on parent_links using(true)','drop policy wrong_scope on parent_links'),
            ('grant execute on function can_manage_attendance to anon','revoke execute on function can_manage_attendance from anon')]:
            db.execute(change)
            reject(sql)
            db.execute(undo)
            check.assertEqual(fingerprint(),before)
        reject(sql.replace('if (select count(*) from pg_catalog.pg_policies','if true or (select count(*) from pg_catalog.pg_policies'))
        check.assertEqual(fingerprint(),before)
        db.execute(sql)
        reject(sql)
        print('PASS',target,'mismatch, drift, rollback, final check failure, replay')
        a,b=child(1),child(2)
        check.assertEqual(visible(1),[a,b])
        check.assertEqual(visible(2),[a])
        check.assertEqual(visible(5),[])
        check.assertEqual(visible(3),[a,b])
        check.assertEqual(notices(2),0)
        check.assertEqual(notices(3),2)
        check.assertEqual(visible(2,'monthly_fees'),[])
        check.assertEqual(visible(3,'monthly_fees'),[a,b])
        for t in ('training_logs','competition_records','event_attendance'):
            check.assertEqual(visible(3,t),[a])
        db.execute("begin; set local role anon")
        with check.assertRaises(psycopg.errors.InsufficientPrivilege):
            db.execute('select id from athletes')
        db.execute('rollback')

        def answer():
            return invoke(other,3,"update event_attendance set status='absent',reason='fixture' where athlete_id=%s returning status",(a,))
        check.assertEqual(answer(),[('absent',)])
        unlink="delete from parent_links where athlete_id=%s"
        for rollback in (True,False):
            db.execute('begin')
            db.execute(unlink,(a,))
            if rollback:
                check.assertEqual(wait_for_lock(db,other,True,answer),[('absent',)])
            else:
                with check.assertRaises(psycopg.errors.InsufficientPrivilege):
                    wait_for_lock(db,other,False,answer)
        check.assertEqual(answer(),[])
        check.assertEqual(visible(3),[b])
        check.assertEqual(visible(3,'monthly_fees'),[b])
        check.assertEqual(notices(3),1)
        if target=='legacy':
            check.assertEqual(room_counts(3),[2,2,2])  # still linked to B
            check.assertEqual(room_counts(2),[1,1,1])
            check.assertEqual(room_counts(5),[0,0,0])
            check.assertEqual(visible(3,'monthly_fee_status'),[b])
            check.assertEqual(visible(3,'media_consents'),[b])
            with check.assertRaisesRegex(psycopg.errors.RaiseException,'Access denied'):
                invoke(db,3,'select set_media_consent(%s,%s,true,false,false,false)',(team,a))
        for t in ('training_logs','competition_records','event_attendance'):
            check.assertEqual(visible(3,t),[])
        check.assertEqual(invoke(db,3,'select can_manage_attendance(%s,%s)',(team,a)),[(False,)])
        db.execute("update athletes set status='withdrawn' where id=%s",(b,))
        check.assertEqual(visible(3),[])
        check.assertEqual(visible(3,'monthly_fees'),[])
        if target=='legacy':
            check.assertEqual(room_counts(3),[0,0,0])
        db.execute('insert into parent_links values (%s,%s,%s)',(team,a,actor(3)))
        db.execute('begin')
        db.execute("update team_members set role='athlete' where user_id=%s",(actor(3),))
        with check.assertRaises(psycopg.errors.InsufficientPrivilege):
            wait_for_lock(db,other,False,answer)
        check.assertEqual(visible(3),[])
        check.assertEqual(visible(3,'monthly_fees'),[])
        if target=='legacy':
            check.assertEqual(room_counts(3),[0,0,0])
        # Losing membership alone must also cut off a currently linked parent.
        db.execute("update team_members set role='parent' where user_id=%s",(actor(3),))
        check.assertEqual(visible(3),[a])
        db.execute('delete from team_members where user_id=%s',(actor(3),))
        check.assertEqual(visible(3,'monthly_fees'),[])
        check.assertEqual(notices(3),0)
        check.assertEqual(answer(),[])
        if target=='legacy':
            check.assertEqual(room_counts(3),[0,0,0])
        check.assertEqual(visible(3),[])
        check.assertEqual(visible(1),[a,b])
        check.assertEqual(visible(2),[a])
        after = fingerprint()
        reject(restore(target,'0'*64,True))
        check.assertEqual(fingerprint(),after)
        recovery = restore(target,after,True).replace(PINS[target],before)
        db.execute(recovery)
        check.assertEqual(fingerprint(),before)
        print('PASS',target,'quarantined recovery and exact catalog restoration')
        print('PASS',target,'siblings, fees, notice, unlink races, withdrawal, role loss, removal')

if __name__=='__main__':
    for name in ('legacy','beta'):
        isolated_cluster(lambda directory: rehearse(directory,name))
