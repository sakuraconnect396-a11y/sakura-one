-- Draft only. Apply to isolated test database first.
begin;
create schema if not exists private;
create table public.training_log_corrections (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null,
 athlete_id uuid not null,
 log_id uuid not null,
 corrected_by uuid not null,
 corrected_at timestamptz not null default now(),
 reason text check (reason is null or length(btrim(reason)) between 1 and 1000),
 before_values jsonb not null,
 after_values jsonb not null,
 foreign key (team_id,athlete_id) references public.athletes(team_id,id)
);
alter table public.training_log_corrections enable row level security;
revoke all on public.training_log_corrections from public,anon,authenticated;
grant select on public.training_log_corrections to authenticated;
create policy correction_coach_read on public.training_log_corrections for select to authenticated using (public.is_team_coach(team_id));
-- Block unaudited direct coach edits. The audited RPC runs under the
-- table owner's privileges; clients may never assume that role.
-- Athlete self-edits remain available under existing RLS.
create function private.guard_coach_training_edit()
returns trigger language plpgsql security invoker set search_path='' as $$
begin
 if current_user in ('authenticated','anon') and public.is_team_coach(old.team_id)
 and (old.log_date is distinct from new.log_date or old.detail is distinct from new.detail or old.times is distinct from new.times or old.distance_km is distinct from new.distance_km)
 then raise exception 'Use audited correction RPC' using errcode='42501'; end if;
 return new;
end $$;
revoke all on function private.guard_coach_training_edit() from public,anon,authenticated;
create trigger guard_coach_training_edit before update on public.training_logs
for each row execute function private.guard_coach_training_edit();
create function private.correct_training_log(p_team uuid,p_athlete uuid,p_log uuid,p_expected jsonb,p_detail text,p_times text,p_distance numeric,p_reason text)
returns uuid language plpgsql security definer set search_path='' as $$
declare old_row public.training_logs%rowtype; old_values jsonb; new_values jsonb; correction_id uuid;
begin
 if auth.uid() is null or not public.is_team_coach(p_team) then raise exception 'Not authorized' using errcode='42501'; end if;
 if p_detail is null or length(btrim(p_detail)) not between 1 and 20000 or length(coalesce(p_times,''))>20000 or p_distance<0 or length(btrim(coalesce(p_reason,'')))>1000 then raise exception 'Invalid correction'; end if;
 select * into strict old_row from public.training_logs where id=p_log and team_id=p_team and athlete_id=p_athlete for update;
 old_values:=jsonb_build_object('detail',old_row.detail,'times',old_row.times,'distance_km',old_row.distance_km);
 if old_values is distinct from p_expected then raise exception 'Record changed; reload'; end if;
 if old_values=jsonb_build_object('detail',btrim(p_detail),'times',p_times,'distance_km',p_distance) then return null; end if;
 update public.training_logs set detail=btrim(p_detail),times=p_times,distance_km=p_distance where id=p_log and team_id=p_team and athlete_id=p_athlete returning jsonb_build_object('detail',detail,'times',times,'distance_km',distance_km) into new_values;
 if old_values=new_values then return null; end if;
 insert into public.training_log_corrections(team_id,athlete_id,log_id,corrected_by,reason,before_values,after_values) values(p_team,p_athlete,p_log,auth.uid(),nullif(btrim(p_reason),''),old_values,new_values) returning id into correction_id;
 return correction_id;
end $$;
revoke all on function private.correct_training_log(uuid,uuid,uuid,jsonb,text,text,numeric,text) from public,anon,authenticated;
grant usage on schema private to authenticated;
grant execute on function private.correct_training_log(uuid,uuid,uuid,jsonb,text,text,numeric,text) to authenticated;
create function public.correct_training_log(p_team uuid,p_athlete uuid,p_log uuid,p_expected jsonb,p_detail text,p_times text,p_distance numeric,p_reason text)
returns uuid language sql security invoker set search_path='' as $$ select private.correct_training_log(p_team,p_athlete,p_log,p_expected,p_detail,p_times,p_distance,p_reason) $$;
revoke all on function public.correct_training_log(uuid,uuid,uuid,jsonb,text,text,numeric,text) from public,anon,authenticated;
grant execute on function public.correct_training_log(uuid,uuid,uuid,jsonb,text,text,numeric,text) to authenticated;
commit;
-- Release blockers: verify private schema exposure and privileged legacy RPCs,
-- custom metric integration, role isolation, and concurrent edits. Direct client coach
-- changes to detail/times/distance require the audited RPC. The training date
-- is editable only through the athlete self-edit path.
