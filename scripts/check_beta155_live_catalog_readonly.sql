-- Intended ONLY for the existing beta project. Do not run in production.
-- Read-only transaction: metadata, generic settings and non-identifying counts.
-- Does not invoke any app RPC, return row identifiers, secrets, key material or body text.
begin read only;
set local search_path=pg_catalog,public;
set local statement_timeout='30s';

select current_setting('server_version') as server_version;
select n.nspname,count(*) as relations,count(*) filter(where c.relrowsecurity) as rls_count,
 count(*) filter(where has_table_privilege('anon',c.oid,'SELECT,INSERT,UPDATE,DELETE')
 or has_any_column_privilege('anon',c.oid,'SELECT,INSERT,UPDATE')) as anon_acl,
 count(*) filter(where has_table_privilege('authenticated',c.oid,'SELECT,INSERT,UPDATE,DELETE')
 or has_any_column_privilege('authenticated',c.oid,'SELECT,INSERT,UPDATE')) as user_acl
from pg_class c join pg_namespace n on n.oid=c.relnamespace
where n.nspname in ('private','public','storage','sakura_sibling_fee_v1') and c.relkind in ('r','p')
group by n.nspname order by n.nspname;

select n.nspname,c.relname,c.relrowsecurity,
 has_table_privilege('anon',c.oid,'SELECT,INSERT,UPDATE,DELETE')
 or has_any_column_privilege('anon',c.oid,'SELECT,INSERT,UPDATE') as anon_direct,
 has_table_privilege('authenticated',c.oid,'SELECT,INSERT,UPDATE,DELETE')
 or has_any_column_privilege('authenticated',c.oid,'SELECT,INSERT,UPDATE') as user_direct
from pg_class c join pg_namespace n on n.oid=c.relnamespace
where c.relkind in ('r','p') and ((n.nspname='public' and c.relname in ('team_invites','team_ranking_consent_v1','team_ranking_visibility_v1'))
 or n.nspname='sakura_sibling_fee_v1') order by n.nspname,c.relname;

select n.nspname,count(*) filter(where p.prosecdef) as definer_count,
 count(*) filter(where p.prosecdef and has_function_privilege('authenticated',p.oid,'EXECUTE')) as authenticated_definer_count,
 count(*) filter(where p.prosecdef and has_function_privilege('anon',p.oid,'EXECUTE')) as anon_definer_count,
 array_agg(p.proname order by p.proname) filter(where p.prosecdef and has_function_privilege('anon',p.oid,'EXECUTE')) as anon_definer_names,
 count(*) filter(where p.prosecdef and not exists(select 1 from unnest(p.proconfig) opt where opt like 'search_path=%')) as definer_without_pinned_path
from pg_proc p join pg_namespace n on n.oid=p.pronamespace where p.prokind='f' and n.nspname in ('public','private')
group by n.nspname order by n.nspname;

select schemaname,tablename,policyname,permissive,cmd from pg_policies where
 (schemaname='public' and policyname in ('notes_audience_guard_v1','note_image_read_guard_v1','diary_consent_required','diary_read_withdrawal_guard'))
 or (schemaname='storage' and tablename='objects' and policyname like 'note_image_store_%')
order by schemaname,tablename,policyname;
select id,public,file_size_limit,allowed_mime_types from storage.buckets order by id;

select (select count(*) from private.legacy_chat_readonly_v1) as selected_legacy_readonly_teams,
 (select count(*) from public.club_trial_links_042 where expires_at>now() and remaining>0) as active_trial_links,
 (select coalesce(bool_or(enabled),false) from private.chat_push_config_v1) as push_config_enabled,
 (select coalesce(bool_or(enabled),false) from private.chat_push_sender_control_v1) as push_sender_enabled,
 (select count(*) from private.chat_push_devices_v1 where enabled and expires_at>now()) as currently_enabled_device_count,
 (select count(*) from private.chat_push_sender_runs_v1) as sender_run_count;
commit;
