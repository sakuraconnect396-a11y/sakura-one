-- Actual-shape notification trigger and member-read policies from read-only catalog.
CREATE OR REPLACE FUNCTION public.notify_training_menu()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  IF NEW.draft = false THEN
    INSERT INTO public.notifications (
      team_id, user_id, notification_type,
      title, body, reference_id
    )
    SELECT DISTINCT
      NEW.team_id,
      m.user_id,
      'training',
      '練習メニューのお知らせ',
      '練習メニューをご確認ください。',
      NEW.id
    FROM public.team_members m
    JOIN public.training_targets t
      ON t.team_id = NEW.team_id
      AND t.menu_id = NEW.id
    JOIN public.athletes a
      ON a.team_id = t.team_id
      AND a.id = t.athlete_id
    WHERE m.team_id = NEW.team_id
    AND a.status = 'active'
    AND m.user_id IS DISTINCT FROM auth.uid()
    AND (
      a.user_id = m.user_id
      OR EXISTS (
        SELECT 1 FROM public.parent_links p
        WHERE p.team_id = a.team_id
        AND p.athlete_id = a.id
        AND p.parent_user_id = m.user_id
      )
    );
  END IF;

  RETURN NEW;
END;
$function$;

revoke all on function public.notify_training_menu() from public,anon,authenticated;
grant execute on function public.notify_training_menu() to service_role;
create trigger notify_training_menu_update after update on public.training_menus for each row when (old.* is distinct from new.*) execute function public.notify_training_menu();
create policy fixture_training_member_read on public.training_menus for select to authenticated using(public.is_team_member(team_id) and not draft and exists(select from public.training_targets t where t.team_id=training_menus.team_id and t.menu_id=training_menus.id));
create policy fixture_training_target_member_read on public.training_targets for select to authenticated using(public.is_team_member(team_id) and exists(select from public.athletes a where a.team_id=training_targets.team_id and a.id=training_targets.athlete_id and a.status='active' and (a.user_id=auth.uid() or exists(select from public.parent_links p where p.team_id=a.team_id and p.athlete_id=a.id and p.parent_user_id=auth.uid()))));
-- The real policies can look up the caller's athlete rows and family links.
create policy fixture_athlete_self_read_menu on public.athletes for select to authenticated using(user_id=auth.uid() or exists(select from public.parent_links p where p.team_id=athletes.team_id and p.athlete_id=athletes.id and p.parent_user_id=auth.uid()));
grant select on public.parent_links to authenticated;
alter table public.parent_links enable row level security;
create policy fixture_parent_read_menu on public.parent_links for select to authenticated using(parent_user_id=auth.uid() or public.is_team_coach(team_id));
