"""Disposable, networkless GoTrue/PG17. No service credentials, no real users."""
import json
import secrets
from contextlib import ExitStack
from uuid import UUID
from auth_restore_continuity_v1 import cluster, docker, login, serve, sql


def check(db, ids):
    rows = sql(db, """select f.role, f.user_id, child_id, diary, fee from fixture314 f
        join auth.users u on u.id=f.user_id
        where exists(select from auth.identities i where i.user_id=u.id and i.provider='email')
        order by f.role""")
    expected = '\n'.join(f"{role}|{uid}|{ids['player'] if role=='parent' else ''}|"
                         f"{'1500m|4500' if role=='player' else '|'}"
                         for role, uid in sorted(ids.items()))
    if rows != expected.encode():
        raise RuntimeError('Fixture identity, family link, diary or fee changed')


def main():
    accounts = {role:json.dumps(dict(email=role+'@example.invalid',
                                    password=secrets.token_urlsafe(32))).encode()
                for role in ('coach','player','parent','unrelated')}
    key = secrets.token_hex(32)
    ids = {}
    with ExitStack() as src:
        db = cluster(src)
        sql(db, 'create schema auth')
        serve(src, db, key)
        sql(db, '''create table fixture314(
          role text primary key, user_id uuid unique references auth.users,
          child_id uuid references auth.users, diary text, fee integer)''')
        for role, account in accounts.items():
            registered, original = login(db, account, signup=True)
            if registered != original:
                raise RuntimeError('Identity mismatch')
            ids[role] = UUID(original.decode())
            sql(db, f"insert into fixture314(role,user_id) values('{role}','{ids[role]}')")
        sql(db, """update fixture314 set child_id=(select user_id from fixture314 where role='player') where role='parent';
            update fixture314 set diary='1500m', fee=4500 where role='player'""")
        check(db,ids)
        archive = docker('exec',db,'pg_dump','-U','postgres','-Fc','postgres')
    with ExitStack() as dest:
        db = cluster(dest)
        docker('exec','-i',db,'pg_restore','-U','postgres','-d','postgres',
               '--single-transaction','--exit-on-error',data=archive)
        check(db,ids)
        serve(dest,db,key)
        for role, account in accounts.items():
            if login(db,account) != [str(ids[role]).encode()]:
                raise RuntimeError('Restored account changed')
        check(db,ids)
    print('PASS isolated GoTrue/PG17 four identities, re-login, family links, diary and fee continuity')


if __name__ == '__main__':
    main()
