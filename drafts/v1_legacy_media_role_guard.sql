-- Legacy only. Match the audited function exactly, including SECURITY DEFINER.
begin;
set local lock_timeout='2s';
do $guard$
declare
 expected constant text := $before$CREATE OR REPLACE FUNCTION public.set_media_consent(p_team_id uuid, p_athlete_id uuid, p_internal_photo boolean, p_internal_video boolean, p_external_photo boolean, p_external_video boolean)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  IF auth.uid() IS NULL
    OR NOT public.is_team_member(p_team_id)
    OR NOT EXISTS (
      SELECT 1 FROM public.parent_links p
      WHERE p.team_id = p_team_id
      AND p.athlete_id = p_athlete_id
      AND p.parent_user_id = auth.uid()
    )
  THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  INSERT INTO public.media_consents (
    team_id, athlete_id, parent_user_id,
    internal_photo, internal_video,
    external_photo, external_video
  )
  VALUES (
    p_team_id, p_athlete_id, auth.uid(),
    p_internal_photo, p_internal_video,
    p_external_photo, p_external_video
  )
  ON CONFLICT (
    team_id, athlete_id, parent_user_id
  )
  DO UPDATE SET
    internal_photo = EXCLUDED.internal_photo,
    internal_video = EXCLUDED.internal_video,
    external_photo = EXCLUDED.external_photo,
    external_video = EXCLUDED.external_video,
    updated_at = now();

  RETURN true;
END;
$function$
$before$;
begin
 if replace(pg_catalog.pg_get_functiondef(
   'public.set_media_consent(uuid,uuid,boolean,boolean,boolean,boolean)'::regprocedure),
   chr(13),'') <> expected then raise exception 'Unexpected media consent function'; end if;
end $guard$;
CREATE OR REPLACE FUNCTION public.set_media_consent(p_team_id uuid, p_athlete_id uuid, p_internal_photo boolean, p_internal_video boolean, p_external_photo boolean, p_external_video boolean)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  IF auth.uid() IS NULL
    OR NOT EXISTS (
      SELECT 1 FROM public.team_members m
      WHERE m.team_id = p_team_id AND m.user_id = auth.uid() AND m.role = 'parent'
      FOR SHARE
    )
    OR NOT EXISTS (
      SELECT 1 FROM public.parent_links p
      WHERE p.team_id = p_team_id
      AND p.athlete_id = p_athlete_id
      AND p.parent_user_id = auth.uid()
      FOR SHARE
    )
  THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  INSERT INTO public.media_consents (
    team_id, athlete_id, parent_user_id,
    internal_photo, internal_video,
    external_photo, external_video
  )
  VALUES (
    p_team_id, p_athlete_id, auth.uid(),
    p_internal_photo, p_internal_video,
    p_external_photo, p_external_video
  )
  ON CONFLICT (
    team_id, athlete_id, parent_user_id
  )
  DO UPDATE SET
    internal_photo = EXCLUDED.internal_photo,
    internal_video = EXCLUDED.internal_video,
    external_photo = EXCLUDED.external_photo,
    external_video = EXCLUDED.external_video,
    updated_at = now();

  RETURN true;
END;
$function$;
commit;
