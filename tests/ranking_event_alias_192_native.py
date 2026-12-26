"""Independent, disposable PostgreSQL 17 schema replay, guard and rollback.
No live connections/data. Standalone PG cannot prove table RLS; PGlite and
actual RPC browser contract tests are separate.
"""
import sys,tempfile
from pathlib import Path
from ranking_native_cutover_v1 import Cluster,ROOT

with tempfile.TemporaryDirectory(prefix="sakura-rank-alias-") as tmp:
 p=Path(tmp)
 c=Cluster(Path(sys.argv[1]),p/'db')
 c.replay()
 c.execute((ROOT/'tests/fixtures/ranking_beta113_reconciliation_v1.sql').read_text())
 c.execute((ROOT/'drafts/team_ranking_visibility_v1.sql').read_text())
 before=c.snapshot(p/'before.json')
 assert c.digest(p/'before.digest')=='278\t3d5de5846148fbbb743c320914416c28'
 candidate=(ROOT/'drafts/ranking_event_alias_192_review.sql').read_text()
 reverse=(ROOT/'drafts/ranking_event_alias_192_review_reverse_review.sql').read_text()
 # The candidate must refuse if the old ACL changes, with no partial helper.
 c.execute("grant execute on function public.ranking_event_options_v1(uuid,date,date) to anon;")
 c.execute(candidate,'Ranking RPC ACL mismatch')
 c.execute("revoke execute on function public.ranking_event_options_v1(uuid,date,date) from anon;")
 assert c.snapshot(p/'after-rejected.json')==before
 c.execute((ROOT/'tests/recovery_existing_rows.sql').read_text())
 c.execute((ROOT/'tests/ranking_native_seed_v1.sql').read_text())
 data=c.data(p/'before-data.json')
 at=candidate.rindex("do $alias_guard$ begin")
 c.execute(candidate[:at]+"grant execute on function private.ranking_event_group_192(text,text) to authenticated;\n"+candidate[at:],"Alias helper must not be exposed")
 assert c.snapshot(p/'after-atomic-rejected.json')==before
 c.execute("do $$ begin if to_regprocedure('private.ranking_event_group_192(text,text)') is not null then raise exception 'helper leaked';end if;end $$;")
 c.execute(candidate)
 c.execute("""do $$ begin
 if private.ranking_event_group_192('１５００Ｍ','seconds') <> '1500m'
 or private.ranking_event_group_192('1500.','seconds') <> '1500m'
 or private.ranking_event_group_192('走り幅跳び','meters') <> '走幅跳'
 or private.ranking_event_group_192('５ＫＭ','seconds') <> '5km'
 or private.ranking_event_group_192('5000m','seconds') <> '5000m'
 or private.ranking_event_group_192('１５００Ｍ','meters') <> '１５００Ｍ'
 or private.ranking_event_group_192('1500.3000','seconds') <> '1500.3000'
 or private.ranking_event_group_192(' Custom ','seconds') <> ' Custom ' then raise exception 'Alias mismatch';end if;
 end $$;""")
 assert c.data(p/'after-data.json')==data
 c.execute("copy (select p.oid::regprocedure::text,md5(pg_get_functiondef(p.oid)) from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='private' and p.proname in ('ranking_event_group_192','ranking_event_options_v1','ranking_read_rows_v1') order by 1) to '"+str(p/'hashes')+"';")
 print((p/'hashes').read_text(),flush=True)
 c.execute(reverse)
 assert c.snapshot(p/'reverse.json')==before
 assert c.data(p/'reverse-data.json')==data
 print('PASS PG17 independent baseline 278 exact, ACL drift refused, no record change, canonical grouping, exact reverse catalog and data')
