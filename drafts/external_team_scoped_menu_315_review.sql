-- Isolated review only; explicit target menu publishing, no legacy write grant.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes' or current_user<>'postgres'
 or to_regprocedure('sakura_external_provision_315.read_scope(uuid)') is null or to_regprocedure('public.create_team(text)') is not null
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('public.notify_training_menu()')) is distinct from '807b6c7bb47e33fdfd7d29f8c221888a'
 or exists(select from pg_proc where oid=to_regprocedure('public.notify_training_menu()') and (pg_get_userbyid(proowner)<>'postgres' or has_function_privilege('anon',oid,'EXECUTE') or has_function_privilege('authenticated',oid,'EXECUTE')))
 then raise exception 'Isolated menu review only; check trigger drift'; end if;
end $guard$;
create table sakura_external_provision_315.menu_receipts(
 request_id uuid primary key,menu_id uuid not null unique,team_id uuid not null,grant_id uuid not null references sakura_external_provision_315.coach_receipts(request_id),actor_id uuid not null,location_id uuid not null,
 training_date date not null,detail text not null,notes text,target_ids uuid[] not null
);
alter table sakura_external_provision_315.menu_receipts enable row level security;
revoke all on sakura_external_provision_315.menu_receipts from public,anon,authenticated,service_role;

-- Only selected active athlete/linked parent with the explicit membership may
-- receive/read the new menu. Manager retains ordinary full team management.
create function sakura_external_provision_315.menu_recipient(p_team uuid,p_menu uuid,p_user uuid)
returns boolean language sql stable security invoker set search_path='' as $body$
 select exists(select from auth.users u where u.id=p_user and u.email_confirmed_at is not null and u.email is not null
 and not u.is_anonymous and u.deleted_at is null and (u.banned_until is null or u.banned_until<=statement_timestamp()))
 and exists(select from public.training_targets t join public.athletes a on a.team_id=t.team_id and a.id=t.athlete_id
 join public.team_members m on m.team_id=a.team_id and m.user_id=p_user
 where t.team_id=p_team and t.menu_id=p_menu and a.status='active'
 and ((m.role='athlete' and a.user_id=m.user_id) or (m.role='parent' and exists(select from public.parent_links p
 where p.team_id=a.team_id and p.athlete_id=a.id and p.parent_user_id=m.user_id))))
$body$;
revoke all on function sakura_external_provision_315.menu_recipient(uuid,uuid,uuid) from public,anon,authenticated,service_role;
create function sakura_external_provision_315.menu_read_allowed(p_team uuid,p_menu uuid)
returns boolean language sql stable security definer set search_path='' as $body$
 select not exists(select from sakura_external_provision_315.menu_receipts r where r.team_id=p_team and r.menu_id=p_menu)
 or (exists(select from auth.sessions s join auth.users u on u.id=s.user_id where s.user_id=auth.uid() and s.id::text=auth.jwt()->>'session_id'
 and coalesce(auth.jwt()->>'is_anonymous','false')='false' and (s.not_after is null or s.not_after>statement_timestamp())
 and u.email_confirmed_at is not null and u.email is not null and not u.is_anonymous and u.deleted_at is null
 and (u.banned_until is null or u.banned_until<=statement_timestamp()))
 and (exists(select from public.team_members m where m.team_id=p_team and m.user_id=auth.uid() and m.role='coach')
 or (exists(select from public.training_menus m where m.team_id=p_team and m.id=p_menu and not m.draft)
 and sakura_external_provision_315.menu_recipient(p_team,p_menu,auth.uid()))))
$body$;
revoke all on function sakura_external_provision_315.menu_read_allowed(uuid,uuid) from public,anon,authenticated,service_role;
grant execute on function sakura_external_provision_315.menu_read_allowed(uuid,uuid) to authenticated;
create policy scoped_menu_315 on public.training_menus as restrictive for select to authenticated using(sakura_external_provision_315.menu_read_allowed(team_id,id));
create function sakura_external_provision_315.menu_target_read_allowed(p_team uuid,p_menu uuid,p_athlete uuid)
returns boolean language sql stable security definer set search_path='' as $body$
 select not exists(select from sakura_external_provision_315.menu_receipts r where r.team_id=p_team and r.menu_id=p_menu)
 or (sakura_external_provision_315.menu_read_allowed(p_team,p_menu) and (
 exists(select from public.team_members m where m.team_id=p_team and m.user_id=auth.uid() and m.role='coach')
 or exists(select from public.athletes a join public.team_members m on m.team_id=a.team_id and m.user_id=auth.uid()
 where a.team_id=p_team and a.id=p_athlete and a.status='active'
 and ((m.role='athlete' and a.user_id=m.user_id) or (m.role='parent' and exists(select from public.parent_links p
 where p.team_id=a.team_id and p.athlete_id=a.id and p.parent_user_id=m.user_id))))))
