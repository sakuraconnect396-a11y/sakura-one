set local role authenticated;
set local request.jwt.claim.sub = :'athlete';
select public.accept_invite(:'athlete_code') as athlete_team \gset
set local request.jwt.claim.sub = :'parent';
select public.accept_invite(:'parent_code') as parent_team \gset
reset role;
select 1 / (count(*)=1)::int as matched_family
from athletes a join parent_links l on l.athlete_id=a.id and l.team_id=a.team_id
where a.user_id=:'athlete' and l.parent_user_id=:'parent'
and a.team_id=:'athlete_team' and a.team_id=:'parent_team'
and (select count(*) from team_members)=3
and exists(select from team_members where role='coach' and user_id=:'coach' and team_id=a.team_id)
and (select count(*) from team_invites i join team_members m on m.team_id=i.team_id and m.role=i.role and m.user_id=i.used_by
     where i.athlete_id=a.id and i.used_at is not null
       and ((i.role='athlete' and i.used_by=a.user_id) or (i.role='parent' and i.used_by=l.parent_user_id)))=2;
rollback;
