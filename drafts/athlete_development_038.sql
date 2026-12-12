begin;

-- Reuse team/athlete membership and parent links, with withdrawn athletes excluded for families.
create function private.development_read_038(t uuid,a uuid) returns boolean language sql stable security invoker set search_path='' as $$
 select public.is_team_coach(t) or public.can_manage_attendance(t,a)
$$;
create function private.development_self_038(t uuid,a uuid) returns boolean language sql stable security invoker set search_path='' as $$
 select public.is_team_member(t) and exists(select 1 from public.athletes x
 where x.team_id=t and x.id=a and x.user_id=auth.uid() and x.status='active')
$$;
revoke all on function private.development_read_038(uuid,uuid),private.development_self_038(uuid,uuid) from public,anon,authenticated;
grant usage on schema private to authenticated;
grant execute on function private.development_read_038(uuid,uuid),private.development_self_038(uuid,uuid) to authenticated;

create table public.athlete_goals (
 id uuid primary key default gen_random_uuid(),team_id uuid not null,athlete_id uuid not null,
 event text not null check(length(btrim(event)) between 1 and 100),
 unit text not null check(unit in ('seconds','meters','points')),
 target numeric(12,3) not null check(target>0),
 deadline date not null, created_at timestamptz not null default now(),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade,
 unique(team_id,athlete_id,event,unit,target,deadline)
);
create table public.meet_standards (
 id uuid primary key default gen_random_uuid(),team_id uuid not null references public.teams(id),
 fiscal_year int not null check(fiscal_year between 1900 and 2200),
 meet text not null check(length(btrim(meet)) between 1 and 120),
 event text not null check(length(btrim(event)) between 1 and 100),
 unit text not null check(unit in ('seconds','meters','points')),
 target numeric(12,3) not null check(target>0),
 sex text check(sex in ('male','female')),grade text check(length(grade)<=40),
 category text check(length(category)<=80),region text check(length(region)<=80),
 requirements text check(length(requirements)<=1000), max_wind numeric(5,2) check(max_wind between -20 and 20),
 valid_from date not null,valid_through date not null check(valid_through>=valid_from),
 unique nulls not distinct(team_id,fiscal_year,meet,event,unit,target,valid_from,valid_through,sex,grade,category,region,max_wind)
);
-- Free-text eligibility is explicitly reviewed by the coach per athlete.
create table public.standard_reviews (
 id uuid primary key default gen_random_uuid(), team_id uuid not null, athlete_id uuid not null,
 standard_id uuid not null references public.meet_standards(id) on delete cascade,
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade,
 unique(standard_id,athlete_id)
);
create table public.development_milestones (
 id uuid primary key default gen_random_uuid(),team_id uuid not null,athlete_id uuid not null,
 kind text not null check(kind in ('goal','standard')),
 target_id uuid not null,record_id uuid not null,mark numeric not null,
 reached_on date not null,
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade,
 unique(kind,target_id,athlete_id)
);
create table public.injury_entries (
 id uuid primary key default gen_random_uuid(),team_id uuid not null,athlete_id uuid not null,
 kind text not null check(kind in ('athlete','coach')),
 occurred_on date not null,area text not null check(length(btrim(area)) between 1 and 100),
 pain int check(pain between 1 and 10),
 progress text check(length(progress)<=2000),restriction text check(length(restriction)<=1000),
 return_date date,status text not null check(status in ('treatment','rehab','training','recovered')),
 diary_id uuid references public.training_logs(id) on delete set null,
 created_at timestamptz not null default now(),
 check(return_date is null or return_date>=occurred_on),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);
create table public.saved_paces (
 id uuid primary key default gen_random_uuid(),owner_id uuid not null default auth.uid(),
 name text not null check(length(btrim(name)) between 1 and 100),
 distance numeric(10,3) not null check(distance between 1 and 1000000),
 seconds numeric(12,3) not null check(seconds between 0.001 and 10000000),
 segment numeric(10,3) not null check(segment between 1 and 1000000),
 unique(owner_id,name,distance,seconds,segment)
);

alter table public.athlete_goals enable row level security;
alter table public.meet_standards enable row level security;
alter table public.standard_reviews enable row level security;
alter table public.development_milestones enable row level security;
alter table public.injury_entries enable row level security;
alter table public.saved_paces enable row level security;
revoke all on public.athlete_goals,public.meet_standards,public.standard_reviews,public.development_milestones,public.injury_entries,public.saved_paces from public,anon,authenticated;
grant select on public.athlete_goals,public.meet_standards,public.standard_reviews,public.development_milestones,public.injury_entries,public.saved_paces to authenticated;
grant insert(team_id,athlete_id,event,unit,target,deadline) on public.athlete_goals to authenticated;
grant insert(team_id,fiscal_year,meet,event,unit,target,sex,grade,category,region,requirements,max_wind,valid_from,valid_through) on public.meet_standards to authenticated;
grant insert(team_id,athlete_id,standard_id),delete on public.standard_reviews to authenticated;
grant insert(team_id,athlete_id,kind,occurred_on,area,pain,progress,restriction,return_date,status,diary_id) on public.injury_entries to authenticated;
grant insert(name,distance,seconds,segment),delete on public.saved_paces to authenticated;

