"""Two disposable native PG17 clusters, using reviewed beta112 fee schema delta.
No live connection. Output optional guarded plans only, never execute remotely.
"""
import json, subprocess, tempfile, sys
from pathlib import Path
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
R.SQL=(ROOT/'scripts/fee_release_catalog_v1.sql').read_text().strip().removesuffix(';')
STAGES=['weekly_attendance_090','sibling_fee_settings_v1','sibling_fee_issue_v1','sibling_fee_enrollment_v1',
        'sibling_fee_course_price_v1','sibling_fee_deadlines_v1','sibling_fee_preview_breakdown_v1',
        'fee_receipt_expected_v1','family_course_age_v1']
def draft(c,n):
    c.execute((ROOT/'drafts'/f'{n}.sql').read_text())
def baseline(c):
    c.replay()
    c.execute((ROOT/'tests/fixtures/ranking_beta113_reconciliation_v1.sql').read_text())
    # The ranking cutover precedes fee release; fee catalog includes triggers
    # on athletes, parent_links and memberships.
    for n in ['team_ranking_visibility_v1','fee_confirmation_guard_052']:draft(c,n)
    for part in 'storage read sharing revision validation summary_settings write_internal parent_consent privacy feedback read_rpc application live_summary deadlines assignments'.split():
        draft(c,'reflection_'+part+'_052')
    c.execute((ROOT/'tests/fixtures/fee_beta112_reconciliation_v1.sql').read_text())
def snapshot(c,p,stage):
    return dict(stage=stage,rows=c.snapshot(p))
def check_data(c,p):
    c.execute("copy (select jsonb_build_array("+",".join(
        "(select coalesce(jsonb_agg(to_jsonb(r) order by to_jsonb(r)::text),'[]'::jsonb) from public."+t+" r)"
        for t in ['fee_courses','athlete_fee_settings','fee_deadlines','monthly_fees'])+
        ")) to '"+str(p)+"';")
    return p.read_text()
def plan(path,refs,out):
    r=subprocess.run(['node',str(ROOT/'scripts/fee_release_plan_v1.mjs'),str(path),str(refs),str(out)],capture_output=True,text=True)
    if r.returncode:raise AssertionError(r.stdout+r.stderr)
    return json.loads(r.stdout)
def main(bin_dir,output=None):
    with tempfile.TemporaryDirectory(prefix='fee-native-beta112-') as directory:
        p=Path(directory)
        ref,target=R.Cluster(bin_dir,p/'reference'),R.Cluster(bin_dir,p/'target')
        baseline(ref);baseline(target)
        refs=[snapshot(ref,p/'ref0.json',0)]
        for i,n in enumerate(STAGES):
            draft(ref,n)
            refs.append(snapshot(ref,p/f'ref{i+1}.json',i+1))
            if i==2:
                digest=ref.digest(p/'stage3.digest')
                assert digest=='205\tc66cfe0980d171d9a8c389ec39638ae5',digest
                print('Matched live beta112 fee catalog',digest,flush=True)
        refpath=p/'references.json';refpath.write_text(json.dumps(refs,ensure_ascii=False))
        for n in STAGES[:3]:draft(target,n)
        target.execute((ROOT/'tests/recovery_existing_rows.sql').read_text())
        target.execute("""insert into public.fee_courses(team_id,id,name,monthly_fee)
           values('00000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000001','Fixture fee',12000);
           insert into public.athlete_fee_settings(team_id,athlete_id,course_id,payment_method)
           values('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000001','bank');
           insert into public.monthly_fees(team_id,athlete_id,billing_month,course_name,base_amount,payment_method)
           values('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','2026-10-01','Fixture fee',12000,'bank');""")
        before=check_data(target,p/'existing.json')
        if output:output.mkdir()
        for i in range(3,9):
            now=p/f'actual{i}.json'
            assert target.snapshot(now)==refs[i]['rows']
            sql=p/f'stage{i+1}.sql'
            assert plan(now,refpath,sql)['stage']==i
            if i==3:
                target.execute("grant execute on function public.preview_monthly_fees_v1(uuid,date) to anon;")
                target.execute(sql.read_text(),"Monthly fee catalog mismatch: before")
                target.execute("revoke execute on function public.preview_monthly_fees_v1(uuid,date) from anon;")
                assert target.snapshot(p/'pre-drift-rolled-back.json')==refs[i]['rows']
                raw=sql.read_text();at=raw.rindex('do $fee_guard$ begin')
                target.execute(raw[:at]+"grant execute on function public.get_fee_enrollment_v1(uuid,uuid) to anon;\n"+raw[at:],"Monthly fee catalog mismatch: after")
                assert target.snapshot(p/'post-drift-rolled-back.json')==refs[i]['rows']
            target.execute(sql.read_text())
            assert target.snapshot(p/f'after{i+1}.json')==refs[i+1]['rows']
            assert check_data(target,p/f'data{i+1}.json')==before
            print('Stage',i+1,STAGES[i],target.digest(p/f'digest{i+1}.txt'),'existing course/assignment/invoice/deadline rows unchanged',flush=True)
            if output:(output/sql.name).write_bytes(sql.read_bytes())
        if output:(output/'references.json').write_bytes(refpath.read_bytes())
        print('PASS native six guarded stages and pre/post rollback; RLS must be tested separately',flush=True)
if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve() if len(sys.argv)==3 else None)
