-- Before applying any 315 changes, report mismatches only. No application data.
with expected(def,body) as (values
 ('CREATE TRIGGER attendance_history_v1 AFTER UPDATE OF status, reason ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION private.log_attendance_history_v1()','826f5f6ec42153755628ac707e91c5ff'),
 ('CREATE TRIGGER attendance_time_update BEFORE UPDATE ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION update_attendance_time()','b61fd694235d4b46350f2a13281cc47b'),
 ('CREATE CONSTRAINT TRIGGER check_practice_class_v1 AFTER INSERT ON public.event_attendance DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION sakura_private.check_practice_class_v1()','938c65a41868a885e9f06930a8fbd588'),
 ('CREATE TRIGGER notify_attendance_update AFTER UPDATE ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION notify_attendance_change()','ec1cccba902c69803eddccfaa40a3b5d'),
 ('CREATE TRIGGER notify_team_event_change AFTER INSERT OR UPDATE ON public.team_events FOR EACH ROW EXECUTE FUNCTION notify_team_event()','9df99dde9df988e4cafc2f9840e7f870'),
 ('CREATE TRIGGER practice_roster_v1 AFTER INSERT OR UPDATE OF event_type, calendar_location_id, attendance_required ON public.team_events FOR EACH ROW EXECUTE FUNCTION practice_roster_v1()','ea05f7c49b2b9f54230a2c2d5f3646cf'),
 ('CREATE TRIGGER prevent_duplicate_team_event_037 BEFORE INSERT OR UPDATE ON public.team_events FOR EACH ROW EXECUTE FUNCTION private.prevent_duplicate_team_event_037()','f51c15c6bc2d4d3fccfabb8fc33d3035')
), actual as (
 select pg_get_triggerdef(t.oid) as def, md5(p.prosrc) as body,
 t.tgenabled='O' and pg_get_userbyid(p.proowner)='postgres'
 and not has_function_privilege('anon',p.oid,'EXECUTE')
 and not has_function_privilege('authenticated',p.oid,'EXECUTE') as acl_ok
 from pg_trigger t join pg_proc p on p.oid=t.tgfoid
 where not t.tgisinternal and t.tgrelid in ('public.team_events'::regclass,'public.event_attendance'::regclass)
)
select coalesce(e.def,a.def) as drift from expected e full join actual a using(def)
where e.body is distinct from a.body or a.acl_ok is not true
union all select 'register_event_athletes' where
 (select md5(prosrc) from pg_proc where oid=to_regprocedure('public.register_event_athletes(uuid,uuid,uuid[])'))
 is distinct from '7002b840fcb44de0a486a60b5da597e6';
