-- Reversible containment only. Stop clients/workers first. Keep all rows and RLS.
begin;
set local lock_timeout='5s';
do $$begin
 if current_setting('sakura.isolated_joint_test',true) is distinct from 'yes'
 then raise exception 'rehearsal only'; end if;
end$$;
create or replace function sakura_private.joint_actor269() returns uuid
 language sql stable security definer set search_path='' as $$select null::uuid$$;
create or replace function private.coach_lesson_actor_v2() returns uuid
 language sql stable security definer set search_path='' as $$select null::uuid$$;
revoke execute on function public.create_joint_v1(uuid,uuid[],date[],jsonb),
 public.change_joint_v1(uuid,uuid,uuid[],uuid[],boolean),
 public.coach_lesson_bookings_read_v2(uuid,uuid,timestamptz,timestamptz),
 public.coach_lesson_booking_read_one_v2(uuid,uuid),
 public.coach_lesson_booking_write_v2(uuid,uuid,text,integer,uuid,jsonb,text,text,integer,text)
 from public,anon,authenticated;
commit;
