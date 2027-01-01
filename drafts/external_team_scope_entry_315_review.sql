-- Isolated review only. Discover the signed-in coach's own scoped assignments.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes'
 or current_user<>'postgres' or to_regprocedure('sakura_external_provision_315.read_scope(uuid)') is null
 or to_regprocedure('public.create_team(text)') is not null then raise exception 'Isolated review only'; end if;
end $guard$;
create function public.external_my_location_teams_315()
returns table(team_id uuid,team_name text,locations jsonb)
language plpgsql stable security definer set search_path='' as $body$
declare v_user uuid:=auth.uid(); candidate record; v_manager boolean; v_sites uuid[];
begin
 if v_user is null or not exists(select from auth.users u join auth.sessions s on s.user_id=u.id
 where u.id=v_user and s.id::text=auth.jwt()->>'session_id' and coalesce(auth.jwt()->>'is_anonymous','false')='false'
 and (s.not_after is null or s.not_after>statement_timestamp()) and u.email is not null and u.email_confirmed_at is not null
 and not u.is_anonymous and u.deleted_at is null and (u.banned_until is null or u.banned_until<=statement_timestamp()))
 then raise exception 'Access unavailable' using errcode='42501'; end if;
 -- Candidates are only the caller's receipts. Do not pass an arbitrary team
 -- identifier or discover unrelated accounts. Independent legacy memberships
 -- are neither created nor changed, even if another team has the same name.
 for candidate in
  select r.team_id,t.name from sakura_external_provision_315.coach_receipts r
  join public.teams t on t.id=r.team_id
  where r.coach_id=v_user and r.access_kind='location_coach' and r.revoked_at is null
  order by t.name,r.team_id
 loop
  begin
   select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(candidate.team_id) sc;
  exception when insufficient_privilege then
   continue;
  end;
  if not v_manager then
   return query select candidate.team_id,candidate.name::text,
    coalesce((select jsonb_agg(jsonb_build_object('id',l.id,'name',l.name) order by l.name,l.id)
     from public.team_locations l where l.team_id=candidate.team_id and l.id=any(v_sites) and l.is_active),'[]'::jsonb);
  end if;
 end loop;
end $body$;
revoke all on function public.external_my_location_teams_315() from public,anon,authenticated,service_role;
grant execute on function public.external_my_location_teams_315() to authenticated;
commit;
