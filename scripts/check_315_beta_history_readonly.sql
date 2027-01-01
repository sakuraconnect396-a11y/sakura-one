-- Historical references only. No current membership requirement or automatic repairs.
select 'attendance_history_v1' as relation, not exists(select from private.attendance_history_v1 x where not exists
 (select from public.athletes y where y.team_id=x.team_id and y.id=x.athlete_id)) as linked
union all
select 'club_membership_history_043' as relation, not exists(select from private.club_membership_history_043 x where not exists
 (select from public.athletes y where y.team_id=x.team_id and y.id=x.athlete_id)) as linked
union all
select 'historical_record_consents_v1' as relation, not exists(select from private.historical_record_consents_v1 x where not exists
 (select from public.athletes y where y.team_id=x.team_id and y.id=x.athlete_id)) as linked
union all
select 'historical_record_departure_v1' as relation, not exists(select from private.historical_record_departure_v1 x where not exists
 (select from public.athletes y where y.team_id=x.team_id and y.id=x.athlete_id)) as linked
union all
select 'reflection_reminder_history_052' as relation, not exists(select from private.reflection_reminder_history_052 x where not exists
 (select from public.athletes y where y.team_id=x.team_id and y.id=x.athlete_id)) as linked
union all
select 'former_athlete_exit_receipts_v1' as relation, not exists(select from private.former_athlete_exit_receipts_v1 x where not exists
 (select from public.athletes y where y.team_id=x.team_id and y.id=x.athlete_id)) as linked
union all
select 'settings' as relation, not exists(select from sakura_sibling_fee_v1.settings x where not exists
 (select from public.teams y where y.id=x.team_id)) as linked
union all
select 'issuance_receipts' as relation, not exists(select from sakura_sibling_fee_v1.issuance_receipts x where not exists
 (select from public.teams y where y.id=x.team_id)) as linked
union all
select 'team_ballots_052' as relation, not exists(select from private.team_ballots_052 x where not exists
 (select from private.team_polls_052 y where y.id=x.poll_id)) as linked
union all
select 'chat_dispatch_recipients_v1' as relation, not exists(select from private.chat_dispatch_recipients_v1 x where not exists
 (select from private.chat_dispatch_v1 y where y.id=x.message_id)) as linked
union all
select 'album_photo_media_v3' as relation, not exists(select from private.album_photo_media_v3 x where not exists
 (select from private.album_photo_albums_v3 y where y.id=x.album_id and y.team_id=x.team_id)) as linked;
