-- Disposable restored fixture only. Simulate filtering and queue failure without delivery.
begin;
create temporary table test_queue (notification_id uuid primary key);
create function pg_temp.filter_fixture() returns trigger language plpgsql as $$
begin
  if current_setting('test.hook')='mute' then return null; end if;
  return new;
end $$;
create function pg_temp.queue_fixture() returns trigger language plpgsql as $$
begin
  insert into pg_temp.test_queue values(new.id);
  if current_setting('test.hook')='fail' then
    raise exception 'Synthetic queue failure' using errcode='P0052';
  end if;
  return new;
end $$;
create trigger fixture_filter before insert on public.notifications
  for each row execute function pg_temp.filter_fixture();
create trigger fixture_queue after insert on public.notifications
  for each row execute function pg_temp.queue_fixture();

do $$
declare
  team constant uuid := '00000000-0000-0000-0000-000000000001';
  before_count bigint := (select count(*) from public.notifications);
begin
  insert into private.reflection_deadlines_052(team_id,period,target_key,due_on,remind)
    values(team,'monthly','2026-10','2026-10-31',true);
  perform set_config('test.hook','fail',true);
  begin
    perform private.generate_reflection_reminders_052('2026-11-01');
    raise exception 'Queue failure did not propagate';
  exception when sqlstate 'P0052' then null;
  end;
  if exists(select from pg_temp.test_queue)
     or (select count(*) from public.notifications)<>before_count
     or exists(select from private.reflection_reminder_history_052 where target_key='2026-10') then
    raise exception 'Queue failure left partial state';
  end if;
  perform set_config('test.hook','ok',true);
  if private.generate_reflection_reminders_052('2026-11-01')<>1 then
    raise exception 'Retry did not create exactly one reminder';
  end if;
  if private.generate_reflection_reminders_052('2026-11-01')<>0 then
    raise exception 'Repeated reminder';
  end if;
  insert into private.reflection_deadlines_052(team_id,period,target_key,due_on,remind)
    values(team,'monthly','2026-09','2026-09-30',true);
  perform set_config('test.hook','mute',true);
  if private.generate_reflection_reminders_052('2026-11-01')<>0 then raise exception 'Muted reminder counted'; end if;
  if (select count(*) from public.notifications)<>before_count+1
     or (select count(*) from pg_temp.test_queue)<>1 then
    raise exception 'Filtered reminder reached notifications or queue';
  end if;
end $$;
rollback;
