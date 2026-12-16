-- Isolated Auth browser fixture. Invite functions mirror the read-only production catalog.
alter table public.parent_links add primary key(team_id,athlete_id,parent_user_id);
alter table public.parent_links enable row level security;
grant select on public.parent_links to authenticated;
create policy own_parent_links on public.parent_links for select to authenticated
using (public.is_team_member(team_id) and (parent_user_id=auth.uid() or public.is_team_coach(team_id)));

create table public.team_invites(
 id uuid primary key default gen_random_uuid(), team_id uuid not null, athlete_id uuid not null,
 code uuid unique not null default gen_random_uuid(), role text not null, created_by uuid not null,
 expires_at timestamptz not null default now()+interval '7 days', used_at timestamptz,
 used_by uuid, revoked_at timestamptz
);

CREATE OR REPLACE FUNCTION public.accept_invite(p_code uuid)
 RETURNS uuid
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  inv public.team_invites%ROWTYPE;
  uid uuid := auth.uid();
BEGIN
  IF uid IS NULL THEN
    RAISE EXCEPTION 'Login required';
  END IF;

  SELECT * INTO inv
  FROM public.team_invites
  WHERE code = p_code
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Invalid invite';
  END IF;

  IF inv.used_at IS NOT NULL
    OR inv.revoked_at IS NOT NULL
    OR inv.expires_at <= now()
  THEN
    RAISE EXCEPTION 'Invite unavailable';
  END IF;

  PERFORM 1 FROM public.athletes
  WHERE id = inv.athlete_id
    AND team_id = inv.team_id
    AND status = 'active'
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Athlete unavailable';
  END IF;

  IF inv.role = 'athlete' THEN

    UPDATE public.athletes
    SET user_id = uid
    WHERE id = inv.athlete_id
      AND team_id = inv.team_id
      AND (user_id IS NULL OR user_id = uid);

    IF NOT FOUND THEN
      RAISE EXCEPTION 'Already linked';
    END IF;

  ELSIF inv.role = 'parent' THEN

    INSERT INTO public.parent_links (
      team_id, athlete_id, parent_user_id
    )
    VALUES (
      inv.team_id, inv.athlete_id, uid
    )
    ON CONFLICT DO NOTHING;

  ELSE
    RAISE EXCEPTION 'Invalid role';
  END IF;

  INSERT INTO public.team_members (
    team_id, user_id, role
  )
  VALUES (
    inv.team_id, uid, inv.role
  )
  ON CONFLICT DO NOTHING;

  UPDATE public.team_invites
  SET used_at = now(), used_by = uid
  WHERE id = inv.id;

  RETURN inv.team_id;
END;
$function$;

CREATE OR REPLACE FUNCTION public.create_invite(p_team_id uuid, p_athlete_id uuid, p_role text)
 RETURNS uuid
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  new_code uuid;
BEGIN
  IF auth.uid() IS NULL
    OR NOT public.is_team_coach(p_team_id)
  THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  IF p_role IS NULL
    OR p_role NOT IN ('athlete', 'parent')
  THEN
    RAISE EXCEPTION 'Invalid role';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM public.athletes
    WHERE id = p_athlete_id
    AND team_id = p_team_id
    AND status = 'active'
  ) THEN
    RAISE EXCEPTION 'Invalid athlete';
  END IF;

  INSERT INTO public.team_invites (
    team_id,
    athlete_id,
    role,
    created_by
  )
  VALUES (
    p_team_id,
    p_athlete_id,
    p_role,
    auth.uid()
  )
  RETURNING code INTO new_code;

  RETURN new_code;
END;
$function$;

revoke all on function public.create_invite(uuid,uuid,text),public.accept_invite(uuid) from public;
grant execute on function public.create_invite(uuid,uuid,text),public.accept_invite(uuid) to authenticated;

insert into public.athletes(id,team_id,status,name) values
 ('11000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','active','Synthetic B'),
 ('11000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000001','active','Synthetic C'),
 ('11000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000001','active','Synthetic unrelated');

insert into public.training_logs(team_id,athlete_id,log_date,detail)
select team_id,id,'2026-12-11',name||' diary' from public.athletes where id::text like '11000000-%';

