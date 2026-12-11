-- Draft only; no production changes. Submit immutable requests; review does not change membership.
begin;
create table public.member_transition_requests (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null,
 athlete_id uuid not null,
 submitted_by uuid not null default auth.uid(),
 kind text not null check(kind in ('transition','withdrawal')),
 choice text not null,
 desired_end_date date,
 note text check(char_length(note)<=500),
 status text not null default 'pending' check(status in ('pending','reviewed','cancelled')),
 created_at timestamptz not null default now(),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id),
 check ((kind='withdrawal' and choice='withdraw' and desired_end_date is not null) or (kind='transition' and choice in ('continue','graduate','undecided','coach','manager')))
);
alter table public.member_transition_requests enable row level security;
revoke all on public.member_transition_requests from public,anon,authenticated;
grant select on public.member_transition_requests to authenticated;
grant insert(id,team_id,athlete_id,kind,choice,desired_end_date,note) on public.member_transition_requests to authenticated;
create policy transition_read on public.member_transition_requests for select to authenticated using (
 public.is_team_coach(team_id) or (submitted_by=auth.uid() and public.can_manage_attendance(team_id,athlete_id))
);
create policy transition_submit on public.member_transition_requests for insert to authenticated with check (
 submitted_by=auth.uid() and status='pending' and public.can_manage_attendance(team_id,athlete_id)
 and exists(select 1 from public.athletes a where a.team_id=member_transition_requests.team_id and a.id=member_transition_requests.athlete_id and a.status='active'
 and (kind='withdrawal' or (
 regexp_replace(translate(coalesce(a.grade,''),'１２３４５６','123456'),'[[:space:]]','','g') ~ '^(小(学|学校)?6|中(学|学校)?3|高(校|等学校)?3)(年生?)?$'
 and (choice not in ('coach','manager') or regexp_replace(translate(coalesce(a.grade,''),'１２３４５６','123456'),'[[:space:]]','','g') ~ '^高(校|等学校)?3(年生?)?$')
 )))
);
create unique index transition_one_pending on public.member_transition_requests(team_id,athlete_id,kind) where status='pending';
commit;
-- Pending: revision/cancellation/review RPC with audit and optimistic locking.
-- Active-only for now, until paused-member authorization is explicitly tested.
-- Never grant direct status updates or trigger membership, fee, or role changes on insert.
