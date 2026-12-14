-- Legacy catalog only, after legacy_room_access_v1.sql and team_polls_052.sql.
-- Keep the independent staff_feedback_notice_040 policy intact.
begin;
do $guard$
begin
 if to_regprocedure('public.mark_all_notifications_read(uuid)') is null
    or to_regprocedure('public.mark_notification_read(uuid)') is null
    or to_regprocedure('private.team_poll_access_052(uuid,uuid)') is null
    or to_regclass('public.chat_messages') is null then
   raise exception 'Missing legacy notification prerequisites';
 end if;
end
$guard$;

-- Only answer for the caller's own notice. Never accept a client-supplied user ID.
create function private.notice_visible_v1(notice_id uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(
   select from public.notifications n
   where n.id=notice_id and n.user_id=auth.uid()
     and private.team_poll_access_052(n.team_id,auth.uid())
     and (n.notification_type<>'chat' or exists(
       select from public.chat_messages m
       where m.team_id=n.team_id and m.id=n.reference_id and m.deleted_at is null
         and public.can_access_chat(m.team_id,m.room_id)))
 )
$$;
revoke all on function private.notice_visible_v1(uuid) from public,anon,authenticated;
grant execute on function private.notice_visible_v1(uuid) to authenticated;

alter policy notifications_own_read on public.notifications
 using (user_id=auth.uid() and public.is_team_member(team_id) and private.notice_visible_v1(id));

create or replace function public.mark_notification_read(p_notification_id uuid)
returns boolean language plpgsql security definer set search_path='' as $$
begin
 update public.notifications set read_at=now()
 where id=p_notification_id and user_id=auth.uid() and public.is_team_member(team_id)
   and read_at is null and private.notice_visible_v1(id);
 return found;
end $$;

create or replace function public.mark_all_notifications_read(p_team_id uuid)
returns integer language plpgsql security definer set search_path='' as $$
declare n integer;
begin
 if auth.uid() is null or not public.is_team_member(p_team_id) then raise exception 'Access denied'; end if;
 update public.notifications set read_at=now()
 where team_id=p_team_id and user_id=auth.uid() and read_at is null
   and private.notice_visible_v1(id);
 get diagnostics n=row_count;
 return n;
end $$;

-- The caller can be the sender, so check the recipient explicitly before enqueue.
create function private.guard_chat_notice_v1() returns trigger
language plpgsql security definer set search_path='' as $$
begin
 if not private.team_poll_access_052(new.team_id,new.user_id)
    or not exists (
      select from public.chat_messages m join public.chat_rooms r
        on r.team_id=m.team_id and r.id=m.room_id
      where m.team_id=new.team_id and m.id=new.reference_id and m.deleted_at is null
        and not r.archived and (r.room_type='team' or exists(
          select from public.chat_room_members rm where rm.team_id=r.team_id
            and rm.room_id=r.id and rm.user_id=new.user_id))
    ) then return null; end if;
 return new;
end $$;
revoke all on function private.guard_chat_notice_v1() from public,anon,authenticated;
create trigger guard_chat_notice_v1 before insert on public.notifications
 for each row when (new.notification_type='chat') execute function private.guard_chat_notice_v1();
commit;