create table public.monthly_fees(
 team_id uuid,athlete_id uuid,billing_month date,course_name text,base_amount int,discount_amount int not null default 0,
 amount int generated always as (base_amount-discount_amount) stored,
 payment_method text,due_date date,payment_status text default 'unpaid',unique(team_id,athlete_id,billing_month)
);
alter table public.monthly_fees enable row level security;
grant select on public.monthly_fees to authenticated;
create policy own_fees on public.monthly_fees for select to authenticated using (public.is_team_coach(team_id) or public.can_manage_attendance(team_id,athlete_id));
insert into public.monthly_fees(team_id,athlete_id,billing_month,base_amount,payment_method,due_date,payment_status)
select team_id,id,'2026-12-01',1000*row_number() over(order by name),'cash','2026-12-25','unpaid'
from public.athletes where name in ('Synthetic A','Synthetic B','Synthetic C','Synthetic unrelated');

create table public.competition_records(
 id uuid primary key default gen_random_uuid(),team_id uuid,athlete_id uuid,competition_date date,
 competition_name text,event text,result_value numeric,result_unit text,approval_status text,official boolean,wind numeric
);
alter table public.competition_records enable row level security;
grant select on public.competition_records to authenticated;
create policy own_records on public.competition_records for select to authenticated using (public.fixture_read(team_id,athlete_id));
insert into public.competition_records(team_id,athlete_id,competition_date,competition_name,event,result_value,result_unit,approval_status,official)
select team_id,id,'2026-12-11',name||' meet','100m',15,'seconds','approved',true from public.athletes where name like 'Synthetic %';

create table public.team_events(
 team_id uuid,id uuid,title text,event_date date,event_type text,cancelled boolean,attendance_required boolean,location text,
 primary key(team_id,id)
);
create table public.event_attendance(
 team_id uuid,event_id uuid,athlete_id uuid,status text,reason text,
 updated_at timestamptz not null default now(), updated_by uuid,
 primary key(team_id,event_id,athlete_id),
 foreign key(team_id,event_id) references public.team_events(team_id,id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id)
);
create function public.update_attendance_time() returns trigger
language plpgsql set search_path='' as $$
begin
 new.updated_at := now();
 new.updated_by := auth.uid();
 if new.status='attending' then new.reason := null; end if;
 return new;
end $$;
revoke all on function public.update_attendance_time() from public,anon,authenticated;
create trigger attendance_time_update before update on public.event_attendance
for each row execute function public.update_attendance_time();
alter table public.event_attendance enable row level security;
grant select on public.team_events,public.event_attendance to authenticated;
grant update(status,reason) on public.event_attendance to authenticated;
create policy own_attendance_read on public.event_attendance for select to authenticated using (public.is_team_coach(team_id) or public.can_manage_attendance(team_id,athlete_id));
create policy own_attendance_update on public.event_attendance for update to authenticated
using((public.is_team_coach(team_id) or public.can_manage_attendance(team_id,athlete_id)) and exists(
 select 1 from public.team_events e where e.team_id=event_attendance.team_id and e.id=event_attendance.event_id and not e.cancelled and e.attendance_required
)) with check(public.is_team_coach(team_id) or public.can_manage_attendance(team_id,athlete_id));
insert into public.team_events
select team_id,id,name||' practice','2026-12-12','practice',false,true,'Fixture East' from public.athletes where name like 'Synthetic %';
insert into public.event_attendance(team_id,event_id,athlete_id,status,reason) select team_id,id,id,'attending',null from public.team_events;

-- The parent must link all three athletes from scratch in the browser.
delete from public.parent_links where parent_user_id='10000000-0000-0000-0000-000000000003';
delete from public.team_members where user_id='10000000-0000-0000-0000-000000000003' and role='parent';

insert into public.athlete_locations(team_id,athlete_id,location_id)
select a.team_id,a.id,l.id from public.athletes a join public.team_locations l using(team_id)
where a.name='Synthetic A';

insert into public.team_events
select team_id,id,'Additional practice','2026-12-12','practice',false,true,name
from public.team_locations where name in ('Fixture West','Fixture Central');

insert into public.event_attendance(team_id,event_id,athlete_id,status,reason)
select e.team_id,e.id,a.id,'attending',null
from public.team_events e join public.athletes a using(team_id)
where e.title='Additional practice' and a.name='Synthetic A';

-- Match the production natural key for duplicate competition records.
create unique index competition_unique_record on public.competition_records
(team_id,athlete_id,competition_date,lower(btrim(competition_name)),event,result_value,result_unit);
do $$
begin
  insert into public.competition_records(team_id,athlete_id,competition_date,competition_name,event,result_value,result_unit)
  select team_id,athlete_id,competition_date,' synthetic a MEET ',event,result_value,result_unit
  from public.competition_records where competition_name='Synthetic A meet';
  raise exception 'Duplicate competition result was accepted';
exception when unique_violation then null;
end $$;
