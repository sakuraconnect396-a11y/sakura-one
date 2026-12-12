begin;
create table public.club_trial_links_042 (
 team_id uuid primary key references public.teams(id),
 code uuid not null unique,
 expires_at timestamptz not null,
 remaining integer not null check (remaining between 0 and 100)
);
create table public.club_trial_applications_042 (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null references public.teams(id),
 submitted_at timestamptz not null default now(),
 contact_name text not null check (length(contact_name) between 1 and 80),
 email text not null check (length(email) between 3 and 254),
 source text check (source in ('referral','search','social','other')),
 status text not null default 'new' check (status in ('new','scheduled','attended','joined','closed')),
 athlete_id uuid,
 foreign key(team_id,athlete_id) references public.athletes(team_id,id),
 check ((status='joined')=(athlete_id is not null))
);
create index club_trial_queue_042 on public.club_trial_applications_042(team_id,submitted_at desc);
create unique index club_trial_conversion_042 on public.club_trial_applications_042(team_id,athlete_id) where athlete_id is not null;
alter table public.club_trial_links_042 enable row level security;
alter table public.club_trial_applications_042 enable row level security;
revoke all on public.club_trial_links_042,public.club_trial_applications_042 from public,anon,authenticated;
grant select on public.club_trial_links_042,public.club_trial_applications_042 to authenticated;
grant update(status,athlete_id) on public.club_trial_applications_042 to authenticated;

create function private.trial_club_042(t uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select coalesce((select s.team_kind from public.training_team_settings s where s.team_id=t),'club')='club'
$$;
revoke all on function private.trial_club_042(uuid) from public,anon,authenticated;
grant execute on function private.trial_club_042(uuid) to authenticated;
create policy trial_link_coach_042 on public.club_trial_links_042 for select to authenticated
 using(public.is_team_coach(team_id) and private.trial_club_042(team_id));
create policy trial_application_coach_042 on public.club_trial_applications_042 for all to authenticated
 using(public.is_team_coach(team_id) and private.trial_club_042(team_id))
 with check(public.is_team_coach(team_id) and private.trial_club_042(team_id));

create function public.set_club_trial_link_042(t uuid, enabled boolean) returns uuid
language plpgsql security definer set search_path='' as $$
declare new_code uuid;
begin
 if not coalesce(public.is_team_coach(t) and private.trial_club_042(t),false) then
  raise exception 'Forbidden' using errcode='42501';
 end if;
 if enabled then
  insert into public.club_trial_links_042(team_id,code,expires_at,remaining)
  values(t,gen_random_uuid(),now()+interval '7 days',100)
  on conflict(team_id) do update set code=excluded.code,expires_at=excluded.expires_at,remaining=excluded.remaining
  returning code into new_code;
 else
  delete from public.club_trial_links_042 where team_id=t;
 end if;
 return new_code;
end $$;

create function public.submit_club_trial_042(link_code uuid, applicant text, contact_email text, referral text default null)
returns void language plpgsql security definer set search_path='' as $$
declare t uuid;
begin
 applicant:=btrim(applicant);
 contact_email:=lower(btrim(contact_email));
 if applicant is null or length(applicant) not between 1 and 80 or contact_email is null
 or length(contact_email)>254 or contact_email !~ '^[^[:space:]@]+@[^[:space:]@]+[.][^[:space:]@]+$'
 or referral not in ('referral','search','social','other') then
  raise exception 'Invalid application' using errcode='22023';
 end if;
 select team_id into t from public.club_trial_links_042
 where code=link_code and expires_at>now() and remaining>0 and private.trial_club_042(team_id) for update;
 if not found then raise exception 'Unavailable link' using errcode='22023'; end if;
 if exists(select 1 from public.club_trial_applications_042
  where team_id=t and email=contact_email and status not in ('joined','closed')) then return; end if;
 insert into public.club_trial_applications_042(team_id,contact_name,email,source)
 values(t,applicant,contact_email,referral);
 update public.club_trial_links_042 set remaining=remaining-1 where team_id=t;
end $$;
revoke all on function public.set_club_trial_link_042(uuid,boolean),public.submit_club_trial_042(uuid,text,text,text) from public,anon,authenticated;
grant execute on function public.set_club_trial_link_042(uuid,boolean) to authenticated;
grant execute on function public.submit_club_trial_042(uuid,text,text,text) to anon,authenticated;
commit;
