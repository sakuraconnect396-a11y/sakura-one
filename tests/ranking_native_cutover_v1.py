"""Replay repository schema on two disposable native PG17 clusters without a socket.

Usage: python tests/ranking_native_cutover_v1.py /path/to/postgres/bin [live-component-digests.json]
No live connection, credentials, or app data. PG --single uses local files only.
The archived schema is an independent candidate, not proof of live catalog equality.
"""
from pathlib import Path
import json
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SQL = (ROOT / "scripts/ranking_release_catalog_v1.sql").read_text().strip().removesuffix(";")
FILES = [
    "tests/fixtures/legacy_catalog_platform.sql",
    "tests/fixtures/legacy_catalog_schema.sql",
    "tests/fixtures/legacy_table_grants_v1.sql",
]
DRAFTS = """training_diary_environment season_schedule_037 athlete_development_038
training_management_039 staff_dashboard_040 organization_finance_041 club_membership_042
club_analytics_043 club_inventory_044 staff_operations_045 annual_reports_046 school_activity_047
competitive_team_report_048 trip_plans_049 diary_pre_fatigue_v1 attendance_history_v1
invite_expiry_v1 training_venue_ranking_052 location_weekdays_105 coach_regular_practice_counts_v1""".split()
BASE = ["teams", "team_members", "athletes", "parent_links", "competition_records",
        "training_logs", "training_metric_definitions", "training_metric_values",
        "team_locations", "training_ranking_preferences"]


def body(sql):
    # Historical inputs have only a top-level BEGIN/COMMIT pair. Preserve
    # interior SQL (including function text) verbatim for catalog digests.
    return re.sub(r"(?im)^\s*(begin|commit);\s*$", "", sql)


class Cluster:
    def __init__(self, bin_dir, path):
        self.pg = bin_dir / "postgres"
        self.path = path
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
        subprocess.run([str(bin_dir / "initdb"), "-D", str(path), "-U", "postgres",
                        "-A", "trust", "-E", "UTF8", "--no-locale"],
                       env=self.env, check=True, stdout=subprocess.DEVNULL)

    def prime_normal_oids(self, port=55438):
        """Before replay for TCP/RLS tests: allocate a normal user OID.
        Single-user replay immediately after initdb can allocate relation
        OIDs below PostgreSQL FirstNormalObjectId, where RLS is skipped.
        This starts/stops only the new disposable cluster on loopback.
        Catalog-only tests do not need a postmaster.
        """
        ctl=self.pg.parent/'pg_ctl'
        subprocess.run([str(ctl),'-D',str(self.path),'-l',str(self.path/'oid-bootstrap.log'),
                        '-o',f"-h 127.0.0.1 -k '' -p {port}",'-w','start'],
                       env=self.env,check=True,stdout=subprocess.DEVNULL)
        try:
            psql=[str(self.pg.parent/'psql'),'-XAtq','-h','127.0.0.1','-p',str(port),
                  '-U','postgres','-d','postgres','-v','ON_ERROR_STOP=1']
            empty=subprocess.check_output(psql+['-c',"select to_regclass('public.athletes') is null"],
                                          env=self.env,text=True).strip()
            assert empty=='t','OID bootstrap requires empty fixture before replay'
            oid=subprocess.check_output(psql+['-c',"create table public.fixture_oid_bootstrap(x int); select oid from pg_class where oid='public.fixture_oid_bootstrap'::regclass; drop table public.fixture_oid_bootstrap;"],
                                        env=self.env,text=True).strip()
            assert int(oid)>=16384,oid
        finally:
            subprocess.run([str(ctl),'-D',str(self.path),'-m','fast','-w','stop'],
                           env=self.env,check=True,stdout=subprocess.DEVNULL)

    def execute(self, sql, error=None):
        # A single ordinary line of SQL contains a hex-encoded body. This
        # avoids single-user newline/dollar-quote parsing changing definitions.
        # Explicit transaction also covers all guard assertions and DDL.
        wrapped = ("begin;\ndo $native_outer$ begin execute convert_from(decode('" +
                   body(sql).encode().hex() +
                   "','hex'),'UTF8'); end $native_outer$;\ncommit;\n")
        r = subprocess.run([str(self.pg), "--single", "-D", str(self.path), "postgres"],
                           input=wrapped, text=True, capture_output=True, env=self.env)
        errors = [l for l in (r.stdout + "\n" + r.stderr).splitlines()
                  if re.search(r"\b(?:ERROR|FATAL|PANIC):", l)]
        if r.returncode or (error is None and errors) or (error and not any(error in e for e in errors)):
            raise AssertionError((r.returncode, errors[:4], error))

    def snapshot(self, filepath):
        assert not filepath.exists()
        self.execute("set local search_path=pg_catalog,public; copy (select "
                     "encode(convert_to(jsonb_agg(jsonb_build_object('component',component,'contract',contract) "
                     "order by component collate \"C\")::text,'UTF8'),'hex') from (" + SQL +
                     "\n) s) to '" + str(filepath) + "';")
        rows = json.loads(bytes.fromhex(filepath.read_text().strip()).decode())
        filepath.write_text(json.dumps(rows,ensure_ascii=False))
        return rows

    def digest(self, filepath):
        self.execute("set local search_path=pg_catalog,public; copy (select count(*),"
                     "md5(string_agg(component||':'||md5(contract::text),E'\\n' "
                     "order by component collate \"C\")) from (" + SQL +
                     "\n) s) to '" + str(filepath) + "';")
        return filepath.read_text().strip()

    def data(self, filepath):
        self.execute("copy (select jsonb_build_array(" + ",".join(
            "(select coalesce(jsonb_agg(to_jsonb(r) order by to_jsonb(r)::text),'[]'::jsonb) from public."+t+" r)"
            for t in BASE) + ")) to '" + str(filepath) + "';")
        return filepath.read_text()

    def replay(self):
        for name in FILES:
            self.execute((ROOT / name).read_text())
        self.execute(subprocess.check_output(["python3", str(ROOT / "tests/build_release_035_sql.py")], text=True))
        for name in DRAFTS:
            self.execute((ROOT / "drafts" / (name+".sql")).read_text())


