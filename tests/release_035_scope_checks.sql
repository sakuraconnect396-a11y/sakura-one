-- Shared distance ranking is validated separately, until diary writes and
-- ranking agree on the canonical distance and actual venue.
DO $test$
BEGIN
    IF to_regprocedure('public.shared_distance_ranking(uuid,date,date,text,text,uuid)') IS NOT NULL THEN
        RAISE EXCEPTION 'unverified shared distance ranking was enabled in the release fixture';
    END IF;
END;
$test$;
