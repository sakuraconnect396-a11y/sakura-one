create policy v1_notice_fee_read on public.notifications as restrictive for select to authenticated
 using (notification_type is distinct from 'fee' or exists (
  select from public.monthly_fees f where f.team_id=notifications.team_id and f.id=notifications.reference_id));
create policy v1_consent_read on public.media_consents as restrictive for select to authenticated
 using (public.is_team_coach(team_id) or
   (parent_user_id=auth.uid() and sakura_link_v1.linked(team_id,athlete_id)));

-- The legacy chat, unread view and album/storage policies share this helper.
-- Keep room membership requirements even for coaches. A former guardian
-- must not retain access to a direct room after switching to athlete.
create or replace function public.can_access_chat(p_team_id uuid,p_room_id uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select public.is_team_member(p_team_id) and exists (
  select from public.chat_rooms r join public.team_members m
   on m.team_id=r.team_id and m.user_id=auth.uid()
  where r.team_id=p_team_id and r.id=p_room_id
    and (r.room_type='team' or exists (
      select from public.chat_room_members rm where rm.team_id=r.team_id
        and rm.room_id=r.id and rm.user_id=auth.uid()))
    and (m.role='coach' or
       (m.role='parent' and exists (
        select from public.parent_links p join public.athletes x
         on x.team_id=p.team_id and x.id=p.athlete_id
        where p.team_id=r.team_id and p.parent_user_id=m.user_id
          and x.status in ('active','paused'))) or
       (m.role='athlete' and r.room_type<>'direct' and exists (
        select from public.athletes x where x.team_id=r.team_id
          and x.user_id=m.user_id and x.status in ('active','paused')))));
$$;