def main(bin_dir, live_digests=None, reconcile=False, postgrest=None, rpc_only=False):
    assert subprocess.check_output([str(bin_dir/"postgres"), "--version"], text=True).startswith("postgres (PostgreSQL) 17.")
    with tempfile.TemporaryDirectory(prefix="sakura-native-rank-") as tmp:
        p = Path(tmp)
        ref, target = Cluster(bin_dir, p/"reference"), Cluster(bin_dir, p/"target")
        if postgrest:
            ref.prime_normal_oids();target.prime_normal_oids()
        ref.replay()
        target.replay()
        if reconcile:
            for c in (ref,target): c.execute((ROOT/"tests/fixtures/ranking_beta113_reconciliation_v1.sql").read_text())
        before = ref.snapshot(p/"before.json")
        baseline=ref.digest(p/"before.digest")
        print("Independent native repository baseline:",baseline,flush=True)
        if reconcile: assert baseline=="234\tdca1d3e213d1ebb47f19668da3a33a4b",baseline
        assert before == target.snapshot(p/"target-before.json")
        if live_digests is not None:
            local = p/"component-digests.json"
            ref.execute("set local search_path=pg_catalog,public; copy (select jsonb_object_agg(component,md5(contract::text)) from ("+SQL+"\n) s) to '"+str(local)+"';")
            a,b = json.loads(local.read_text()),json.loads(live_digests.read_text())
            missing,extra = sorted(b.keys()-a.keys()),sorted(a.keys()-b.keys())
            changed = sorted(k for k in a.keys() & b.keys() if a[k]!=b[k])
            print(json.dumps({"live_only":missing,"repository_only":extra,"changed":changed},ensure_ascii=False),flush=True)
            print("Live catalog comparison:", "DIFFERENT - do not deploy" if missing or extra or changed else "equal - other release gates still required",flush=True)
        ref.execute((ROOT/"drafts/team_ranking_visibility_v1.sql").read_text())
        after = ref.snapshot(p/"after.json")
        print("Native after:", ref.digest(p/"after.digest"), flush=True)
        plan = p/"plan.sql"
        subprocess.run(["node", str(ROOT/"scripts/ranking_release_plan_v1.mjs"),
                        str(p/"target-before.json"), str(p/"before.json"),
                        str(p/"after.json"), str(plan)], check=True)
        sql = plan.read_text()
        target.execute("grant execute on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) to anon;")
        target.execute(sql, "Ranking catalog mismatch: before")
        target.execute("revoke execute on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) from anon;")
        assert before == target.snapshot(p/"rollback-before.json")
        at = sql.rindex("do $ranking_catalog_guard$ begin")
        target.execute(sql[:at] + "grant execute on function public.ranking_read_settings_v1(uuid) to anon;\n" + sql[at:],
                       "Ranking catalog mismatch: after")
        assert before == target.snapshot(p/"rollback-after.json")
        # One athlete + parent + coach and an unrelated team are existing
        # fictional rows. Verify all ten scoped relations survive unchanged.
        target.execute((ROOT/"tests/recovery_existing_rows.sql").read_text())
        target.execute((ROOT/"tests/ranking_native_seed_v1.sql").read_text())
        data_before = target.data(p/"data-before.json")
        target.execute(sql)
        assert after == target.snapshot(p/"target-after.json")
        assert data_before == target.data(p/"data-after.json")
        if postgrest:
            from ranking_native_postgrest_v1 import verify_rest
            verify_rest(target,postgrest,rpc_only)
        else:
            target.execute((ROOT/"tests/ranking_native_access_v1.sql").read_text())
            if reconcile:print("Standalone bypasses RLS; use --postgrest for native RLS",flush=True)
        print("PASS native PG17 independent replay, pre/post drift rollback, data retention, role/consent/old API checks")


if __name__ == "__main__":
    import sys
    args=sys.argv[1:]
    reconcile="--reconciled" in args
    if reconcile:args.remove("--reconciled")
    postgrest=None;rpc_only="--rpc-only" in args
    if rpc_only:args.remove("--rpc-only")
    if "--postgrest" in args:
        i=args.index("--postgrest");postgrest=Path(args[i+1]).resolve();del args[i:i+2]
    if len(args) not in (1,2): raise SystemExit(__doc__)
    main(Path(args[0]).resolve(),Path(args[1]).resolve() if len(args)==2 else None,reconcile,postgrest,rpc_only)
