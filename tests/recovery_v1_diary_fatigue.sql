-- Run only against the disposable candidate restored by run_release_recovery_040.sh.
begin;
create function pg_temp.diary_fatigue() returns numeric language sql as $$
 select (v->>'numeric_value')::numeric
 from jsonb_array_elements(public.read_health_040(
  '00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',
  '2026-12-08','2026-12-08',array['diary_fatigue'])) v
 where v->>'id'='70000000-0000-0000-0000-000000000001'
$$;
create function pg_temp.edit_session(scores jsonb) returns uuid language sql as $$
 select public.save_training_session_039(
  '70000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001',
  '20000000-0000-0000-0000-000000000001','2026-12-08','架空の日誌（復元検証）',
  '{}',scores,null,null,'morning',30,true)
$$;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$ begin
 if pg_temp.diary_fatigue() is distinct from 6 then
  raise exception 'Restored legacy fatigue score changed'; end if;
 perform pg_temp.edit_session('{"distance_km":4.25}');
 if pg_temp.diary_fatigue() is distinct from 6 then
  raise exception 'Restored fatigue score lost on legacy edit'; end if;
 perform pg_temp.edit_session('{"distance_km":4.25,"fatigue":9}');
 if pg_temp.diary_fatigue() is distinct from 9 then
  raise exception 'Athlete cannot save fatigue after restore'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if pg_temp.diary_fatigue() is not null then
  raise exception 'Restored fatigue visible to linked guardian without consent'; end if;
end $$;
rollback;
