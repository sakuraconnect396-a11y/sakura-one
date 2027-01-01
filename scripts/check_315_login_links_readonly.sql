-- Run separately per source. Return only flags, never merge accounts by email.
with active as (
  select id, lower(btrim(email)) as addr, email_confirmed_at is not null as verified
  from auth.users
  where deleted_at is null and not coalesce(is_anonymous,false)
    and nullif(btrim(email),'') is not null
), links as (
  select a.id, count(i.user_id) as n,
    count(*) filter (where lower(btrim(i.identity_data->>'email')) = a.addr) as matching
  from active a left join auth.identities i on i.user_id = a.id and i.provider = 'email'
  group by a.id
)
select exists(select from active) as has_accounts,
  not exists(select from active group by addr having count(*) > 1) as unique_addresses,
  not exists(select from links where n > 0 and (n <> 1 or matching <> 1)) as email_links_match,
  not exists(select from active a where verified and not exists
    (select from auth.identities i where i.user_id = a.id)) as verified_have_identity;
