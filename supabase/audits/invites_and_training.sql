-- 招待・練習メニューの権限監査。利用者データは参照しない。
BEGIN READ ONLY;

SELECT c.relname AS relation, c.relrowsecurity AS rls_enabled,
       c.relforcerowsecurity AS rls_forced
FROM pg_class AS c
JOIN pg_namespace AS n ON n.oid = c.relnamespace
WHERE n.nspname = 'public'
  AND c.relname IN (
    'teams', 'team_members', 'athletes', 'parent_links',
    'team_invites', 'training_menus', 'training_targets', 'training_logs'
  )
ORDER BY relation;

SELECT table_name, ordinal_position, column_name, data_type, is_nullable,
       column_default IS NOT NULL AS has_default
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name IN ('team_invites', 'training_menus', 'training_targets', 'training_logs')
ORDER BY table_name, ordinal_position;

SELECT tablename, policyname, permissive, roles, cmd, qual, with_check
FROM pg_policies
WHERE schemaname = 'public'
  AND tablename IN (
    'teams', 'team_members', 'athletes', 'parent_links',
    'team_invites', 'training_menus', 'training_targets', 'training_logs'
  )
ORDER BY tablename, policyname;

SELECT c.relname AS relation, a.attname AS column_name, r.rolname AS role,
       has_column_privilege(r.oid, c.oid, a.attnum, 'SELECT') AS can_select,
       has_column_privilege(r.oid, c.oid, a.attnum, 'INSERT') AS can_insert,
       has_column_privilege(r.oid, c.oid, a.attnum, 'UPDATE') AS can_update,
       has_table_privilege(r.oid, c.oid, 'DELETE') AS can_delete
FROM pg_class AS c
JOIN pg_namespace AS n ON n.oid = c.relnamespace
JOIN pg_attribute AS a ON a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped
CROSS JOIN pg_roles AS r
WHERE n.nspname = 'public'
  AND c.relname IN ('athletes', 'team_invites', 'training_menus', 'training_targets', 'training_logs')
  AND r.rolname IN ('anon', 'authenticated')
ORDER BY relation, a.attnum, role;

SELECT tablename, indexname, indexdef
FROM pg_indexes
WHERE schemaname = 'public'
  AND tablename IN ('training_logs', 'training_targets')
ORDER BY tablename, indexname;

SELECT p.proname AS function, pg_get_function_identity_arguments(p.oid) AS arguments,
       p.prosecdef AS security_definer,
       ARRAY(SELECT setting FROM unnest(p.proconfig) AS setting
             WHERE setting LIKE 'search_path=%') AS search_path_settings,
       has_function_privilege('anon', p.oid, 'EXECUTE') AS anon_execute,
       has_function_privilege('authenticated', p.oid, 'EXECUTE') AS authenticated_execute
FROM pg_proc AS p
JOIN pg_namespace AS n ON n.oid = p.pronamespace
WHERE n.nspname = 'public'
  AND p.proname IN (
    'is_team_member', 'is_team_coach', 'create_invite', 'accept_invite', 'revoke_invite'
  )
ORDER BY function, arguments;

COMMIT;
