-- Isolated legacy catalog rehearsal only; not a deployment migration.
-- Existing notify_athlete_update() signature, trigger bindings and grants remain.
begin;
CREATE OR REPLACE FUNCTION public.notify_athlete_update()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_type text;
  v_title text;
BEGIN
  IF TG_TABLE_NAME = 'competition_records' THEN
    IF OLD.approval_status IS NOT DISTINCT FROM
      NEW.approval_status THEN
      RETURN NEW;
    END IF;

    v_type := 'competition';
    v_title := '大会記録の承認状況が更新されました';

  ELSIF TG_TABLE_NAME = 'monthly_fees' THEN
    IF OLD.payment_status IS NOT DISTINCT FROM
      NEW.payment_status THEN
      RETURN NEW;
    END IF;

    v_type := 'fee';
    v_title := '月謝の支払い状況が更新されました';
  ELSE
    RETURN NEW;
  END IF;

  -- Existing records can still be administered after exit. Lock the
  -- matching roster row so an exit that won the race is observed before
  -- producing a notice. Do not change behavior for paused athletes.
  PERFORM 1 FROM public.athletes a
  WHERE a.team_id = NEW.team_id
    AND a.id = NEW.athlete_id
    AND a.status IN ('active', 'paused')
  FOR SHARE;
  IF NOT FOUND THEN RETURN NEW; END IF;

  INSERT INTO public.notifications (
    team_id, user_id, notification_type,
    title, body, reference_id
  )
  SELECT DISTINCT
    NEW.team_id,
    m.user_id,
    v_type,
    v_title,
    'アプリ内で詳細をご確認ください。',
    NEW.id
  FROM public.team_members m
  JOIN public.athletes a
    ON a.team_id = NEW.team_id
    AND a.id = NEW.athlete_id
  WHERE m.team_id = NEW.team_id
  AND m.user_id IS DISTINCT FROM auth.uid()
  AND (
    a.user_id = m.user_id
    OR EXISTS (
      SELECT 1 FROM public.parent_links p
      WHERE p.team_id = a.team_id
      AND p.athlete_id = a.id
      AND p.parent_user_id = m.user_id
    )
  );

  RETURN NEW;
END;
$function$;
commit;
