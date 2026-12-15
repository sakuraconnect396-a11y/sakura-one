-- Candidate only. Require the existing authenticated RPC and preserve its ACL.
begin;
do $guard$
begin
  if to_regprocedure('public.accept_invite(uuid)') is null
     or has_function_privilege('anon','public.accept_invite(uuid)','EXECUTE')
     or not has_function_privilege('authenticated','public.accept_invite(uuid)','EXECUTE')
  then raise exception 'Unexpected invitation RPC privileges'; end if;
end
$guard$;
CREATE OR REPLACE FUNCTION public.accept_invite(p_code uuid)
 RETURNS uuid
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  inv public.team_invites%ROWTYPE;
  uid uuid := auth.uid();
  accepted_at timestamptz;
BEGIN
  IF uid IS NULL THEN
    RAISE EXCEPTION 'Login required';
  END IF;

  SELECT * INTO inv
  FROM public.team_invites
  WHERE code = p_code
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Invalid invite';
  END IF;

  IF inv.used_at IS NOT NULL
    OR inv.revoked_at IS NOT NULL
    OR inv.expires_at <= clock_timestamp()
  THEN
    RAISE EXCEPTION 'Invite unavailable';
  END IF;

  PERFORM 1 FROM public.athletes
  WHERE id = inv.athlete_id
    AND team_id = inv.team_id
    AND status = 'active'
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Athlete unavailable';
  END IF;

  IF inv.role = 'athlete' THEN

    UPDATE public.athletes
    SET user_id = uid
    WHERE id = inv.athlete_id
      AND team_id = inv.team_id
      AND (user_id IS NULL OR user_id = uid);

    IF NOT FOUND THEN
      RAISE EXCEPTION 'Already linked';
    END IF;

  ELSIF inv.role = 'parent' THEN

    INSERT INTO public.parent_links (
      team_id, athlete_id, parent_user_id
    )
    VALUES (
      inv.team_id, inv.athlete_id, uid
    )
    ON CONFLICT DO NOTHING;

  ELSE
    RAISE EXCEPTION 'Invalid role';
  END IF;

  INSERT INTO public.team_members (
    team_id, user_id, role
  )
  VALUES (
    inv.team_id, uid, inv.role
  )
  ON CONFLICT DO NOTHING;

  -- Athlete and membership writes can wait on concurrent transactions.
  -- Reject the entire redemption if the code expired during those waits.
  accepted_at := clock_timestamp();
  IF inv.expires_at <= accepted_at THEN
    RAISE EXCEPTION 'Invite unavailable';
  END IF;

  UPDATE public.team_invites
  SET used_at = accepted_at, used_by = uid
  WHERE id = inv.id;

  RETURN inv.team_id;
END;
$function$;
commit;
