-- Draft only: reject incomplete or duplicate batch selections before updating any fee.
begin;
CREATE OR REPLACE FUNCTION public.confirm_monthly_fees(p_team_id uuid, p_fee_ids uuid[])
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_count integer;
  v_found integer;
  v_methods integer;
  v_months integer;
BEGIN
  IF auth.uid() IS NULL OR NOT coalesce(public.is_team_coach(p_team_id),false) THEN
    RAISE EXCEPTION 'Access denied' USING ERRCODE='42501';
  END IF;

  IF p_fee_ids IS NULL
    OR cardinality(p_fee_ids) = 0
  THEN
    RAISE EXCEPTION 'No fees selected';
  END IF;

  SELECT
    COUNT(*),
    COUNT(DISTINCT payment_method),
    COUNT(DISTINCT billing_month)
  INTO v_found, v_methods, v_months
  FROM (
    SELECT payment_method, billing_month
    FROM public.monthly_fees
    WHERE team_id = p_team_id
      AND id = ANY(p_fee_ids)
    ORDER BY id
    FOR UPDATE
  ) AS locked_fees;

  IF v_found <> cardinality(p_fee_ids) THEN
    RAISE EXCEPTION 'Invalid or duplicate fee selection' USING ERRCODE='22023';
  END IF;

  IF v_methods > 1 OR v_months > 1 THEN
    RAISE EXCEPTION 'Payment method or month mismatch';
  END IF;

  UPDATE public.monthly_fees
  SET
    payment_status = 'paid',
    paid_at = now(),
    confirmed_by = auth.uid()
  WHERE team_id = p_team_id
    AND id = ANY(p_fee_ids)
    AND payment_status = 'unpaid';

  GET DIAGNOSTICS v_count = ROW_COUNT;

  -- A lock wait may outlive the coach membership checked at entry.
  IF auth.uid() IS NULL OR NOT coalesce(public.is_team_coach(p_team_id),false) THEN
    RAISE EXCEPTION 'Access denied' USING ERRCODE='42501';
  END IF;
  RETURN v_count;
END;
$function$;
CREATE OR REPLACE FUNCTION public.cancel_fee_confirmation(p_team_id uuid, p_fee_id uuid)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  IF auth.uid() IS NULL OR NOT coalesce(public.is_team_coach(p_team_id),false) THEN
    RAISE EXCEPTION 'Access denied' USING ERRCODE='42501';
  END IF;

  UPDATE public.monthly_fees
  SET
    payment_status = 'unpaid',
    paid_at = NULL,
    confirmed_by = NULL
  WHERE team_id = p_team_id
    AND id = p_fee_id
    AND payment_status = 'paid';

  IF auth.uid() IS NULL OR NOT coalesce(public.is_team_coach(p_team_id),false) THEN
    RAISE EXCEPTION 'Access denied' USING ERRCODE='42501';
  END IF;
  RETURN FOUND;
END;
$function$;
REVOKE ALL ON FUNCTION public.cancel_fee_confirmation(uuid,uuid) FROM public,anon;
GRANT EXECUTE ON FUNCTION public.cancel_fee_confirmation(uuid,uuid) TO authenticated;
commit;
