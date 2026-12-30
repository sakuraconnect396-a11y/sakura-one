"""Restore synthetic beta family permissions into a second disposable PG17 cluster."""
import os
from subprocess import run

import psycopg

from fee_concurrency_v1 import check, isolated_cluster, team
from v1_revocation_native import CATALOG, PINS, actor, child, invoke, render, setup


def connect(directory):
    db = psycopg.connect(host=directory, port=5432, user='postgres', dbname='postgres',
                         autocommit=True)
    check.assertEqual(db.info.server_version // 10000, 17)
    return db


def verify(directory):
    a, b = child(1), child(2)
    for who, children, bills in [(1, [a, b], [a, b]), (2, [a], []),
                                 (3, [b], [b]), (5, [], []), (4, [], [])]:
        with connect(directory) as db:
            for query, expected in [
                ('select id::text from athletes order by id', [(uid,) for uid in children]),
                ('select athlete_id::text, amount from monthly_fees order by athlete_id',
                 [(uid, 12000) for uid in bills]),
                ('select detail from training_logs', [('架空の日誌',)] if a in children else []),
            ]:
                rows = invoke(db, who, query)
                check.assertEqual(rows, expected, (who, query))
            result = invoke(db, who, """update event_attendance set status='absent', reason='fixture'
                                       where athlete_id=%s returning status""", (a,))
            check.assertEqual(result, [('absent',)] if a in children else [])
    with connect(directory) as db:
        db.execute('begin; set local role anon')
        with check.assertRaises(psycopg.errors.InsufficientPrivilege):
            db.execute('select id from athletes')
        db.execute('rollback')


def rehearse(source):
    with connect(source) as db:
        setup(db, 'beta')
        before = db.execute(CATALOG).fetchone()[0]
        db.execute(render('beta', True).replace(PINS['beta'], before))
        for who in (3, 4):
            check.assertEqual(invoke(db, who, 'select count(*) from athletes'), [(2,)])
        db.execute('delete from parent_links where athlete_id=%s', (child(1),))
        db.execute('delete from team_members where team_id=%s and user_id=%s', (team, actor(4)))
    verify(source)
    archive = source + '/family.dump'
    run(['pg_dump', '-w', '-h', source, '-p', '5432', '-U', 'postgres',
         '-Fc', '-f', archive, 'postgres'], check=True)

    def restore(destination):
        with connect(destination) as db:
            db.execute('create role anon; create role authenticated')
        run(['pg_restore', '-w', '-h', destination, '-p', '5432', '-U', 'postgres',
             '-1', '-d', 'postgres', archive], check=True)
        verify(destination)
        print('PASS PG17 restored coach, athlete, sibling-only parent, other team, revoked coach, anon')

    isolated_cluster(restore)


if __name__ == '__main__':
    # External libpq settings must never redirect the rehearsal or supply credentials.
    for name in list(os.environ):
        if name.startswith('PG'):
            del os.environ[name]
    os.environ['PGPASSFILE'] = os.devnull
    isolated_cluster(rehearse)
