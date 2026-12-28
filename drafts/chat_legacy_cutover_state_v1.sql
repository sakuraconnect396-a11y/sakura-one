-- Candidate only. No teams are switched by this migration.
begin;
create table private.legacy_chat_readonly_v1(
 team_id uuid primary key references public.teams(id),
 activated_at timestamptz not null default clock_timestamp()
);
alter table private.legacy_chat_readonly_v1 enable row level security;
revoke all on private.legacy_chat_readonly_v1 from public,anon,authenticated;

create function private.assert_legacy_chat_writable_v1(t uuid) returns void
language plpgsql security definer set search_path='' as $$
begin
 -- A repeatable snapshot cannot prove that the switch is still current.
 if current_setting('transaction_isolation') not in ('read committed','read uncommitted')
 then raise exception 'Legacy chat requires a current cutover snapshot' using errcode='42501'; end if;
 perform pg_catalog.pg_advisory_xact_lock_shared(pg_catalog.hashtextextended('legacy_chat_cutover_v1:'||t::text,0));
 if exists(select 1 from private.legacy_chat_readonly_v1 x where x.team_id=t)
 then raise exception 'Legacy chat is read-only' using errcode='42501'; end if;
end $$;

-- Operator-only staged action. The exclusive lock prevents an already-started
-- legacy write from finishing after a successful switch.
create function private.set_legacy_chat_readonly_v1(t uuid,enabled boolean) returns void
language plpgsql security definer set search_path='' as $$
declare target record; mounted integer:=0;
begin
 if t is null or enabled is null or not exists(select 1 from public.teams x where x.id=t)
 then raise exception 'Invalid cutover team' using errcode='22023'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('legacy_chat_cutover_v1:'||t::text,0));
 if not enabled then delete from private.legacy_chat_readonly_v1 x where x.team_id=t; return; end if;
 if to_regprocedure('public.send_chat_dispatch_v1(uuid,uuid,text,uuid,text,text,boolean)') is null
  or to_regprocedure('public.list_chat_dispatch_v1(uuid,timestamptz,uuid)') is null
  or to_regprocedure('public.get_chat_dispatch_receipt_v1(uuid,uuid)') is null
  or not has_function_privilege('authenticated','public.send_chat_dispatch_v1(uuid,uuid,text,uuid,text,text,boolean)','EXECUTE')
  or not has_function_privilege('authenticated','public.list_chat_dispatch_v1(uuid,timestamptz,uuid)','EXECUTE')
  or not has_function_privilege('authenticated','public.get_chat_dispatch_receipt_v1(uuid,uuid)','EXECUTE')
 then raise exception 'Scoped chat API prerequisites not met'; end if;
 if num_nonnulls(to_regclass('public.chat_rooms'),to_regclass('public.chat_room_members'),to_regclass('public.chat_messages')) not in (0,3)
 then raise exception 'Room chat installation is incomplete'; end if;
 for target in select * from (values
  ('private.team_messages_052','legacy_team_readonly_v1','private.guard_legacy_team_chat_v1()',31),
  ('public.chat_rooms','legacy_room_readonly_v1','private.guard_legacy_room_chat_v1()',31),
  ('public.chat_room_members','legacy_room_members_readonly_v1','private.guard_legacy_room_chat_v1()',23),
  ('public.chat_messages','legacy_room_messages_readonly_v1','private.guard_legacy_room_chat_v1()',31)
 ) as expected(relation,trigger_name,handler,bits)
 loop
  if to_regclass(target.relation) is null then continue; end if;
  mounted:=mounted+1;
  if not exists (select 1 from pg_catalog.pg_trigger g where g.tgrelid=to_regclass(target.relation)
    and g.tgname=target.trigger_name and g.tgfoid=to_regprocedure(target.handler)
    and g.tgenabled in ('O','A') and g.tgtype=target.bits and g.tgqual is null and g.tgattr::text='')
  then raise exception 'Legacy chat guard missing or inactive: %',target.relation; end if;
 end loop;
 if mounted=0 then raise exception 'No legacy chat is installed'; end if;
 insert into private.legacy_chat_readonly_v1(team_id) values(t) on conflict do nothing;
end $$;

revoke all on function private.assert_legacy_chat_writable_v1(uuid),private.set_legacy_chat_readonly_v1(uuid,boolean) from public,anon,authenticated;
commit;
