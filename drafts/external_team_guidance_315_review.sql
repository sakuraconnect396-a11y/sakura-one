-- Isolated archive only. No table grants, policy replacement or production migration.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes'
 or current_user<>'postgres' or to_regprocedure('public.create_team(text)') is not null
 or to_regprocedure('sakura_external_provision_315.read_scope(uuid)') is null
 or to_regclass('public.staff_feedback_040') is null
 then raise exception 'Isolated external-team archive required'; end if;
end $guard$;

-- Operator must independently confirm the representative and match both fields.
create function sakura_external_provision_315.provision_verified(
 p_request uuid,p_team uuid,p_manager uuid,p_name text,p_verified_email text
) returns uuid language plpgsql security invoker set search_path='' as $$
begin
 if current_user<>'postgres' then raise insufficient_privilege; end if;
 perform 1 from auth.users u where u.id=p_manager and u.email_confirmed_at is not null
 and not u.is_anonymous and u.deleted_at is null and nullif(btrim(u.email),'') is not null
 and lower(btrim(u.email))=lower(btrim(p_verified_email))
 and (u.banned_until is null or u.banned_until<=clock_timestamp()) for share;
 if not found then raise insufficient_privilege; end if;
 return sakura_external_provision_315.provision(p_request,p_team,p_manager,p_name);
end $$;
revoke all on function sakura_external_provision_315.provision_verified from public,anon,authenticated,service_role;

-- Current roster only. Makeup guests never become assigned athletes.
create function sakura_external_provision_315.guidance_scope(t uuid,a uuid)
returns uuid language plpgsql security invoker set search_path='' as $$
declare g uuid; sites uuid[]; manager boolean;
begin
 select r.request_id into g from sakura_external_provision_315.coach_receipts r
 where r.team_id=t and r.coach_id=auth.uid() and r.access_kind='location_coach'
 and r.revoked_at is null for share;
 if not found then raise insufficient_privilege; end if;
 select s.is_manager,s.sites into strict manager,sites from sakura_external_provision_315.read_scope(t) s;
 if manager then raise insufficient_privilege; end if;
 perform 1 from public.athletes x join public.team_members m on m.team_id=x.team_id
 and m.user_id=x.user_id and m.role='athlete'
 join public.athlete_locations al on al.athlete_id=x.id and al.team_id=x.team_id
 join public.team_locations l on l.team_id=x.team_id and l.id=al.location_id and l.is_active
 where x.id=a and x.team_id=t and x.status='active' and l.id=any(sites)
 for share of x,m,al,l;
 if not found then raise insufficient_privilege; end if;
 return g;
end $$;
revoke all on function sakura_external_provision_315.guidance_scope from public,anon,authenticated,service_role;

create function public.external_location_progress_315(p_team uuid,p_athlete uuid)
returns table(team_id uuid,athlete_id uuid,grant_id uuid,kind text,item_id uuid,day date,summary text)
language plpgsql security definer set search_path='' as $$
declare g uuid; sites uuid[];
begin
 g:=sakura_external_provision_315.guidance_scope(p_team,p_athlete);
 select s.sites into sites from sakura_external_provision_315.read_scope(p_team) s;
 -- Allowlist practice text only. No feelings, health columns, personal notes,
 -- ranking visibility, fees or unapproved results.
 return query
 (select p_team,p_athlete,g,'diary'::text,d.id,d.log_date,
  split_part(d.detail,E'\n\n【選手の感想】\n',1)
  from public.training_logs d where d.team_id=p_team and d.athlete_id=p_athlete
  and (d.location_id is null or d.location_id=any(sites))
  order by d.log_date desc,d.id limit 30)
 union all
 (select p_team,p_athlete,g,'record'::text,r.id,r.competition_date,
  concat(r.event,' ',r.result_value,case r.result_unit when 'seconds' then '秒' when 'meters' then 'm' else '点' end)
  from public.competition_records r where r.team_id=p_team and r.athlete_id=p_athlete
  and r.approval_status='approved' order by r.competition_date desc,r.id limit 30);
end $$;

create table sakura_external_provision_315.guidance_receipts(
 request_id uuid primary key,grant_id uuid not null references sakura_external_provision_315.coach_receipts,
 team_id uuid not null,athlete_id uuid not null,kind text not null,item_id uuid not null
);
alter table sakura_external_provision_315.guidance_receipts enable row level security;
revoke all on sakura_external_provision_315.guidance_receipts from public,anon,authenticated,service_role;
create function public.external_location_guide_315(p_team uuid,p_athlete uuid,p_grant uuid,
 p_kind text,p_item uuid,p_body text,p_request uuid)
returns uuid language plpgsql security definer set search_path='' as $$
declare g uuid; msg text:=btrim(p_body); prefix text; log uuid;
begin
 g:=sakura_external_provision_315.guidance_scope(p_team,p_athlete);
 if g is distinct from p_grant then raise insufficient_privilege; end if;
 if p_request is null or msg is null or length(msg) not between 1 and 1600 or msg !~ '[^[:space:]]'
 then raise exception 'Invalid instruction' using errcode='22023'; end if;
 if p_kind='diary' then
  select d.id into log from public.training_logs d where d.id=p_item and d.team_id=p_team and d.athlete_id=p_athlete
   and (d.location_id is null or exists(select from sakura_external_provision_315.read_scope(p_team) s where d.location_id=any(s.sites))) for share;
  if not found then raise insufficient_privilege; end if;
 elsif p_kind='record' then
  select concat('【',r.competition_date,' ',r.event,'】') into prefix from public.competition_records r
   where r.id=p_item and r.team_id=p_team and r.athlete_id=p_athlete and r.approval_status='approved' for share;
  if not found then raise insufficient_privilege; end if;
  msg:=prefix||msg;
 else raise insufficient_privilege; end if;
 insert into sakura_external_provision_315.guidance_receipts values(p_request,g,p_team,p_athlete,p_kind,p_item)
 on conflict do nothing;
 if found then
  insert into public.staff_feedback_040(id,team_id,athlete_id,author,log_id,body)
  values(p_request,p_team,p_athlete,auth.uid(),log,msg);
 elsif not exists(select from sakura_external_provision_315.guidance_receipts x
  join public.staff_feedback_040 f on f.id=x.request_id and f.team_id=x.team_id and f.athlete_id=x.athlete_id
  where x.request_id=p_request and x.grant_id=g and x.team_id=p_team and x.athlete_id=p_athlete
  and x.kind=p_kind and x.item_id=p_item and f.author=auth.uid() and f.body=msg) then
  raise exception 'Instruction conflict' using errcode='PT409';
 end if;
 return p_request;
end $$;
revoke all on function public.external_location_progress_315,public.external_location_guide_315 from public,anon,authenticated,service_role;
grant execute on function public.external_location_progress_315,public.external_location_guide_315 to authenticated;
commit;
