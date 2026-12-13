-- Draft only; no client execute grant until isolated authorization tests.
begin;
create function private.reflection_parent_consent_052(p_team uuid,p_athlete uuid,p_record uuid,p_shared boolean,p_revision bigint)
returns bigint language plpgsql security invoker set search_path='' as $$
declare next_revision bigint;
begin
 if auth.uid() is null or private.development_self_038(p_team,p_athlete) is not true then raise exception 'Access denied'; end if;
 if p_shared is null or p_revision is null or p_revision<1 then raise exception 'Invalid consent request'; end if;
 update public.reflection_records_052
 set parent_shared=p_shared,revision=revision+1,updated_at=now()
 where team_id=p_team and athlete_id=p_athlete and id=p_record and status='submitted' and revision=p_revision
 returning revision into next_revision;
 if not found then raise exception 'Consent update unavailable or revision conflict'; end if;
 return next_revision;
end $$;
revoke all on function private.reflection_parent_consent_052(uuid,uuid,uuid,boolean,bigint) from public,anon,authenticated;
-- Parent SELECT remains closed until verified active parent-link policy is installed.
commit;
