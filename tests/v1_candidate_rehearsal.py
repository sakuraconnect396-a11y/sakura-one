"""PG17 only: synthetic application journey, upgrade, rollback and same-cluster restore."""
import sys
import tempfile
import subprocess
from pathlib import Path
from unittest import TestCase
import psycopg
import beta155_scale_native as replay
from v1_candidate_journey import journey
from v1_revocation_replay import CATALOG, PINS, render, restore

check = TestCase()
TABLES = ('auth.users','teams','team_members','athletes','parent_links','team_invites','event_attendance',
          'training_logs','diary_parent_grants','competition_records','monthly_fees','notifications',
          'team_ranking_consent_v1','private.chat_dispatch_v1','private.chat_dispatch_recipients_v1')


def snapshot(db):
    # Compare all rows, including generated receipts. Do not log their contents.
    return {t: db.execute(f"""select sha256(convert_to(coalesce(
        jsonb_agg(to_jsonb(r) order by to_jsonb(r))::text,'[]'),'UTF8')) from {t} r""").fetchone()[0]
            for t in TABLES}


def rehearse(bin_dir, root):
    cluster = replay.prepare(bin_dir, root)
    socket = str(root)
    port = '55469'
    def run(tool, *args):
        subprocess.run([bin_dir/tool, *args], env=cluster.env, check=True, stdout=subprocess.DEVNULL)
    def connect(name):
        return psycopg.connect(host=socket, port=port, user='postgres', dbname=name,
                               autocommit=True, options='-c search_path=public,pg_catalog')
    def fingerprint(db):
        return db.execute(CATALOG).fetchone()[0]
    def verify(db, expected):
        check.assertEqual(snapshot(db),expected)
        with db.transaction(force_rollback=True):
            journey(db, batch=2)
        check.assertEqual(snapshot(db),expected)

    ctl = ('-D',cluster.path,'-w')
    conn = ('-U','postgres','-h',socket,'-p',port)
    archive = root/'synthetic.dump'
    run('pg_ctl',*ctl,'-l',root/'server.log','-o',f"-k {socket} -h '' -p {port}",'start')
    try:
        with connect('postgres') as db:
            with db.transaction():
                journey(db, keep_family=True)
            initial = snapshot(db)
            before = fingerprint(db)
            check.assertNotIn(before,PINS.values())
            run('pg_dump',*conn,'--format=custom','-f',archive,'postgres')
            run('pg_restore','--list',archive)
            # Only this freshly reconstructed fixture may use a synthetic pin.
            sql = render('beta',True).replace(PINS['beta'],before)
            db.execute(sql)
            after = fingerprint(db)
            check.assertNotEqual(after,before)
            verify(db,initial)
            print('PASS upgrade preserved the first family and all receipts',flush=True)
            db.execute(restore('beta',after,True).replace(PINS['beta'],before))
            check.assertEqual(fingerprint(db),before)
            verify(db,initial)
            print('PASS rollback restored the pre-upgrade catalog and rows',flush=True)
        run('createdb',*conn,'-T','template0','restored_candidate')
        run('pg_restore',*conn,'--single-transaction','--exit-on-error','-d','restored_candidate',archive)
        with connect('restored_candidate') as restored:
            # PG17 pg_restore flattens AND in four CHECKs and emits NULL
            # (default owner ACL) for 27 explicit owner-only relation ACLs.
            # Pin BOTH full synthetic catalogs. Never substitute a live pin.
            recovered = fingerprint(restored)
            if recovered != before:
                check.assertEqual((before, recovered), (
                    '73d22550d156d37e81f857b699f848c03147d5dcc4b7386d64742e11995a3f76',
                    'c61852f2a02c2be0b69872b61911f9698ee9d8cc06aae9a890c94b23850418e9'))
                print('Verified known synthetic PG17 dump/restore metadata change')
                # The original guard must still stop on the new catalog.
                with check.assertRaises(psycopg.errors.RaiseException):
                    restored.execute(sql)
                restored.execute('rollback')
                check.assertEqual(fingerprint(restored), recovered)
            verify(restored,initial)
            print('PASS backup restored to separate database; matching rows and fresh role journey')
    finally:
        run('pg_ctl',*ctl,'-m','fast','stop')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='sakura-rc-') as folder:
        rehearse(Path(sys.argv[1]).resolve(),Path(folder))