$body$;
revoke all on function sakura_external_provision_315.menu_target_read_allowed(uuid,uuid,uuid) from public,anon,authenticated,service_role;
grant execute on function sakura_external_provision_315.menu_target_read_allowed(uuid,uuid,uuid) to authenticated;
create policy scoped_menu_target_315 on public.training_targets as restrictive for select to authenticated using(sakura_external_provision_315.menu_target_read_allowed(team_id,menu_id,athlete_id));
create policy scoped_menu_notice_315 on public.notifications as restrictive for select to authenticated
 using(notification_type is distinct from 'training' or title is distinct from '練習メニューのお知らせ' or reference_id is null or sakura_external_provision_315.menu_read_allowed(team_id,reference_id));

-- Keep original trigger and ACL for legacy rows; new menus use explicit role
-- and current account checks even if target/parent links contain old data.
CREATE OR REPLACE FUNCTION public.notify_training_menu()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  IF NEW.draft = false AND EXISTS(select from sakura_external_provision_315.menu_receipts r where r.team_id=NEW.team_id and r.menu_id=NEW.id) THEN
    INSERT INTO public.notifications(team_id,user_id,notification_type,title,body,reference_id)
     SELECT DISTINCT NEW.team_id,m.user_id,'training','練習メニューのお知らせ','練習メニューをご確認ください。',NEW.id
     FROM public.team_members m WHERE m.team_id=NEW.team_id AND m.user_id IS DISTINCT FROM auth.uid()
     AND sakura_external_provision_315.menu_recipient(NEW.team_id,NEW.id,m.user_id);
    RETURN NEW;
  END IF;
  IF NEW.draft = false THEN
    INSERT INTO public.notifications (
      team_id, user_id, notification_type,
      title, body, reference_id
    )
    SELECT DISTINCT
      NEW.team_id,
      m.user_id,
      'training',
      '練習メニューのお知らせ',
      '練習メニューをご確認ください。',
      NEW.id
    FROM public.team_members m
    JOIN public.training_targets t
      ON t.team_id = NEW.team_id
      AND t.menu_id = NEW.id
    JOIN public.athletes a
      ON a.team_id = t.team_id
      AND a.id = t.athlete_id
    WHERE m.team_id = NEW.team_id
    AND a.status = 'active'
    AND m.user_id IS DISTINCT FROM auth.uid()
    AND (
      a.user_id = m.user_id
      OR EXISTS (
        SELECT 1 FROM public.parent_links p
        WHERE p.team_id = a.team_id
        AND p.athlete_id = a.id
        AND p.parent_user_id = m.user_id
      )
    );
  END IF;

  RETURN NEW;
END;
$function$;


create function public.external_location_publish_menu_315(p_request uuid,p_menu uuid,p_team uuid,p_location uuid,p_date date,p_detail text,p_notes text,p_athletes uuid[])
returns uuid language plpgsql security definer set search_path='' as $body$
declare v_user uuid:=auth.uid(); v_manager boolean; v_sites uuid[]; v_rep uuid; v_request uuid;
 v_detail text:=btrim(p_detail); v_notes text:=nullif(btrim(p_notes),''); v_ids uuid[]; v_actual uuid[]; v_prev sakura_external_provision_315.menu_receipts%rowtype;
