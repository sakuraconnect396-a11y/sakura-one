-- Only boolean indicators. Do not export messages, device endpoints or identities.
select 'album_media' as relation, exists(select from public.album_media) as populated,
 (select relrowsecurity from pg_class where oid='public.album_media'::regclass) as rls,
 not exists(select from public.album_media x where x.album_id is not null and not exists
   (select from public.team_albums y where y.id=x.album_id and y.team_id=x.team_id)) as linked
union all
select 'chat_message_reads' as relation, exists(select from public.chat_message_reads) as populated,
 (select relrowsecurity from pg_class where oid='public.chat_message_reads'::regclass) as rls,
 not exists(select from public.chat_message_reads x where x.message_id is not null and not exists
   (select from public.chat_messages y where y.id=x.message_id and y.team_id=x.team_id and y.room_id=x.room_id)) as linked
union all
select 'chat_messages' as relation, exists(select from public.chat_messages) as populated,
 (select relrowsecurity from pg_class where oid='public.chat_messages'::regclass) as rls,
 not exists(select from public.chat_messages x where x.room_id is not null and not exists
   (select from public.chat_rooms y where y.id=x.room_id and y.team_id=x.team_id)) as linked
union all
select 'chat_poll_options' as relation, exists(select from public.chat_poll_options) as populated,
 (select relrowsecurity from pg_class where oid='public.chat_poll_options'::regclass) as rls,
 not exists(select from public.chat_poll_options x where x.poll_id is not null and not exists
   (select from public.chat_polls y where y.id=x.poll_id and y.team_id=x.team_id)) as linked
union all
select 'chat_poll_votes' as relation, exists(select from public.chat_poll_votes) as populated,
 (select relrowsecurity from pg_class where oid='public.chat_poll_votes'::regclass) as rls,
 not exists(select from public.chat_poll_votes x where x.option_id is not null and not exists
   (select from public.chat_poll_options y where y.id=x.option_id and y.team_id=x.team_id and y.poll_id=x.poll_id)) as linked
union all
select 'chat_polls' as relation, exists(select from public.chat_polls) as populated,
 (select relrowsecurity from pg_class where oid='public.chat_polls'::regclass) as rls,
 not exists(select from public.chat_polls x where x.room_id is not null and not exists
   (select from public.chat_rooms y where y.id=x.room_id and y.team_id=x.team_id)) as linked
union all
select 'chat_room_members' as relation, exists(select from public.chat_room_members) as populated,
 (select relrowsecurity from pg_class where oid='public.chat_room_members'::regclass) as rls,
 not exists(select from public.chat_room_members x where x.room_id is not null and not exists
   (select from public.chat_rooms y where y.id=x.room_id and y.team_id=x.team_id)) as linked
union all
select 'chat_rooms' as relation, exists(select from public.chat_rooms) as populated,
 (select relrowsecurity from pg_class where oid='public.chat_rooms'::regclass) as rls,
 not exists(select from public.chat_rooms x where x.team_id is not null and not exists
   (select from public.teams y where y.id=x.team_id)) as linked
union all
select 'media_consents' as relation, exists(select from public.media_consents) as populated,
 (select relrowsecurity from pg_class where oid='public.media_consents'::regclass) as rls,
 not exists(select from public.media_consents x where x.athlete_id is not null and not exists
   (select from public.athletes y where y.id=x.athlete_id and y.team_id=x.team_id)) as linked
union all
select 'notification_settings' as relation, exists(select from public.notification_settings) as populated,
 (select relrowsecurity from pg_class where oid='public.notification_settings'::regclass) as rls,
 not exists(select from public.notification_settings x where x.team_id is not null and not exists
   (select from public.teams y where y.id=x.team_id)) as linked
union all
select 'push_delivery_queue' as relation, exists(select from public.push_delivery_queue) as populated,
 (select relrowsecurity from pg_class where oid='public.push_delivery_queue'::regclass) as rls,
 not exists(select from public.push_delivery_queue x where x.subscription_id is not null and not exists
   (select from public.push_subscriptions y where y.id=x.subscription_id)) as linked
union all
select 'push_subscriptions' as relation, exists(select from public.push_subscriptions) as populated,
 (select relrowsecurity from pg_class where oid='public.push_subscriptions'::regclass) as rls,
 not exists(select from public.push_subscriptions x where x.user_id is not null and not exists
   (select from auth.users y where y.id=x.user_id)) as linked
union all
select 'reminder_history' as relation, exists(select from public.reminder_history) as populated,
 (select relrowsecurity from pg_class where oid='public.reminder_history'::regclass) as rls,
 not exists(select from public.reminder_history x where x.team_id is not null and not exists
   (select from public.teams y where y.id=x.team_id)) as linked
union all
select 'team_albums' as relation, exists(select from public.team_albums) as populated,
 (select relrowsecurity from pg_class where oid='public.team_albums'::regclass) as rls,
 not exists(select from public.team_albums x where x.room_id is not null and not exists
   (select from public.chat_rooms y where y.id=x.room_id and y.team_id=x.team_id)) as linked
union all
select 'team_notes' as relation, exists(select from public.team_notes) as populated,
 (select relrowsecurity from pg_class where oid='public.team_notes'::regclass) as rls,
 not exists(select from public.team_notes x where x.room_id is not null and not exists
   (select from public.chat_rooms y where y.id=x.room_id and y.team_id=x.team_id)) as linked;
