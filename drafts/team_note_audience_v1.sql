-- Candidate for isolated validation after team_notes_052. Do not apply to live DB
-- before the current schema and RLS are verified. Existing notes were shared.
begin;
alter table public.team_notes_052
 add column audience text not null default 'all'
 constraint team_notes_052_audience_v1 check (audience in ('all','athlete','parent'));
grant insert (audience), update (audience) on public.team_notes_052 to authenticated;
-- Restrictive: the pre-existing SELECT policy (including archived/current roles)
-- remains required even if another permissive policy is added.
create policy notes_audience_guard_v1 on public.team_notes_052
 as restrictive for select to authenticated
 using (
  public.is_team_coach(team_id) or (
   not archived and exists (
    select 1 from public.team_members m
    where m.team_id=team_notes_052.team_id and m.user_id=(select auth.uid())
      and (
       (m.role='athlete' and team_notes_052.audience in ('all','athlete') and exists (
         select 1 from public.athletes a
         where a.team_id=m.team_id and a.user_id=m.user_id and a.status='active'
       )) or
       (m.role='parent' and team_notes_052.audience in ('all','parent') and exists (
         select 1 from public.parent_links p join public.athletes a
           on (a.team_id,a.id)=(p.team_id,p.athlete_id)
         where p.team_id=m.team_id and p.parent_user_id=m.user_id and a.status='active'
       ))
      )
   )
  )
 );
-- Fail closed in the UI until the atomic migration has been installed. Verify
-- the policy definition and all grants by catalog preflight before live use.
create function public.team_note_audience_ready_v1() returns boolean
 language sql stable security invoker set search_path='' as $$
  select exists (
   select 1 from pg_catalog.pg_class c
   join pg_catalog.pg_namespace n on n.oid=c.relnamespace
   join pg_catalog.pg_policy p on p.polrelid=c.oid
   where n.nspname='public' and c.relname='team_notes_052' and c.relrowsecurity
     and p.polname='notes_audience_guard_v1' and not p.polpermissive
     and p.polcmd='r' and p.polqual is not null
     and (select oid from pg_catalog.pg_roles where rolname='authenticated')=any(p.polroles)
     and exists(select 1 from pg_catalog.pg_attribute a where a.attrelid=c.oid and a.attname='audience' and a.attnum>0 and not a.attisdropped and a.attnotnull and a.atttypid='text'::pg_catalog.regtype)
     and exists(select 1 from pg_catalog.pg_constraint k where k.conrelid=c.oid and k.conname='team_notes_052_audience_v1' and k.contype='c' and k.convalidated)
     and exists(select 1 from pg_catalog.pg_trigger t where t.tgrelid=c.oid and t.tgname='recheck_team_note_coach_052' and t.tgenabled in ('O','A') and not t.tgisinternal)
     and exists(select 1 from pg_catalog.pg_trigger t where t.tgrelid=c.oid and t.tgname='bump_team_note_revision_052' and t.tgenabled in ('O','A') and not t.tgisinternal)

  )
 $$;
revoke all on function public.team_note_audience_ready_v1() from public,anon,authenticated;
grant execute on function public.team_note_audience_ready_v1() to authenticated;
commit;