begin
 if p_request is null or p_menu is null or p_request='00000000-0000-0000-0000-000000000000'::uuid or p_menu='00000000-0000-0000-0000-000000000000'::uuid
 or p_team is null or p_location is null or p_date is null or p_date<(now() at time zone 'Asia/Tokyo')::date or p_date>(now() at time zone 'Asia/Tokyo')::date+366
 or v_detail is null or length(v_detail) not between 1 and 10000 or coalesce(length(v_notes),0)>2000
 or coalesce(cardinality(p_athletes),0) not between 1 and 1000 or array_position(p_athletes,null::uuid) is not null
 then raise exception 'Invalid explicit menu' using errcode='22023'; end if;
 select array_agg(distinct x order by x) into v_ids from unnest(p_athletes) x;
 if cardinality(v_ids)<>cardinality(p_athletes) then raise exception 'Duplicate target' using errcode='22023'; end if;
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 if v_manager or not p_location=any(v_sites) then raise exception 'Access unavailable' using errcode='42501'; end if;
 select r.manager_id,r.request_id into v_rep,v_request from sakura_external_provision_315.coach_receipts r
 where r.team_id=p_team and r.coach_id=v_user and r.access_kind='location_coach' and r.revoked_at is null for share;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform 1 from auth.users u join auth.sessions s on s.user_id=u.id where u.id=v_user and s.id::text=auth.jwt()->>'session_id'
 and (s.not_after is null or s.not_after>clock_timestamp()) and u.email_confirmed_at is not null and u.email is not null
 and not u.is_anonymous and u.deleted_at is null and (u.banned_until is null or u.banned_until<=clock_timestamp()) for share of u,s;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform 1 from public.team_members m join auth.users u on u.id=m.user_id where m.team_id=p_team and m.user_id=v_rep and m.role='coach'
 and u.email_confirmed_at is not null and u.email is not null and not u.is_anonymous and u.deleted_at is null
 and (u.banned_until is null or u.banned_until<=clock_timestamp()) for share of m,u;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform pg_advisory_xact_lock(hashtextextended('external_menu_315:'||p_team::text,0));
 perform pg_advisory_xact_lock(hashtextextended('external_menu_request_315:'||p_request::text,0));
 perform 1 from public.team_locations l join sakura_external_provision_315.coach_location_scope s on s.location_id=l.id
 where l.team_id=p_team and l.id=p_location and s.request_id=v_request and l.is_active for share of l,s;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform 1 from public.athletes a join public.athlete_locations al on al.team_id=a.team_id and al.athlete_id=a.id
 where a.team_id=p_team and a.id=any(v_ids) and a.status='active' and al.location_id=p_location order by a.id for share of a,al;
 select array_agg(a.id order by a.id) into v_actual from public.athletes a join public.athlete_locations al on al.team_id=a.team_id and al.athlete_id=a.id
 where a.team_id=p_team and a.id=any(v_ids) and a.status='active' and al.location_id=p_location;
 if v_actual is distinct from v_ids then raise exception 'Target scope unavailable' using errcode='42501'; end if;
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 if v_manager or not p_location=any(v_sites) or not exists(select from auth.sessions s where s.user_id=v_user and s.id::text=auth.jwt()->>'session_id' and (s.not_after is null or s.not_after>clock_timestamp()))
 then raise exception 'Access unavailable' using errcode='42501'; end if;
 select * into v_prev from sakura_external_provision_315.menu_receipts r where r.request_id=p_request for update;
 if found then
  if v_prev.grant_id is distinct from v_request or (v_prev.menu_id,v_prev.team_id,v_prev.actor_id,v_prev.location_id,v_prev.training_date,v_prev.detail,v_prev.notes,v_prev.target_ids)
  is distinct from (p_menu,p_team,v_user,p_location,p_date,v_detail,v_notes,v_ids)
  or not exists(select from public.training_menus m where m.id=p_menu and m.team_id=p_team and not m.draft and m.training_date=p_date and m.detail=v_detail and m.notes is not distinct from v_notes
  and (select array_agg(t.athlete_id order by t.athlete_id) from public.training_targets t where t.team_id=p_team and t.menu_id=m.id)=v_ids)
  then raise exception 'Menu request conflict or changed' using errcode='PT409'; end if;
  return p_menu;
 end if;
 if exists(select from public.training_menus where id=p_menu) or exists(select from sakura_external_provision_315.menu_receipts where menu_id=p_menu) then raise exception 'Menu identifier conflict' using errcode='PT409'; end if;
 if exists(select from public.training_menus m where m.team_id=p_team and m.training_date=p_date and m.detail=v_detail and m.notes is not distinct from v_notes
 and (select array_agg(t.athlete_id order by t.athlete_id) from public.training_targets t where t.team_id=p_team and t.menu_id=m.id)=v_ids)
 then raise exception 'Duplicate targeted menu' using errcode='23505'; end if;
 insert into sakura_external_provision_315.menu_receipts values(p_request,p_menu,p_team,v_request,v_user,p_location,p_date,v_detail,v_notes,v_ids);
 insert into public.training_menus(id,team_id,training_date,detail,notes,draft) values(p_menu,p_team,p_date,v_detail,v_notes,true);
 insert into public.training_targets(team_id,menu_id,athlete_id) select p_team,p_menu,x from unnest(v_ids) x;
 update public.training_menus set draft=false where team_id=p_team and id=p_menu;
 return p_menu;
