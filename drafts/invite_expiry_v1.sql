-- Candidate only. Require the existing authenticated invitation RPCs and preserve their ACLs.
begin;
do $guard$
begin
  if to_regprocedure('public.accept_invite(uuid)') is null
     or has_function_privilege('anon','public.accept_invite(uuid)','EXECUTE')
     or not has_function_privilege('authenticated','public.accept_invite(uuid)','EXECUTE')
     or to_regprocedure('public.create_invite(uuid,uuid,text)') is null
     or has_function_privilege('anon','public.create_invite(uuid,uuid,text)','EXECUTE')
     or not has_function_privilege('authenticated','public.create_invite(uuid,uuid,text)','EXECUTE')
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
  anchor record;
  uid uuid := auth.uid();
  accepted_at timestamptz;
BEGIN
  IF uid IS NULL THEN
    RAISE EXCEPTION 'Login required';
  END IF;

  -- Resolve the candidate without locking the invite. Every action that touches
  -- both rows must lock the athlete first, then read/lock the invite afresh.
  SELECT id, team_id, athlete_id INTO anchor
  FROM public.team_invites
  WHERE code = p_code;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Invalid invite';
  END IF;

  PERFORM 1 FROM public.athletes
  WHERE id = anchor.athlete_id
    AND team_id = anchor.team_id
    AND status = 'active'
  FOR NO KEY UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Athlete unavailable';
  END IF;

  SELECT * INTO inv
  FROM public.team_invites
  WHERE id = anchor.id AND code = p_code
    AND team_id = anchor.team_id AND athlete_id = anchor.athlete_id
  FOR UPDATE;

  IF NOT FOUND
    OR inv.used_at IS NOT NULL
    OR inv.revoked_at IS NOT NULL
    OR inv.expires_at <= clock_timestamp()
  THEN
    RAISE EXCEPTION 'Invite unavailable';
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
-- Issuance uses the same first lock. A status change that committed while
-- issuance was waiting must not leave an otherwise live code behind.
CREATE OR REPLACE FUNCTION public.create_invite(p_team_id uuid, p_athlete_id uuid, p_role text)
 RETURNS uuid
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  uid uuid := auth.uid();
  new_code uuid;
BEGIN
  IF uid IS NULL OR NOT public.is_team_coach(p_team_id) THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  IF p_role IS NULL OR p_role NOT IN ('athlete', 'parent') THEN
    RAISE EXCEPTION 'Invalid role';
  END IF;

  PERFORM 1 FROM public.athletes
  WHERE id = p_athlete_id AND team_id = p_team_id AND status = 'active'
  FOR NO KEY UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Invalid athlete';
  END IF;

  -- Recheck after a wait; lock the same-team coach row during issuance so an
  -- overlapping removal cannot complete until this transaction ends.
  PERFORM 1 FROM public.team_members
  WHERE team_id = p_team_id AND user_id = uid AND role = 'coach'
  FOR SHARE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  INSERT INTO public.team_invites (team_id, athlete_id, role, created_by)
  VALUES (p_team_id, p_athlete_id, p_role, uid)
  RETURNING code INTO new_code;

  RETURN new_code;
END;
$function$;
commit;
