-- PGlite archive rehearsal only. The seven-trigger 314 fixture remains separate.
begin;
set local search_path=public;
set local lock_timeout='5s';
do $guard$
begin
 if current_user <> 'postgres' or current_setting('sakura.isolated_joint_test',true) is distinct from 'yes'
 or current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes'
 or to_regprocedure('public.create_team(text)') is not null
 or to_regclass('private.coach_lesson_bookings_v1') is not null
 or exists(select from pg_class where oid in ('team_events'::regclass,'event_attendance'::regclass,
 'notifications'::regclass,'makeup_requests'::regclass,'parent_links'::regclass) and not relrowsecurity)
 then raise exception 'Isolated combined archive required'; end if;
 lock table team_events,event_attendance in access exclusive mode;
 if exists(
  with expected(def,body) as (values
   ('CREATE TRIGGER attendance_time_update BEFORE UPDATE ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION update_attendance_time()','b61fd694235d4b46350f2a13281cc47b'),
   ('CREATE TRIGGER notify_attendance_update AFTER UPDATE ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION notify_attendance_change()','39bed22b308c84f1cb6f7089560538b2'),
   ('CREATE TRIGGER notify_team_event_change AFTER INSERT OR UPDATE ON public.team_events FOR EACH ROW EXECUTE FUNCTION notify_team_event()','94474b369d813e08e9c4d40f169e0110'),
   ('CREATE TRIGGER prevent_duplicate_team_event_037 BEFORE INSERT OR UPDATE ON public.team_events FOR EACH ROW EXECUTE FUNCTION private.prevent_duplicate_team_event_037()','f51c15c6bc2d4d3fccfabb8fc33d3035'),
   ('CREATE TRIGGER attendance_history_v1 AFTER UPDATE OF status, reason ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION private.log_attendance_history_v1()','13869bff7c2cf60ab9fc18261ad54210'),
   ('CREATE TRIGGER practice_roster_v1 AFTER INSERT OR UPDATE OF event_type, calendar_location_id, attendance_required ON public.team_events FOR EACH ROW EXECUTE FUNCTION practice_roster_v1()','dba403905c0b6cc0228ac46dd4e2ad03'),
   ('CREATE CONSTRAINT TRIGGER check_practice_class_v1 AFTER INSERT ON public.event_attendance DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION sakura_private.check_practice_class_v1()','938c65a41868a885e9f06930a8fbd588'),
   ('CREATE TRIGGER guard_scoped_event_response_315 BEFORE INSERT OR DELETE OR UPDATE ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION sakura_external_provision_315.guard_scoped_event_response()','10976fba0d8ef1f47b31e1f154d7f0c1'),
   ('CREATE TRIGGER freeze_scoped_event_315 BEFORE DELETE OR UPDATE ON public.team_events FOR EACH ROW EXECUTE FUNCTION sakura_external_provision_315.freeze_scoped_event()','a4d3c69b605875848f9fbd1a7f5dee36'),
   ('CREATE TRIGGER track_scoped_event_edit_315 BEFORE UPDATE ON public.team_events FOR EACH ROW EXECUTE FUNCTION sakura_external_provision_315.track_scoped_event_edit()','28e107d58617801612842db43d457e2f')
  ), actual as (
    select pg_get_triggerdef(t.oid),md5(p.prosrc) from pg_trigger t join pg_proc p on p.oid=t.tgfoid
    where not t.tgisinternal and t.tgrelid in ('team_events'::regclass,'event_attendance'::regclass)
    and t.tgenabled='O'
  )
  (table expected except all table actual) union all (table actual except all table expected)
 ) or exists(select from pg_trigger where not tgisinternal and tgrelid in ('team_events'::regclass,'event_attendance'::regclass)
 and tgenabled<>'O') then raise exception 'Combined trigger drift'; end if;
end $guard$;
-- Caller appends the guarded joint, lesson and visibility definitions before commit.
