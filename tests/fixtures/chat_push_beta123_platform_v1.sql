-- TEST ONLY: provider metadata required by the push device migration.
alter table auth.sessions add column not_after timestamptz;
do $auth_fixture$
begin
 execute replace($auth_definition$create function auth.jwt() returns jsonb language sql stable as $function$
  select@space@
    coalesce(
        nullif(current_setting('request.jwt.claim', true), ''),
        nullif(current_setting('request.jwt.claims', true), '')
    )::jsonb
$function$;$auth_definition$,'@space@',chr(32));
end $auth_fixture$;
alter function auth.jwt() owner to supabase_auth_admin;
