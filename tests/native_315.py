"""PG17 offline cross-cluster copy for fake rows. Never opens a live database."""
import csv
import os
from pathlib import Path
import re
import subprocess
import tempfile

PG = Path('/usr/lib/postgresql/17/bin')
FIX = Path(__file__).resolve().parent/'fixtures'
TABLES = ['auth.users','teams','team_members','athletes','parent_links','monthly_fees','team_invites']
ENV = {'PATH':str(PG)+':/usr/bin:/bin','LC_ALL':'C','TZ':'UTC'}


def run(*args, sql=''):
    p=subprocess.run(args,input=sql,text=True,env=ENV,capture_output=True,timeout=60)
    if p.returncode or re.search(r'ERROR:|FATAL:|PANIC:',p.stderr):
        raise RuntimeError(str(args[0])+' '+p.stderr[:300])
    return p.stdout


def cluster(path):
    run(PG/'initdb','-D',path,'--no-locale','-E','UTF8','-A','trust')


def single(path,sql):
    return run(PG/'postgres','--single','-D',path,'postgres',sql=sql+'\n')


def fixture(origin):
    keys=list(csv.reader((FIX/'315_family_keys.tsv').read_text().splitlines(),delimiter='\t'))
    columns=list(csv.reader((FIX/'dual_source_315_columns.tsv').read_text().splitlines(),delimiter='\t'))
    ddl=['create schema auth','create table auth.users(id uuid primary key)']
    uid=lambda i: "'00000000-0000-4000-8000-%012d'" % i
    rows=['insert into auth.users values '+','.join('('+uid(i)+')' for i in (3,4,6))]
    amount='4500' if origin=='beta' else '3800'
    values={'team_id':uid(1),'parent_user_id':uid(3),'created_by':uid(4),'confirmed_by':uid(4),
            'athlete_id':uid(2),'amount':amount,'base_amount':amount,'code':uid(5),
            'billing_month':"'2027-01-01'",'payment_status':"'paid'",'role':"'parent'"}
    for table in TABLES[1:]:
        spec,=[c for s,t,c in columns if s==origin and t==table]
        fields=[v.split(':') for v in re.split(r',(?=[a-z_])',spec)]
        defs=[k+' '+v.replace('!',' not null') for k,v in fields]+[v for t,v in keys if t==table]
        ddl.append('create table '+table+'('+','.join(defs)+')')
        values.update(id=uid({'teams':1,'athletes':2}.get(table,7)),user_id=uid(3 if table=='team_members' else 6))
        defaults={'text!':"'fixture'",'timestamp with time zone!':"'2027-01-01 00:00:00+00'",
                  'integer!':'0','bigint!':'0','boolean!':'false'}
        rows.append('insert into '+table+' values ('+','.join(values.get(k,defaults.get(v,'null')) for k,v in fields)+')')
    return ';'.join(ddl)+';', ';'.join(rows)+';'


def copy(path,folder,load=False):
    direction='FROM' if load else 'TO'
    folder.mkdir(exist_ok=True)
    single(path,'\n'.join(f"COPY {t} {direction} '{folder/t}' WITH (FORMAT binary);" for t in TABLES))


def compare(a,b):
    for t in TABLES:
        if (a/t).read_bytes()!=(b/t).read_bytes():
            raise RuntimeError('row mismatch '+t)


def verify(origin):
    with tempfile.TemporaryDirectory(prefix='qa315-',dir='/tmp') as root:
        root=Path(root)
        a,b,c=[root/x for x in 'abc']
        ddl,rows=fixture(origin)
        for path in (a,b,c):
            cluster(path)
            single(path,ddl)
        single(a,rows)
        copy(a,root/'base')
        copy(b,root/'base',True)
        copy(b,root/'check')
        compare(root/'base',root/'check')
        # Simulate a cutover interrupted by a duplicate bill, including trigger DDL.
        single(b,"BEGIN; CREATE FUNCTION audit315() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'unexpected write'; END $$; CREATE TRIGGER audit315 BEFORE DELETE ON monthly_fees FOR EACH ROW EXECUTE FUNCTION audit315(); UPDATE monthly_fees SET amount=0; DELETE FROM parent_links; ROLLBACK;")
        single(b,"DO $$ BEGIN IF to_regprocedure('audit315()') IS NOT NULL THEN RAISE EXCEPTION 'DDL survived'; END IF; BEGIN UPDATE monthly_fees SET amount=0; DELETE FROM parent_links; INSERT INTO monthly_fees SELECT * FROM monthly_fees; RAISE EXCEPTION 'duplicate accepted'; EXCEPTION WHEN unique_violation THEN NULL; END; END $$;")
        copy(b,root/'rollback')
        compare(root/'base',root/'rollback')
        single(b,"BEGIN; DELETE FROM parent_links; UPDATE team_invites SET revoked_at=now(); UPDATE monthly_fees SET amount=amount+100; COMMIT;")
        copy(b,root/'final')
        copy(c,root/'final',True)
        copy(c,root/'recovery')
        compare(root/'final',root/'recovery')
        amount=4600 if origin=='beta' else 3900
        single(c,f"DO $$ BEGIN IF EXISTS(SELECT FROM parent_links) OR (SELECT count(*) FROM team_invites WHERE revoked_at IS NOT NULL)<>1 OR (SELECT count(*) FROM monthly_fees WHERE amount={amount})<>1 THEN RAISE EXCEPTION 'delta missing'; END IF; END $$;")
        print(origin,'PG17 COPY / DDL rollback / duplicate rollback / latest recovery PASS')


if __name__=='__main__':
    for name in ('production','beta'):
        verify(name)
