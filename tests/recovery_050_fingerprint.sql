select format(
 'select %L, count(*), md5(coalesce(string_agg(to_jsonb(t)::text, E''\n'' order by to_jsonb(t)::text collate "C"),'''')) from %s t;',
 relation,relation::regclass)
from unnest(array[
 'public.monthly_fees', 'public.training_team_settings',
 'public.organization_modules_041','public.club_cash_entries_041','public.club_expense_rules_041',
 'public.club_trial_links_042','public.club_trial_applications_042',
 'private.club_membership_clock_043','private.club_membership_history_043',
 'public.club_inventory_044','public.club_inventory_movements_044',
 'public.staff_operations_045','public.trip_plans_049'
]) relation
order by relation
\gexec
