"""Emit a single isolated rehearsal transaction. No connection or live mode."""
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'drafts'

def body(name):
    lines = (root / name).read_text(encoding='utf8').strip().splitlines()
    if lines.count('begin;') != 1 or lines.count('commit;') != 1 or lines[-1] != 'commit;':
        raise ValueError('review transaction boundaries')
    return '\n'.join(lines[lines.index('begin;') + 1:-1])

if __name__ == '__main__':
    print("""begin;
set local lock_timeout='5s';
set local search_path=public;
do $$begin
 if current_setting('sakura.isolated_joint_test',true) is distinct from 'yes'
 or to_regclass('private.coach_lesson_bookings_v1') is not null
 or exists(select from pg_class where oid in ('team_events'::regclass,'event_attendance'::regclass,
 'notifications'::regclass,'makeup_requests'::regclass,'parent_links'::regclass) and not relrowsecurity)
 or (select count(*)<>7 or not bool_and(tgenabled='O' and pg_get_triggerdef(oid) in (
 'CREATE TRIGGER attendance_history_v1 AFTER UPDATE OF status, reason ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION private.log_attendance_history_v1()',
 'CREATE TRIGGER attendance_time_update BEFORE UPDATE ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION update_attendance_time()',
 'CREATE TRIGGER prevent_duplicate_team_event_037 BEFORE INSERT OR UPDATE ON public.team_events FOR EACH ROW EXECUTE FUNCTION private.prevent_duplicate_team_event_037()',
 'CREATE CONSTRAINT TRIGGER check_practice_class_v1 AFTER INSERT ON public.event_attendance DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION sakura_private.check_practice_class_v1()',
 'CREATE TRIGGER notify_attendance_update AFTER UPDATE ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION notify_attendance_change()',
 'CREATE TRIGGER notify_team_event_change AFTER INSERT OR UPDATE ON public.team_events FOR EACH ROW EXECUTE FUNCTION notify_team_event()',
 'CREATE TRIGGER practice_roster_v1 AFTER INSERT OR UPDATE OF event_type, calendar_location_id, attendance_required ON public.team_events FOR EACH ROW EXECUTE FUNCTION practice_roster_v1()'))
 from pg_trigger where not tgisinternal and tgrelid in ('team_events'::regclass,'event_attendance'::regclass))
 then raise exception 'unreviewed calendar dependencies'; end if;
end$$;""",
          body('joint_attendance_269_review.sql'),
          body('coach_lesson_memos_270_review.sql'),
          (root / 'calendar_314_scope.sql').read_text(encoding='utf8'), 'commit;', sep='\n')
