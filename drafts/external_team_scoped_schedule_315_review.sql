-- Read-only isolated review; no live data, RLS change or new write grant.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes' or current_user<>'postgres'
 or to_regprocedure('sakura_external_provision_315.read_scope(uuid)') is null
 or to_regprocedure('public.create_team(text)') is not null then
  raise exception 'Isolated external-team review only'; end if;
end $guard$;

create function sakura_external_provision_315.validate_calendar_window(p_first date,p_last date)
returns void language plpgsql immutable security invoker set search_path='' as $body$
begin
 if p_first is null or p_last is null or p_first<date '2000-01-01' or p_last>date '2099-12-31'
 or p_last<p_first or p_last-p_first>61 then raise exception 'Invalid calendar window' using errcode='22023'; end if;
end $body$;
revoke all on function sakura_external_provision_315.validate_calendar_window(date,date) from public,anon,authenticated,service_role;

-- Explicit-location ordinary events only for scoped coaches. Null/ambiguous
-- location and private joint-target events are manager-only until a reviewed
-- targeted-event policy exists. Team-wide closures have a sanitized date-only card.
-- No fallback to free-text location matching.
create function public.external_location_events_315(p_team uuid,p_first date,p_last date)
returns table(event_id uuid,title text,event_type text,event_date date,end_date date,start_time time,end_time time,
 location_id uuid,location_name text,notes text,attendance_required boolean,cancelled boolean,calendar_closure boolean)
language plpgsql stable security definer set search_path='' as $body$
declare v_manager boolean; v_sites uuid[];
begin
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 perform sakura_external_provision_315.validate_calendar_window(p_first,p_last);
 return query select case when visible.full_detail then e.id end,
 case when visible.full_detail then e.title else 'チーム休み' end,
 case when visible.full_detail then e.event_type else 'other' end,
 e.event_date,e.end_date,case when visible.full_detail then e.start_time end,
 case when visible.full_detail then e.end_time end,
 case when visible.full_detail then e.calendar_location_id end,
 case when visible.full_detail then l.name end,case when visible.full_detail then e.notes end,
 case when visible.full_detail then e.attendance_required else false end,e.cancelled,e.calendar_closure
 from public.team_events e left join public.team_locations l on l.team_id=e.team_id and l.id=e.calendar_location_id
 cross join lateral (select (v_manager or coalesce(e.calendar_location_id=any(v_sites) and l.is_active
 and coalesce(to_jsonb(e)->>'joint_v1','false')='false',false)) full_detail) visible
 where e.team_id=p_team and e.event_date<=p_last and coalesce(e.end_date,e.event_date)>=p_first
 and (visible.full_detail or (cardinality(v_sites)>0 and e.calendar_location_id is null and e.calendar_closure and not e.cancelled
  and coalesce(to_jsonb(e)->>'joint_v1','false')='false'))
 order by e.event_date,e.start_time,e.id;
end $body$;

-- Existing explicit response rows only. Do not turn unregistered/hidden rows
-- into attendance counts or overwrite the planned vs actual distinctions.
-- Only return a response if both the event site and athlete belong to scope.
-- If its linked event isn't visible, hide its ID and reason (which may contain
-- identifying data about another site); clearly mark the link as restricted.
create function public.external_location_responses_315(p_team uuid,p_event uuid)
returns table(athlete_id uuid,athlete_name text,response_status text,reason text,related_event_id uuid,
 related_event_restricted boolean,updated_at timestamptz,editable boolean)
language plpgsql stable security definer set search_path='' as $body$
declare v_manager boolean; v_sites uuid[]; v_site uuid; v_editable_event boolean;
begin
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 select e.calendar_location_id,
  coalesce(not v_manager and e.event_type='practice' and not e.cancelled and not e.calendar_closure
   and e.attendance_required and e.event_date>=(now() at time zone 'Asia/Tokyo')::date,false)
 into v_site,v_editable_event from public.team_events e
 where e.team_id=p_team and e.id=p_event and (v_manager or (e.calendar_location_id=any(v_sites)
 and coalesce(to_jsonb(e)->>'joint_v1','false')='false'));
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 return query select a.id,a.name,r.status,
 case when hidden.value then null else r.reason end,
 case when hidden.value then null else r.related_event_id end,
 hidden.value,r.updated_at,
 -- This is only an advisory capability. The write RPC independently locks,
 -- rechecks session/assignment/athlete/event/makeup and compares the old row.
 coalesce(v_editable_event and a.status='active' and r.related_event_id is null
 and not exists(select from public.makeup_requests m where m.team_id=r.team_id and m.athlete_id=r.athlete_id
  and r.event_id in (m.source_event_id,m.target_event_id) and m.status in ('pending','approved')),false)
 from public.event_attendance r join public.athletes a on a.team_id=r.team_id and a.id=r.athlete_id
 left join public.team_events rel on rel.team_id=r.team_id and rel.id=r.related_event_id
 cross join lateral (select (not v_manager and r.related_event_id is not null and not coalesce(
 rel.calendar_location_id=any(v_sites) and coalesce(to_jsonb(rel)->>'joint_v1','false')='false',false)) value) hidden
 where r.team_id=p_team and r.event_id=p_event and (v_manager or exists(select from public.athlete_locations al
  where al.team_id=a.team_id and al.athlete_id=a.id and al.location_id=v_site))
 order by a.id;
end $body$;

-- Training menus have no site id. A targeted menu is readable only when
-- every target is within the coach's assigned sites. Mixed and untargeted
-- menus are withheld rather than exposing another site's notes or roster.
create function public.external_location_menus_315(p_team uuid,p_first date,p_last date)
returns table(menu_id uuid,training_date date,detail text,notes text,draft boolean)
language plpgsql stable security definer set search_path='' as $body$
declare v_manager boolean; v_sites uuid[];
begin
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 perform sakura_external_provision_315.validate_calendar_window(p_first,p_last);
 return query select m.id,m.training_date,m.detail,m.notes,m.draft from public.training_menus m
 where m.team_id=p_team and m.training_date between p_first and p_last
 and (v_manager or (not m.draft and exists(select from public.training_targets t where t.team_id=m.team_id and t.menu_id=m.id)
 and not exists(select from public.training_targets t where t.team_id=m.team_id and t.menu_id=m.id
 and not exists(select from public.athlete_locations al join public.athletes a on a.team_id=al.team_id and a.id=al.athlete_id
 where al.team_id=t.team_id and al.athlete_id=t.athlete_id and al.location_id=any(v_sites) and a.status='active'))))
 order by m.training_date,m.id;
end $body$;
revoke all on function public.external_location_events_315(uuid,date,date),public.external_location_responses_315(uuid,uuid),public.external_location_menus_315(uuid,date,date) from public,anon,authenticated,service_role;
grant execute on function public.external_location_events_315(uuid,date,date),public.external_location_responses_315(uuid,uuid),public.external_location_menus_315(uuid,date,date) to authenticated;
commit;