create policy goals_read_038 on public.athlete_goals for select to authenticated using(private.development_read_038(team_id,athlete_id));
create policy goals_add_038 on public.athlete_goals for insert to authenticated with check(private.development_self_038(team_id,athlete_id));
create policy standards_read_038 on public.meet_standards for select to authenticated using(public.is_team_member(team_id));
create policy standards_add_038 on public.meet_standards for insert to authenticated with check(public.is_team_coach(team_id));
create policy reviews_read_038 on public.standard_reviews for select to authenticated using(private.development_read_038(team_id,athlete_id));
create policy reviews_add_038 on public.standard_reviews for insert to authenticated with check(
 public.is_team_coach(team_id) and exists(select 1 from public.meet_standards s where s.id=standard_id and s.team_id=standard_reviews.team_id)
);
create policy reviews_remove_038 on public.standard_reviews for delete to authenticated using(public.is_team_coach(team_id));
create policy milestones_read_038 on public.development_milestones for select to authenticated using(private.development_read_038(team_id,athlete_id));
create policy injury_read_038 on public.injury_entries for select to authenticated using(private.development_read_038(team_id,athlete_id));
create policy injury_add_038 on public.injury_entries for insert to authenticated with check(
 ((kind='coach' and public.is_team_coach(team_id)) or (kind='athlete' and private.development_self_038(team_id,athlete_id)))
 and (diary_id is null or exists(select 1 from public.training_logs l where l.id=diary_id and l.team_id=injury_entries.team_id and l.athlete_id=injury_entries.athlete_id))
);
create policy paces_owner_038 on public.saved_paces for all to authenticated using(owner_id=auth.uid()) with check(owner_id=auth.uid());

-- Approved records qualify numerically only. Formal entry eligibility is separate.
create function private.check_development_038(t uuid,a uuid) returns void language sql security definer set search_path='' as $$
 with candidate as (
  select r.id,r.competition_date,r.result_value,'goal' as kind,g.id as target
  from public.competition_records r join public.athlete_goals g on g.team_id=r.team_id and g.athlete_id=r.athlete_id
   and lower(btrim(g.event))=lower(btrim(r.event)) and g.unit=r.result_unit and r.competition_date<=g.deadline
  where r.team_id=t and r.athlete_id=a and r.official and r.approval_status='approved'
   and (r.wind is null or r.wind<=2) and r.result_value>0
   and (case when g.unit='seconds' then r.result_value<=g.target else r.result_value>=g.target end)
  union all
  select r.id,r.competition_date,r.result_value,'standard',s.id
  from public.competition_records r join public.meet_standards s on s.team_id=r.team_id
   and lower(btrim(s.event))=lower(btrim(r.event)) and s.unit=r.result_unit and r.competition_date between s.valid_from and s.valid_through
  join public.athletes x on x.team_id=r.team_id and x.id=r.athlete_id and x.status='active'
  where r.team_id=t and r.athlete_id=a and r.official and r.approval_status='approved' and r.result_value>0
   and (case when s.max_wind is null then r.wind is null or r.wind<=2 else r.wind<=s.max_wind end)
   and (s.sex is null or s.sex=x.competition_category) and (s.grade is null or s.grade=x.grade)
   and ((s.category is null and s.region is null and s.requirements is null)
    or exists(select 1 from public.standard_reviews v where v.team_id=t and v.athlete_id=a and v.standard_id=s.id))
   and (case when s.unit='seconds' then r.result_value<=s.target else r.result_value>=s.target end)
 ), added as (
  insert into public.development_milestones(team_id,athlete_id,kind,target_id,record_id,mark,reached_on)
  select distinct on(kind,target) t,a,kind,target,id,result_value,competition_date from candidate
  order by kind,target,competition_date,id
  on conflict(kind,target_id,athlete_id) do nothing
  returning id,kind
 )
 insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 select distinct t,m.user_id,'competition',case when d.kind='goal' then '目標記録を達成しました' else '大会標準記録を突破しました' end,
 '育成記録をご確認ください。',null::uuid
 from added d join public.team_members m on m.team_id=t
 join public.athletes x on x.team_id=t and x.id=a and x.status='active'
 where m.role='coach' or m.user_id=x.user_id or exists(select 1 from public.parent_links p
 where p.team_id=t and p.athlete_id=a and p.parent_user_id=m.user_id);
$$;
revoke all on function private.check_development_038(uuid,uuid) from public,anon,authenticated;

create function private.update_development_038() returns trigger language plpgsql security definer set search_path='' as $$
declare member record;
begin
 if tg_table_name='competition_records' and tg_op='UPDATE' then
  if row(old.team_id,old.athlete_id,old.event,old.result_unit,old.result_value,old.competition_date,old.wind,old.official,old.approval_status)
   is not distinct from row(new.team_id,new.athlete_id,new.event,new.result_unit,new.result_value,new.competition_date,new.wind,new.official,new.approval_status)
  then return new; end if;
 end if;
 if tg_table_name='athletes' then
  perform private.check_development_038(new.team_id,new.id);
 elsif tg_table_name='meet_standards' then
  for member in select id from public.athletes where team_id=new.team_id and status='active' loop
   perform private.check_development_038(new.team_id,member.id);
  end loop;
 else
  perform private.check_development_038(new.team_id,new.athlete_id);
 end if;
 return new;
end $$;
revoke all on function private.update_development_038() from public,anon,authenticated;
create trigger development_goal_038 after insert on public.athlete_goals for each row execute function private.update_development_038();
create trigger development_standard_038 after insert on public.meet_standards for each row execute function private.update_development_038();
create trigger development_review_038 after insert on public.standard_reviews for each row execute function private.update_development_038();
create trigger development_record_038 after insert or update on public.competition_records for each row execute function private.update_development_038();
create trigger development_athlete_038 after update of grade,competition_category,status on public.athletes
for each row when (old.grade is distinct from new.grade or old.competition_category is distinct from new.competition_category or old.status is distinct from new.status)
execute function private.update_development_038();
create index development_goal_athlete_038 on public.athlete_goals(team_id,athlete_id);
create index development_injury_athlete_038 on public.injury_entries(team_id,athlete_id,occurred_on);
create index development_standard_team_038 on public.meet_standards(team_id);
commit;
