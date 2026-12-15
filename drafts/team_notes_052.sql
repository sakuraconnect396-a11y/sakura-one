-- Candidate for an isolated 0.52 deployment. Do not modify the legacy room-scoped
-- team_notes table or move any legacy note to a wider audience.
begin;
create table public.team_notes_052 (
  id uuid primary key default gen_random_uuid(),
  team_id uuid not null references public.teams(id),
  title text not null check (title ~ '[^[:space:]　]' and char_length(title) <= 100),
  body text not null check (body ~ '[^[:space:]　]' and char_length(body) <= 4000),
  pinned boolean not null default false,
  archived boolean not null default false,
  revision integer not null default 1 check (revision > 0),
  updated_at timestamptz not null default now()
);

create index team_notes_052_active_order
  on public.team_notes_052 (team_id,pinned desc,updated_at desc,id desc) where not archived;

alter table public.team_notes_052 enable row level security;
revoke all on public.team_notes_052 from public, anon, authenticated;
grant select on public.team_notes_052 to authenticated;
grant insert (team_id,title,body,pinned) on public.team_notes_052 to authenticated;
grant update (title,body,pinned,archived) on public.team_notes_052 to authenticated;

create policy notes_052_read on public.team_notes_052 for select to authenticated using (
  public.is_team_coach(team_id) or (
    not archived and exists (
      select 1 from public.team_members m
      where m.team_id=team_notes_052.team_id and m.user_id=(select auth.uid()) and (
        (m.role='athlete' and exists (
          select 1 from public.athletes a
          where a.team_id=m.team_id and a.user_id=m.user_id and a.status='active'
        )) or (m.role='parent' and exists (
          select 1 from public.parent_links p join public.athletes a
            on (a.team_id,a.id)=(p.team_id,p.athlete_id)
          where p.team_id=m.team_id and p.parent_user_id=m.user_id and a.status='active'
        ))
      )
    )
  )
);
create policy notes_052_insert on public.team_notes_052 for insert to authenticated
  with check (public.is_team_coach(team_id));
create policy notes_052_update on public.team_notes_052 for update to authenticated
  using (public.is_team_coach(team_id) and not archived)
  with check (public.is_team_coach(team_id));

create function public.bump_team_note_revision_052() returns trigger
  language plpgsql set search_path='' as $$
begin
  new.revision := old.revision + 1;
  new.updated_at := statement_timestamp();
  return new;
end;
$$;
revoke all on function public.bump_team_note_revision_052() from public, anon, authenticated;
create trigger bump_team_note_revision_052 before update on public.team_notes_052
  for each row execute function public.bump_team_note_revision_052();

-- RLS can use a snapshot taken before a row or foreign-key lock wait.
-- Recheck in a fresh statement after the immediate foreign-key triggers.
create function public.recheck_team_note_coach_052() returns trigger
  language plpgsql volatile security invoker set search_path='' as $$
begin
  if not coalesce(public.is_team_coach(new.team_id),false) then
    raise exception 'Coach access required' using errcode='42501';
  end if;
  return null;
end;
$$;
revoke all on function public.recheck_team_note_coach_052() from public, anon, authenticated;
create trigger recheck_team_note_coach_052 after insert or update on public.team_notes_052
  for each row execute function public.recheck_team_note_coach_052();
commit;
