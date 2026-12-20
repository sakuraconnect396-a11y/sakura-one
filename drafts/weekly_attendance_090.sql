-- Calendar preferences are independent of billing and roster membership.
create table public.practice_week_090 (
 team_id uuid not null, athlete_id uuid not null,
 course text not null check(course in ('weekly','free')),
 days integer not null check(days between 1 and 127 and (course='free' or (days & (days-1))=0)),
 revision uuid not null default gen_random_uuid(),
 primary key(team_id,athlete_id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);
create table public.practice_absence_090 (
 team_id uuid not null, athlete_id uuid not null, practice_date date not null,
 reason text not null check(char_length(btrim(reason)) between 1 and 200 and reason ~ '[^[:space:]]'),
 revision uuid not null default gen_random_uuid(),
 primary key(team_id,athlete_id,practice_date),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);
alter table public.practice_week_090 enable row level security;
alter table public.practice_absence_090 enable row level security;
revoke all on public.practice_week_090,public.practice_absence_090 from public,anon,authenticated;
grant select,insert on public.practice_week_090,public.practice_absence_090 to authenticated;
grant update(course,days,revision) on public.practice_week_090 to authenticated;
grant delete on public.practice_absence_090 to authenticated;
create policy family_week on public.practice_week_090 for all to authenticated
 using(public.can_manage_attendance(team_id,athlete_id))
 with check(public.can_manage_attendance(team_id,athlete_id));
create policy read_notice on public.practice_absence_090 for select to authenticated
 using(public.can_manage_attendance(team_id,athlete_id) or public.is_team_coach(team_id));
create policy send_notice on public.practice_absence_090 for insert to authenticated
 with check(public.can_manage_attendance(team_id,athlete_id)
 and practice_date >= (now() at time zone 'Asia/Tokyo')::date
 and exists(select 1 from public.practice_week_090 w where w.team_id=practice_absence_090.team_id
 and w.athlete_id=practice_absence_090.athlete_id and (w.days & (1<<extract(dow from practice_date)::int))<>0));
create policy undo_notice on public.practice_absence_090 for delete to authenticated
 using(public.can_manage_attendance(team_id,athlete_id) and practice_date >= (now() at time zone 'Asia/Tokyo')::date);
