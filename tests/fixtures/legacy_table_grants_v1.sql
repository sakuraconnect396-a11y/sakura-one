-- Disposable catalog fixture ONLY. Never run against an application database.
-- Original fixture grants these rights per column. The catalog also reports
-- table-wide privileges, which can change access to newly added columns.
grant select on public.athlete_fee_settings, public.athletes, public.competition_records,
  public.event_attendance, public.fee_courses, public.fee_deadlines, public.monthly_fees,
  public.notifications, public.parent_links, public.team_events, public.team_members,
  public.teams, public.training_logs, public.training_menus, public.training_targets to authenticated;
grant insert on public.athlete_fee_settings, public.athletes, public.competition_records,
  public.event_attendance, public.fee_courses, public.fee_deadlines, public.team_events,
  public.training_logs, public.training_menus, public.training_targets to authenticated;
grant update on public.athlete_fee_settings, public.fee_courses, public.fee_deadlines to authenticated;
