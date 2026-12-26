"""Append per-stage fail-closed negative checks to a reviewed fee plan.
The output is still a candidate; no connections or live application rows.
"""
from pathlib import Path
import sys
CALLS={
4:["get_fee_enrollment_v1(z,z)","create_fee_course_v1(z,z,'Fixture denied',10000)","save_fee_enrollment_v1(z,z,z,'cash','null'::jsonb)"],
5:["update_fee_course_price_v1(z,z,10000,12000)"],
6:["set_fee_deadline_v1(z,'cash','month_end',0,null,'null'::jsonb)"],
7:["preview_monthly_fees_v1(z,'2026-12-01'::date)"],
8:["set_fee_receipt_expected_v1(z,z,'{}'::jsonb)","confirm_sibling_fee_receipts_v1(z,'[]'::jsonb)"],
9:["get_family_course_preference_for_coach_v1(z,z)"],
}
def make(stage,source):
    if stage not in CALLS or not source.endswith('commit;\n'):raise ValueError('Invalid stage/transaction')
    block=lambda calls:'\n'.join(" begin perform public."+c+";raise exception 'Unauthorized fee API accepted';exception when insufficient_privilege then null;end;" for c in calls)
    # The zero synthetic UUID is never an actual app test identity; no rows
    # are created. The permission path must deny before any fee operation.
    negative="""set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $fee_live_auth$
declare z uuid := '00000000-0000-0000-0000-000000000000'; r text; object_oid oid;
begin
 if auth.uid() is distinct from z or current_user <> 'authenticated' then raise exception 'Fee auth sentinel failed';end if;
 foreach r in array array['public.fee_courses','public.athlete_fee_settings','public.fee_deadlines','public.monthly_fees','public.practice_week_090','sakura_sibling_fee_v1.settings','sakura_sibling_fee_v1.issuance_receipts'] loop
  select c.oid into object_oid from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname||'.'||c.relname=r;
  if object_oid is null or not row_security_active(object_oid::regclass) then raise exception 'Fee RLS inactive: %',r;end if;
 end loop;
"""+block(CALLS[stage])+"""
end $fee_live_auth$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
select set_config('request.jwt.claims','{"role":"anon"}',true);
do $fee_live_anon$
declare z uuid := '00000000-0000-0000-0000-000000000000';
begin
 if auth.uid() is not null or current_user <> 'anon' then raise exception 'Anonymous identity not empty';end if;
"""+block(CALLS[stage])+"""
end $fee_live_anon$;
reset role;
"""
    return source[:-len('commit;\n')]+negative+'\ncommit;\n'
if __name__=='__main__':
    stage=int(sys.argv[1]);src,dst=map(Path,sys.argv[2:4]);assert not dst.exists();dst.write_text(make(stage,src.read_text()))
