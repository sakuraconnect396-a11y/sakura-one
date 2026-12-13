-- Release candidate. Apply only after staging validation and owner approval.
-- Keep the legacy RPC signature without exposing names to members lacking consent.
BEGIN;

CREATE OR REPLACE FUNCTION public.get_team_rankings(
    p_team_id uuid,
    p_historical boolean DEFAULT false
)
RETURNS TABLE (
    athlete_id uuid, athlete_name text, event text, result_value numeric,
    result_unit text, competition_date date, ranking bigint
)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = ''
AS $function$
BEGIN
    IF auth.uid() IS NULL OR public.is_team_coach(p_team_id) IS NOT TRUE THEN
        RAISE EXCEPTION 'Access denied' USING ERRCODE = '42501';
    END IF;

    IF p_historical IS DISTINCT FROM false THEN RETURN; END IF;

    RETURN QUERY
    WITH best_records AS (
        SELECT DISTINCT ON (r.athlete_id, r.event, r.result_unit)
            r.athlete_id, a.name AS athlete_name, r.event, r.result_value,
            r.result_unit, r.competition_date
        FROM public.competition_records r
        JOIN public.athletes a ON a.id = r.athlete_id AND a.team_id = r.team_id
        WHERE r.team_id = p_team_id AND r.approval_status = 'approved'
          AND r.official = true AND a.status = 'active'
        ORDER BY r.athlete_id, r.event, r.result_unit,
            CASE WHEN r.result_unit = 'seconds' THEN r.result_value ELSE -r.result_value END,
            r.competition_date, r.id
    )
    SELECT b.athlete_id, b.athlete_name, b.event, b.result_value, b.result_unit,
        b.competition_date,
        RANK() OVER (PARTITION BY b.event, b.result_unit ORDER BY
            CASE WHEN b.result_unit = 'seconds' THEN b.result_value ELSE -b.result_value END)
    FROM best_records b
    ORDER BY b.event, b.result_unit, 7;
END;
$function$;

REVOKE ALL ON FUNCTION public.get_team_rankings(uuid, boolean) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.get_team_rankings(uuid, boolean) TO authenticated;
COMMIT;