end $body$;
revoke all on function public.external_location_publish_menu_315(uuid,uuid,uuid,uuid,date,text,text,uuid[]) from public,anon,authenticated,service_role;
grant execute on function public.external_location_publish_menu_315(uuid,uuid,uuid,uuid,date,text,text,uuid[]) to authenticated;
-- Scoped menus have an explicit site even when every target also attends another site.
create or replace function public.external_location_menus_315(p_team uuid,p_first date,p_last date)
returns table(menu_id uuid,training_date date,detail text,notes text,draft boolean)
language plpgsql stable security definer set search_path='' as $body$
declare v_manager boolean; v_sites uuid[];
begin
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 perform sakura_external_provision_315.validate_calendar_window(p_first,p_last);
 return query select m.id,m.training_date,m.detail,m.notes,m.draft from public.training_menus m
 where m.team_id=p_team and m.training_date between p_first and p_last
 and (v_manager or (not m.draft
 and (not exists(select from sakura_external_provision_315.menu_receipts r where r.team_id=m.team_id and r.menu_id=m.id)
  or exists(select from sakura_external_provision_315.menu_receipts r where r.team_id=m.team_id and r.menu_id=m.id and r.location_id=any(v_sites)))
 and exists(select from public.training_targets t where t.team_id=m.team_id and t.menu_id=m.id)
 and not exists(select from public.training_targets t where t.team_id=m.team_id and t.menu_id=m.id
 and not exists(select from public.athlete_locations al join public.athletes a on a.team_id=al.team_id and a.id=al.athlete_id
 where al.team_id=t.team_id and al.athlete_id=t.athlete_id and al.location_id=any(v_sites) and a.status='active'))))
 order by m.training_date,m.id;
end $body$;

-- Exact authorized readback for the creator, not a second publish operation.
-- Return current values (not the original receipt snapshot) so manager edits
-- or deletion cannot be mistaken for the requested successful save.
create function public.external_location_menu_status_315(p_team uuid,p_menu uuid)
returns table(menu_id uuid,location_id uuid,training_date date,detail text,notes text,target_ids uuid[])
language plpgsql stable security definer set search_path='' as $body$
declare v_manager boolean; v_sites uuid[];
begin
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 if v_manager then raise exception 'Use manager workflow' using errcode='42501'; end if;
 return query
 select m.id,r.location_id,m.training_date,m.detail,m.notes,targets.ids
 from sakura_external_provision_315.menu_receipts r join public.training_menus m on m.team_id=r.team_id and m.id=r.menu_id
 cross join lateral (select array_agg(t.athlete_id order by t.athlete_id) ids
 from public.training_targets t where t.team_id=m.team_id and t.menu_id=m.id) targets
 where r.team_id=p_team and r.menu_id=p_menu and r.actor_id=auth.uid() and r.location_id=any(v_sites)
 and exists(select from sakura_external_provision_315.coach_receipts g where g.request_id=r.grant_id and g.revoked_at is null)
 and not m.draft and coalesce(cardinality(targets.ids),0)>0
 and not exists(select from unnest(targets.ids) x where not exists(select from public.athletes a
 join public.athlete_locations al on al.team_id=a.team_id and al.athlete_id=a.id
 where a.team_id=p_team and a.id=x and a.status='active' and al.location_id=r.location_id));
end $body$;
revoke all on function public.external_location_menu_status_315(uuid,uuid) from public,anon,authenticated,service_role;
grant execute on function public.external_location_menu_status_315(uuid,uuid) to authenticated;
commit;
