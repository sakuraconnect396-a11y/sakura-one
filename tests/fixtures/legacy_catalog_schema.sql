-- Schema-only baseline derived from the live catalog. No rows, credentials, or jobs.
begin;
set local search_path = public, extensions;
set local check_function_bodies = off;
create table public."athlete_fee_settings" (
  "team_id" uuid not null,
  "athlete_id" uuid not null,
  "course_id" uuid not null,
  "discount_amount" integer default 0 not null,
  "payment_method" text not null
);
alter table public."athlete_fee_settings" enable row level security;
revoke all on public."athlete_fee_settings" from public, anon, authenticated;
create table public."athletes" (
  "id" uuid default gen_random_uuid() not null,
  "team_id" uuid not null,
  "user_id" uuid,
  "name" text not null,
  "grade" text,
  "event" text,
  "status" text default 'active'::text not null,
  "created_at" timestamp with time zone default now() not null
);
alter table public."athletes" enable row level security;
revoke all on public."athletes" from public, anon, authenticated;
create table public."competition_records" (
  "id" uuid default gen_random_uuid() not null,
  "team_id" uuid not null,
  "athlete_id" uuid not null,
  "competition_date" date not null,
  "competition_name" text not null,
  "event" text not null,
  "result_value" numeric not null,
  "result_unit" text not null,
  "wind" numeric,
  "official" boolean default false not null,
  "approval_status" text default 'pending'::text not null,
  "created_by" uuid default auth.uid() not null,
  "approved_by" uuid,
  "approved_at" timestamp with time zone,
  "notes" text,
  "created_at" timestamp with time zone default now() not null
);
alter table public."competition_records" enable row level security;
revoke all on public."competition_records" from public, anon, authenticated;
create table public."event_attendance" (
  "team_id" uuid not null,
  "event_id" uuid not null,
  "athlete_id" uuid not null,
  "status" text default 'attending'::text not null,
  "reason" text,
  "updated_at" timestamp with time zone default now() not null,
  "updated_by" uuid,
  "related_event_id" uuid
);
alter table public."event_attendance" enable row level security;
revoke all on public."event_attendance" from public, anon, authenticated;
create table public."fee_courses" (
  "id" uuid default gen_random_uuid() not null,
  "team_id" uuid not null,
  "name" text not null,
  "monthly_fee" integer not null,
  "active" boolean default true not null,
  "created_at" timestamp with time zone default now() not null
);
alter table public."fee_courses" enable row level security;
revoke all on public."fee_courses" from public, anon, authenticated;
create table public."fee_deadlines" (
  "team_id" uuid not null,
  "payment_method" text not null,
  "deadline_type" text default 'none'::text not null,
  "month_offset" integer default 0 not null,
  "deadline_day" integer
);
alter table public."fee_deadlines" enable row level security;
revoke all on public."fee_deadlines" from public, anon, authenticated;
create table public."monthly_fees" (
  "id" uuid default gen_random_uuid() not null,
  "team_id" uuid not null,
  "athlete_id" uuid not null,
  "billing_month" date not null,
  "course_name" text not null,
  "base_amount" integer not null,
  "discount_amount" integer default 0 not null,
  "amount" integer generated always as ((base_amount - discount_amount)) stored,
  "payment_method" text not null,
  "due_date" date,
  "payment_status" text default 'unpaid'::text not null,
  "paid_at" timestamp with time zone,
  "confirmed_by" uuid,
  "notes" text,
  "created_at" timestamp with time zone default now() not null
);
alter table public."monthly_fees" enable row level security;
revoke all on public."monthly_fees" from public, anon, authenticated;
create table public."notifications" (
  "id" uuid default gen_random_uuid() not null,
  "team_id" uuid not null,
  "user_id" uuid not null,
  "notification_type" text not null,
  "title" text not null,
  "body" text not null,
  "reference_id" uuid,
  "read_at" timestamp with time zone,
  "created_at" timestamp with time zone default now() not null
);
alter table public."notifications" enable row level security;
revoke all on public."notifications" from public, anon, authenticated;
create table public."parent_links" (
  "team_id" uuid not null,
  "athlete_id" uuid not null,
  "parent_user_id" uuid not null
);
alter table public."parent_links" enable row level security;
revoke all on public."parent_links" from public, anon, authenticated;
create table public."team_events" (
  "id" uuid default gen_random_uuid() not null,
  "team_id" uuid not null,
  "title" text not null,
  "event_type" text not null,
  "event_date" date not null,
  "start_time" time without time zone,
  "end_time" time without time zone,
  "location" text,
  "notes" text,
  "attendance_required" boolean default true not null,
  "cancelled" boolean default false not null,
  "created_at" timestamp with time zone default now() not null,
  "end_date" date
);
alter table public."team_events" enable row level security;
revoke all on public."team_events" from public, anon, authenticated;
create table public."team_invites" (
  "id" uuid default gen_random_uuid() not null,
  "team_id" uuid not null,
  "athlete_id" uuid not null,
  "code" uuid default gen_random_uuid() not null,
  "role" text not null,
  "created_by" uuid not null,
  "created_at" timestamp with time zone default now() not null,
  "expires_at" timestamp with time zone default (now() + '7 days'::interval) not null,
  "used_at" timestamp with time zone,
  "used_by" uuid,
  "revoked_at" timestamp with time zone
);
alter table public."team_invites" enable row level security;
revoke all on public."team_invites" from public, anon, authenticated;
create table public."team_members" (
  "team_id" uuid not null,
  "user_id" uuid not null,
  "role" text not null,
  "created_at" timestamp with time zone default now() not null
);
alter table public."team_members" enable row level security;
revoke all on public."team_members" from public, anon, authenticated;
create table public."teams" (
  "id" uuid default gen_random_uuid() not null,
  "name" text not null,
  "created_at" timestamp with time zone default now() not null,
  "record_approval_required" boolean default true not null,
  "direct_chat_enabled" boolean default false not null,
  "album_member_upload_enabled" boolean default false not null,
  "album_storage_limit_bytes" bigint default 104857600 not null
);
alter table public."teams" enable row level security;
revoke all on public."teams" from public, anon, authenticated;
create table public."training_logs" (
  "id" uuid default gen_random_uuid() not null,
  "team_id" uuid not null,
  "athlete_id" uuid not null,
  "log_date" date not null,
  "weather" text,
  "detail" text,
  "times" text,
  "distance_km" numeric,
  "intensity" integer,
  "fatigue" integer,
  "condition" integer,
  "sleep_hours" numeric,
  "weight_kg" numeric,
  "duration_minutes" integer,
  "comment" text,
  "custom_fields" jsonb default '{}'::jsonb not null,
  "created_at" timestamp with time zone default now() not null
);
alter table public."training_logs" enable row level security;
revoke all on public."training_logs" from public, anon, authenticated;
create table public."training_menus" (
  "id" uuid default gen_random_uuid() not null,
  "team_id" uuid not null,
  "training_date" date not null,
  "detail" text not null,
  "notes" text,
  "draft" boolean default true not null,
  "created_at" timestamp with time zone default now() not null
);
alter table public."training_menus" enable row level security;
revoke all on public."training_menus" from public, anon, authenticated;
create table public."training_targets" (
  "team_id" uuid not null,
  "menu_id" uuid not null,
  "athlete_id" uuid not null
);
alter table public."training_targets" enable row level security;
revoke all on public."training_targets" from public, anon, authenticated;
alter table public."athlete_fee_settings" add constraint "athlete_fee_settings_discount_amount_check" CHECK ((discount_amount >= 0));
alter table public."athlete_fee_settings" add constraint "athlete_fee_settings_payment_method_check" CHECK ((payment_method = ANY (ARRAY['cash'::text, 'bank'::text])));
alter table public."athlete_fee_settings" add constraint "athlete_fee_settings_pkey" PRIMARY KEY (team_id, athlete_id);
alter table public."athletes" add constraint "athletes_pkey" PRIMARY KEY (id);
alter table public."athletes" add constraint "athletes_status_check" CHECK ((status = ANY (ARRAY['active'::text, 'paused'::text, 'graduated'::text, 'withdrawn'::text])));
alter table public."athletes" add constraint "athletes_team_id_id_key" UNIQUE (team_id, id);
alter table public."athletes" add constraint "athletes_team_id_user_id_key" UNIQUE (team_id, user_id);
alter table public."competition_records" add constraint "competition_records_approval_status_check" CHECK ((approval_status = ANY (ARRAY['pending'::text, 'approved'::text, 'rejected'::text])));
alter table public."competition_records" add constraint "competition_records_pkey" PRIMARY KEY (id);
alter table public."competition_records" add constraint "competition_records_result_unit_check" CHECK ((result_unit = ANY (ARRAY['seconds'::text, 'meters'::text, 'points'::text])));
alter table public."competition_records" add constraint "competition_records_result_value_check" CHECK ((result_value > (0)::numeric));
alter table public."event_attendance" add constraint "attendance_absent_reason" CHECK (((status <> 'absent'::text) OR ((reason IS NOT NULL) AND (length(btrim(reason)) > 0))));
alter table public."event_attendance" add constraint "attendance_related_event_check" CHECK (((related_event_id IS NULL) OR (related_event_id <> event_id)));
alter table public."event_attendance" add constraint "event_attendance_pkey" PRIMARY KEY (team_id, event_id, athlete_id);
alter table public."event_attendance" add constraint "event_attendance_status_check" CHECK ((status = ANY (ARRAY['attending'::text, 'absent'::text, 'undecided'::text])));
alter table public."fee_courses" add constraint "fee_courses_monthly_fee_check" CHECK ((monthly_fee >= 0));
alter table public."fee_courses" add constraint "fee_courses_pkey" PRIMARY KEY (id);
alter table public."fee_courses" add constraint "fee_courses_team_id_id_key" UNIQUE (team_id, id);
alter table public."fee_deadlines" add constraint "fee_deadlines_check" CHECK ((((deadline_type = 'specific_day'::text) AND (deadline_day IS NOT NULL) AND ((deadline_day >= 1) AND (deadline_day <= 31))) OR ((deadline_type <> 'specific_day'::text) AND (deadline_day IS NULL))));
alter table public."fee_deadlines" add constraint "fee_deadlines_deadline_type_check" CHECK ((deadline_type = ANY (ARRAY['specific_day'::text, 'month_end'::text, 'none'::text])));
alter table public."fee_deadlines" add constraint "fee_deadlines_month_offset_check" CHECK ((month_offset = ANY (ARRAY['-1'::integer, 0])));
alter table public."fee_deadlines" add constraint "fee_deadlines_payment_method_check" CHECK ((payment_method = ANY (ARRAY['cash'::text, 'bank'::text])));
alter table public."fee_deadlines" add constraint "fee_deadlines_pkey" PRIMARY KEY (team_id, payment_method);
alter table public."monthly_fees" add constraint "monthly_fees_base_amount_check" CHECK ((base_amount >= 0));
alter table public."monthly_fees" add constraint "monthly_fees_billing_month_check" CHECK ((EXTRACT(day FROM billing_month) = (1)::numeric));
alter table public."monthly_fees" add constraint "monthly_fees_check" CHECK (((discount_amount >= 0) AND (discount_amount <= base_amount)));
alter table public."monthly_fees" add constraint "monthly_fees_payment_method_check" CHECK ((payment_method = ANY (ARRAY['cash'::text, 'bank'::text])));
alter table public."monthly_fees" add constraint "monthly_fees_payment_status_check" CHECK ((payment_status = ANY (ARRAY['unpaid'::text, 'paid'::text, 'waived'::text])));
alter table public."monthly_fees" add constraint "monthly_fees_pkey" PRIMARY KEY (id);
alter table public."monthly_fees" add constraint "monthly_fees_team_id_athlete_id_billing_month_key" UNIQUE (team_id, athlete_id, billing_month);
alter table public."notifications" add constraint "notifications_notification_type_check" CHECK ((notification_type = ANY (ARRAY['chat'::text, 'training'::text, 'attendance'::text, 'event'::text, 'competition'::text, 'fee'::text, 'poll'::text, 'note'::text, 'album'::text, 'system'::text])));
alter table public."notifications" add constraint "notifications_pkey" PRIMARY KEY (id);
alter table public."parent_links" add constraint "parent_links_pkey" PRIMARY KEY (team_id, athlete_id, parent_user_id);
alter table public."team_events" add constraint "event_date_range_check" CHECK (((end_date IS NULL) OR (end_date >= event_date)));
alter table public."team_events" add constraint "team_events_event_type_check" CHECK ((event_type = ANY (ARRAY['practice'::text, 'competition'::text, 'meeting'::text, 'other'::text, 'makeup'::text, 'camp'::text])));
alter table public."team_events" add constraint "team_events_pkey" PRIMARY KEY (id);
alter table public."team_events" add constraint "team_events_team_id_id_key" UNIQUE (team_id, id);
alter table public."team_invites" add constraint "team_invites_code_key" UNIQUE (code);
alter table public."team_invites" add constraint "team_invites_pkey" PRIMARY KEY (id);
alter table public."team_invites" add constraint "team_invites_role_check" CHECK ((role = ANY (ARRAY['athlete'::text, 'parent'::text])));
alter table public."team_members" add constraint "team_members_pkey" PRIMARY KEY (team_id, user_id, role);
alter table public."team_members" add constraint "team_members_role_check" CHECK ((role = ANY (ARRAY['coach'::text, 'athlete'::text, 'parent'::text])));
alter table public."teams" add constraint "teams_album_storage_limit_bytes_check" CHECK ((album_storage_limit_bytes >= 0));
alter table public."teams" add constraint "teams_pkey" PRIMARY KEY (id);
alter table public."training_logs" add constraint "training_logs_condition_check" CHECK (((condition >= 1) AND (condition <= 10)));
alter table public."training_logs" add constraint "training_logs_distance_km_check" CHECK ((distance_km >= (0)::numeric));
alter table public."training_logs" add constraint "training_logs_duration_minutes_check" CHECK ((duration_minutes >= 0));
alter table public."training_logs" add constraint "training_logs_fatigue_check" CHECK (((fatigue >= 1) AND (fatigue <= 10)));
alter table public."training_logs" add constraint "training_logs_intensity_check" CHECK (((intensity >= 1) AND (intensity <= 10)));
alter table public."training_logs" add constraint "training_logs_pkey" PRIMARY KEY (id);
alter table public."training_logs" add constraint "training_logs_sleep_hours_check" CHECK (((sleep_hours >= (0)::numeric) AND (sleep_hours <= (24)::numeric)));
alter table public."training_logs" add constraint "training_logs_weight_kg_check" CHECK ((weight_kg > (0)::numeric));
alter table public."training_menus" add constraint "training_menus_pkey" PRIMARY KEY (id);
alter table public."training_menus" add constraint "training_menus_team_id_id_key" UNIQUE (team_id, id);
alter table public."training_targets" add constraint "training_targets_pkey" PRIMARY KEY (team_id, menu_id, athlete_id);
alter table public."athlete_fee_settings" add constraint "athlete_fee_settings_team_id_athlete_id_fkey" FOREIGN KEY (team_id, athlete_id) REFERENCES athletes(team_id, id);
alter table public."athlete_fee_settings" add constraint "athlete_fee_settings_team_id_course_id_fkey" FOREIGN KEY (team_id, course_id) REFERENCES fee_courses(team_id, id);
alter table public."athletes" add constraint "athletes_team_id_fkey" FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public."athletes" add constraint "athletes_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id);
alter table public."competition_records" add constraint "competition_records_approved_by_fkey" FOREIGN KEY (approved_by) REFERENCES auth.users(id);
alter table public."competition_records" add constraint "competition_records_created_by_fkey" FOREIGN KEY (created_by) REFERENCES auth.users(id);
alter table public."competition_records" add constraint "competition_records_team_id_athlete_id_fkey" FOREIGN KEY (team_id, athlete_id) REFERENCES athletes(team_id, id);
alter table public."event_attendance" add constraint "attendance_related_event_fk" FOREIGN KEY (team_id, related_event_id) REFERENCES team_events(team_id, id);
alter table public."event_attendance" add constraint "event_attendance_team_id_athlete_id_fkey" FOREIGN KEY (team_id, athlete_id) REFERENCES athletes(team_id, id);
alter table public."event_attendance" add constraint "event_attendance_team_id_event_id_fkey" FOREIGN KEY (team_id, event_id) REFERENCES team_events(team_id, id) ON DELETE CASCADE;
alter table public."event_attendance" add constraint "event_attendance_updated_by_fkey" FOREIGN KEY (updated_by) REFERENCES auth.users(id);
alter table public."fee_courses" add constraint "fee_courses_team_id_fkey" FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public."fee_deadlines" add constraint "fee_deadlines_team_id_fkey" FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public."monthly_fees" add constraint "monthly_fees_confirmed_by_fkey" FOREIGN KEY (confirmed_by) REFERENCES auth.users(id);
alter table public."monthly_fees" add constraint "monthly_fees_team_id_athlete_id_fkey" FOREIGN KEY (team_id, athlete_id) REFERENCES athletes(team_id, id);
alter table public."notifications" add constraint "notifications_team_id_fkey" FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public."notifications" add constraint "notifications_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id);
alter table public."parent_links" add constraint "parent_links_parent_user_id_fkey" FOREIGN KEY (parent_user_id) REFERENCES auth.users(id);
alter table public."parent_links" add constraint "parent_links_team_id_athlete_id_fkey" FOREIGN KEY (team_id, athlete_id) REFERENCES athletes(team_id, id);
alter table public."team_events" add constraint "team_events_team_id_fkey" FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public."team_invites" add constraint "team_invites_created_by_fkey" FOREIGN KEY (created_by) REFERENCES auth.users(id);
alter table public."team_invites" add constraint "team_invites_team_id_athlete_id_fkey" FOREIGN KEY (team_id, athlete_id) REFERENCES athletes(team_id, id);
alter table public."team_invites" add constraint "team_invites_team_id_fkey" FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public."team_invites" add constraint "team_invites_used_by_fkey" FOREIGN KEY (used_by) REFERENCES auth.users(id);
alter table public."team_members" add constraint "team_members_team_id_fkey" FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public."team_members" add constraint "team_members_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id);
alter table public."training_logs" add constraint "training_logs_team_id_athlete_id_fkey" FOREIGN KEY (team_id, athlete_id) REFERENCES athletes(team_id, id);
alter table public."training_menus" add constraint "training_menus_team_id_fkey" FOREIGN KEY (team_id) REFERENCES teams(id);
alter table public."training_targets" add constraint "training_targets_team_id_athlete_id_fkey" FOREIGN KEY (team_id, athlete_id) REFERENCES athletes(team_id, id);
alter table public."training_targets" add constraint "training_targets_team_id_menu_id_fkey" FOREIGN KEY (team_id, menu_id) REFERENCES training_menus(team_id, id) ON DELETE CASCADE;
CREATE INDEX training_logs_athlete_date_idx ON public.training_logs USING btree (team_id, athlete_id, log_date);
CREATE INDEX competition_records_idx ON public.competition_records USING btree (team_id, athlete_id, event);
CREATE INDEX team_events_date_idx ON public.team_events USING btree (team_id, event_date);
CREATE INDEX notifications_user_idx ON public.notifications USING btree (user_id, read_at, created_at DESC);
CREATE INDEX monthly_fees_status_idx ON public.monthly_fees USING btree (team_id, billing_month, payment_status);
CREATE UNIQUE INDEX competition_unique_record ON public.competition_records USING btree (team_id, athlete_id, competition_date, lower(btrim(competition_name)), event, result_value, result_unit);
CREATE OR REPLACE FUNCTION public.accept_invite(p_code uuid)
 RETURNS uuid
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  inv public.team_invites%ROWTYPE;
  uid uuid := auth.uid();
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
    OR inv.expires_at <= now()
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

  UPDATE public.team_invites
  SET used_at = now(), used_by = uid
  WHERE id = inv.id;

  RETURN inv.team_id;
END;
$function$;
revoke all on function public.accept_invite(p_code uuid) from public, anon, authenticated;
grant execute on function public.accept_invite(p_code uuid) to authenticated;
CREATE OR REPLACE FUNCTION public.can_manage_attendance(p_team_id uuid, p_athlete_id uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
  SELECT public.is_team_member(p_team_id)
  AND EXISTS (
    SELECT 1 FROM public.athletes a
    WHERE a.team_id = p_team_id
    AND a.id = p_athlete_id
    AND a.status = 'active'
    AND (
      a.user_id = auth.uid()
      OR EXISTS (
        SELECT 1 FROM public.parent_links p
        WHERE p.team_id = a.team_id
        AND p.athlete_id = a.id
        AND p.parent_user_id = auth.uid()
      )
    )
  );
$function$;
revoke all on function public.can_manage_attendance(p_team_id uuid, p_athlete_id uuid) from public, anon, authenticated;
grant execute on function public.can_manage_attendance(p_team_id uuid, p_athlete_id uuid) to authenticated;
CREATE OR REPLACE FUNCTION public.cancel_fee_confirmation(p_team_id uuid, p_fee_id uuid)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  IF auth.uid() IS NULL
    OR NOT public.is_team_coach(p_team_id)
  THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  UPDATE public.monthly_fees
  SET
    payment_status = 'unpaid',
    paid_at = NULL,
    confirmed_by = NULL
  WHERE team_id = p_team_id
    AND id = p_fee_id
    AND payment_status = 'paid';

  RETURN FOUND;
END;
$function$;
revoke all on function public.cancel_fee_confirmation(p_team_id uuid, p_fee_id uuid) from public, anon, authenticated;
grant execute on function public.cancel_fee_confirmation(p_team_id uuid, p_fee_id uuid) to authenticated;
CREATE OR REPLACE FUNCTION public.check_record_approval()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  IF auth.uid() IS NULL THEN
    RETURN NEW;
  END IF;

  IF public.is_team_coach(NEW.team_id) THEN
    IF NEW.approval_status = 'approved' THEN
      NEW.approved_by := auth.uid();
      NEW.approved_at := now();
    ELSE
      NEW.approved_by := NULL;
      NEW.approved_at := NULL;
    END IF;
  ELSE
    NEW.approved_by := NULL;
    NEW.approved_at := NULL;

    IF EXISTS (
      SELECT 1 FROM public.teams
      WHERE id = NEW.team_id
      AND record_approval_required = false
    ) THEN
      NEW.approval_status := 'approved';
    ELSE
      NEW.approval_status := 'pending';
    END IF;
  END IF;

  RETURN NEW;
END;
$function$;
revoke all on function public.check_record_approval() from public, anon, authenticated;
CREATE OR REPLACE FUNCTION public.confirm_monthly_fees(p_team_id uuid, p_fee_ids uuid[])
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_count integer;
  v_methods integer;
  v_months integer;
BEGIN
  IF auth.uid() IS NULL
    OR NOT public.is_team_coach(p_team_id)
  THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  IF p_fee_ids IS NULL
    OR cardinality(p_fee_ids) = 0
  THEN
    RAISE EXCEPTION 'No fees selected';
  END IF;

  SELECT
    COUNT(DISTINCT payment_method),
    COUNT(DISTINCT billing_month)
  INTO v_methods, v_months
  FROM public.monthly_fees
  WHERE team_id = p_team_id
    AND id = ANY(p_fee_ids);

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

  RETURN v_count;
END;
$function$;
revoke all on function public.confirm_monthly_fees(p_team_id uuid, p_fee_ids uuid[]) from public, anon, authenticated;
grant execute on function public.confirm_monthly_fees(p_team_id uuid, p_fee_ids uuid[]) to authenticated;
CREATE OR REPLACE FUNCTION public.create_invite(p_team_id uuid, p_athlete_id uuid, p_role text)
 RETURNS uuid
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  new_code uuid;
BEGIN
  IF auth.uid() IS NULL
    OR NOT public.is_team_coach(p_team_id)
  THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  IF p_role IS NULL
    OR p_role NOT IN ('athlete', 'parent')
  THEN
    RAISE EXCEPTION 'Invalid role';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM public.athletes
    WHERE id = p_athlete_id
    AND team_id = p_team_id
    AND status = 'active'
  ) THEN
    RAISE EXCEPTION 'Invalid athlete';
  END IF;

  INSERT INTO public.team_invites (
    team_id,
    athlete_id,
    role,
    created_by
  )
  VALUES (
    p_team_id,
    p_athlete_id,
    p_role,
    auth.uid()
  )
  RETURNING code INTO new_code;

  RETURN new_code;
END;
$function$;
revoke all on function public.create_invite(p_team_id uuid, p_athlete_id uuid, p_role text) from public, anon, authenticated;
grant execute on function public.create_invite(p_team_id uuid, p_athlete_id uuid, p_role text) to authenticated;
CREATE OR REPLACE FUNCTION public.generate_monthly_fees(p_team_id uuid, p_billing_month date)
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_month date;
  v_count integer;
BEGIN
  IF auth.uid() IS NULL
    OR NOT public.is_team_coach(p_team_id)
  THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  IF p_billing_month IS NULL THEN
    RAISE EXCEPTION 'Invalid billing month';
  END IF;

  v_month := date_trunc(
    'month', p_billing_month
  )::date;

  INSERT INTO public.monthly_fees (
    team_id,
    athlete_id,
    billing_month,
    course_name,
    base_amount,
    discount_amount,
    payment_method,
    due_date
  )
  SELECT
    s.team_id,
    s.athlete_id,
    v_month,
    c.name,
    c.monthly_fee,
    LEAST(s.discount_amount, c.monthly_fee),
    s.payment_method,
    CASE
      WHEN d.deadline_type = 'month_end'
      THEN (
        m.target_month
        + interval '1 month'
        - interval '1 day'
      )::date

      WHEN d.deadline_type = 'specific_day'
      THEN LEAST(
        m.target_month + (d.deadline_day - 1),
        (
          m.target_month
          + interval '1 month'
          - interval '1 day'
        )::date
      )

      ELSE NULL
    END
  FROM public.athlete_fee_settings s
  JOIN public.athletes a
    ON a.team_id = s.team_id
    AND a.id = s.athlete_id
  JOIN public.fee_courses c
    ON c.team_id = s.team_id
    AND c.id = s.course_id
  LEFT JOIN public.fee_deadlines d
    ON d.team_id = s.team_id
    AND d.payment_method = s.payment_method
  CROSS JOIN LATERAL (
    SELECT (
      v_month + make_interval(
        months => COALESCE(d.month_offset, 0)
      )
    )::date AS target_month
  ) m
  WHERE s.team_id = p_team_id
    AND a.status = 'active'
    AND c.active = true
  ON CONFLICT (
    team_id, athlete_id, billing_month
  ) DO NOTHING;

  GET DIAGNOSTICS v_count = ROW_COUNT;

  RETURN v_count;
END;
$function$;
revoke all on function public.generate_monthly_fees(p_team_id uuid, p_billing_month date) from public, anon, authenticated;
grant execute on function public.generate_monthly_fees(p_team_id uuid, p_billing_month date) to authenticated;
CREATE OR REPLACE FUNCTION public.is_team_coach(tid uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
  SELECT EXISTS (
    SELECT 1 FROM public.team_members
    WHERE team_id = tid
    AND user_id = auth.uid()
    AND role = 'coach'
  );
$function$;
revoke all on function public.is_team_coach(tid uuid) from public, anon, authenticated;
grant execute on function public.is_team_coach(tid uuid) to authenticated;
CREATE OR REPLACE FUNCTION public.is_team_member(tid uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
  SELECT EXISTS (
    SELECT 1 FROM public.team_members
    WHERE team_id = tid
    AND user_id = auth.uid()
  );
$function$;
revoke all on function public.is_team_member(tid uuid) from public, anon, authenticated;
grant execute on function public.is_team_member(tid uuid) to authenticated;
CREATE OR REPLACE FUNCTION public.mark_notification_read(p_notification_id uuid)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  UPDATE public.notifications
  SET read_at = now()
  WHERE id = p_notification_id
  AND user_id = auth.uid()
  AND public.is_team_member(team_id)
  AND read_at IS NULL;

  RETURN FOUND;
END;
$function$;
revoke all on function public.mark_notification_read(p_notification_id uuid) from public, anon, authenticated;
grant execute on function public.mark_notification_read(p_notification_id uuid) to authenticated;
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
revoke all on function public.notify_athlete_update() from public, anon, authenticated;
CREATE OR REPLACE FUNCTION public.notify_attendance_change()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  IF OLD.status IS DISTINCT FROM NEW.status
    OR OLD.reason IS DISTINCT FROM NEW.reason
  THEN
    INSERT INTO public.notifications (
      team_id, user_id, notification_type,
      title, body, reference_id
    )
    SELECT DISTINCT
      NEW.team_id,
      m.user_id,
      'attendance',
      CASE
        WHEN NEW.status = 'absent'
          THEN '不参加の連絡'
        WHEN NEW.status = 'attending'
          THEN '参加への変更'
        ELSE '出欠情報の変更'
      END,
      '選手の出欠情報をご確認ください。',
      NEW.event_id
    FROM public.team_members m
    WHERE m.team_id = NEW.team_id
    AND m.role = 'coach'
    AND m.user_id IS DISTINCT FROM auth.uid();
  END IF;

  RETURN NEW;
END;
$function$;
revoke all on function public.notify_attendance_change() from public, anon, authenticated;
CREATE OR REPLACE FUNCTION public.notify_team_event()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  INSERT INTO public.notifications (
    team_id, user_id, notification_type,
    title, body, reference_id
  )
  SELECT DISTINCT
    NEW.team_id,
    m.user_id,
    'event',
    CASE
      WHEN NEW.cancelled THEN '予定の中止'
      WHEN TG_OP = 'INSERT' THEN '新しい予定'
      ELSE '予定の変更'
    END,
    'スケジュールをご確認ください。',
    NEW.id
  FROM public.team_members m
  WHERE m.team_id = NEW.team_id
  AND m.user_id IS DISTINCT FROM auth.uid();

  RETURN NEW;
END;
$function$;
revoke all on function public.notify_team_event() from public, anon, authenticated;
CREATE OR REPLACE FUNCTION public.notify_training_menu()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  IF NEW.draft = false THEN
    INSERT INTO public.notifications (
      team_id, user_id, notification_type,
      title, body, reference_id
    )
    SELECT DISTINCT
      NEW.team_id,
      m.user_id,
      'training',
      '練習メニューのお知らせ',
      '練習メニューをご確認ください。',
      NEW.id
    FROM public.team_members m
    JOIN public.training_targets t
      ON t.team_id = NEW.team_id
      AND t.menu_id = NEW.id
    JOIN public.athletes a
      ON a.team_id = t.team_id
      AND a.id = t.athlete_id
    WHERE m.team_id = NEW.team_id
    AND a.status = 'active'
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
  END IF;

  RETURN NEW;
END;
$function$;
revoke all on function public.notify_training_menu() from public, anon, authenticated;
CREATE OR REPLACE FUNCTION public.register_event_athletes(p_team_id uuid, p_event_id uuid, p_athlete_ids uuid[] DEFAULT NULL::uuid[])
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  inserted_count integer;
BEGIN
  IF auth.uid() IS NULL
    OR NOT public.is_team_coach(p_team_id)
  THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM public.team_events e
    WHERE e.team_id = p_team_id
    AND e.id = p_event_id
    AND e.cancelled = false
    AND e.attendance_required = true
  ) THEN
    RAISE EXCEPTION 'Invalid event';
  END IF;

  INSERT INTO public.event_attendance (
    team_id, event_id, athlete_id,
    status, updated_by
  )
  SELECT
    p_team_id,
    p_event_id,
    a.id,
    'attending',
    auth.uid()
  FROM public.athletes a
  WHERE a.team_id = p_team_id
    AND a.status = 'active'
    AND (
      p_athlete_ids IS NULL
      OR a.id = ANY(p_athlete_ids)
    )
  ON CONFLICT DO NOTHING;

  GET DIAGNOSTICS inserted_count = ROW_COUNT;

  RETURN inserted_count;
END;
$function$;
revoke all on function public.register_event_athletes(p_team_id uuid, p_event_id uuid, p_athlete_ids uuid[]) from public, anon, authenticated;
grant execute on function public.register_event_athletes(p_team_id uuid, p_event_id uuid, p_athlete_ids uuid[]) to authenticated;
CREATE OR REPLACE FUNCTION public.revoke_invite(p_code uuid)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  IF auth.uid() IS NULL THEN
    RAISE EXCEPTION 'Login required';
  END IF;

  UPDATE public.team_invites
  SET revoked_at = now()
  WHERE code = p_code
    AND public.is_team_coach(team_id)
    AND used_at IS NULL
    AND revoked_at IS NULL;

  RETURN FOUND;
END;
$function$;
revoke all on function public.revoke_invite(p_code uuid) from public, anon, authenticated;
grant execute on function public.revoke_invite(p_code uuid) to authenticated;
CREATE OR REPLACE FUNCTION public.update_attendance_time()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
BEGIN
  NEW.updated_at := now();
  NEW.updated_by := auth.uid();

  IF NEW.status = 'attending' THEN
    NEW.reason := NULL;
  END IF;

  RETURN NEW;
END;
$function$;
revoke all on function public.update_attendance_time() from public, anon, authenticated;
create policy "fee_settings_coach" on public."athlete_fee_settings" as permissive for all to "authenticated" using (is_team_coach(team_id)) with check (is_team_coach(team_id));
create policy "fee_settings_member" on public."athlete_fee_settings" as permissive for select to "authenticated" using (can_manage_attendance(team_id, athlete_id));
create policy "athlete_insert" on public."athletes" as permissive for insert to "authenticated" with check ((is_team_coach(team_id) AND (user_id IS NULL)));
create policy "athlete_read" on public."athletes" as permissive for select to "authenticated" using ((is_team_member(team_id) AND (is_team_coach(team_id) OR (user_id = auth.uid()) OR (EXISTS ( SELECT 1
   FROM parent_links p
  WHERE ((p.team_id = athletes.team_id) AND (p.athlete_id = athletes.id) AND (p.parent_user_id = auth.uid())))))));
create policy "athlete_update" on public."athletes" as permissive for update to "authenticated" using (is_team_coach(team_id)) with check (is_team_coach(team_id));
create policy "records_athlete_insert" on public."competition_records" as permissive for insert to "authenticated" with check ((is_team_member(team_id) AND (created_by = auth.uid()) AND (EXISTS ( SELECT 1
   FROM athletes a
  WHERE ((a.id = competition_records.athlete_id) AND (a.team_id = competition_records.team_id) AND (a.user_id = auth.uid()) AND (a.status = 'active'::text))))));
create policy "records_athlete_read" on public."competition_records" as permissive for select to "authenticated" using ((is_team_member(team_id) AND (EXISTS ( SELECT 1
   FROM athletes a
  WHERE ((a.id = competition_records.athlete_id) AND (a.team_id = competition_records.team_id) AND (a.user_id = auth.uid()))))));
create policy "records_athlete_update" on public."competition_records" as permissive for update to "authenticated" using ((is_team_member(team_id) AND (EXISTS ( SELECT 1
   FROM athletes a
  WHERE ((a.id = competition_records.athlete_id) AND (a.team_id = competition_records.team_id) AND (a.user_id = auth.uid()) AND (a.status = 'active'::text)))))) with check ((is_team_member(team_id) AND (EXISTS ( SELECT 1
   FROM athletes a
  WHERE ((a.id = competition_records.athlete_id) AND (a.team_id = competition_records.team_id) AND (a.user_id = auth.uid()) AND (a.status = 'active'::text))))));
create policy "records_coach_manage" on public."competition_records" as permissive for all to "authenticated" using (is_team_coach(team_id)) with check (is_team_coach(team_id));
create policy "records_parent_read" on public."competition_records" as permissive for select to "authenticated" using ((is_team_member(team_id) AND (EXISTS ( SELECT 1
   FROM parent_links p
  WHERE ((p.team_id = competition_records.team_id) AND (p.athlete_id = competition_records.athlete_id) AND (p.parent_user_id = auth.uid()))))));
create policy "attendance_coach_manage" on public."event_attendance" as permissive for all to "authenticated" using (is_team_coach(team_id)) with check (is_team_coach(team_id));
create policy "attendance_member_read" on public."event_attendance" as permissive for select to "authenticated" using (can_manage_attendance(team_id, athlete_id));
create policy "attendance_member_update" on public."event_attendance" as permissive for update to "authenticated" using ((can_manage_attendance(team_id, athlete_id) AND (EXISTS ( SELECT 1
   FROM team_events e
  WHERE ((e.team_id = event_attendance.team_id) AND (e.id = event_attendance.event_id) AND (e.cancelled = false) AND (e.attendance_required = true)))))) with check (can_manage_attendance(team_id, athlete_id));
create policy "fee_courses_coach" on public."fee_courses" as permissive for all to "authenticated" using (is_team_coach(team_id)) with check (is_team_coach(team_id));
create policy "fee_courses_member" on public."fee_courses" as permissive for select to "authenticated" using ((is_team_member(team_id) AND (active = true)));
create policy "fee_deadlines_coach" on public."fee_deadlines" as permissive for all to "authenticated" using (is_team_coach(team_id)) with check (is_team_coach(team_id));
create policy "fee_deadlines_member" on public."fee_deadlines" as permissive for select to "authenticated" using (is_team_member(team_id));
create policy "monthly_fees_coach_read" on public."monthly_fees" as permissive for select to "authenticated" using (is_team_coach(team_id));
create policy "monthly_fees_member_read" on public."monthly_fees" as permissive for select to "authenticated" using (can_manage_attendance(team_id, athlete_id));
create policy "notifications_own_read" on public."notifications" as permissive for select to "authenticated" using (((user_id = auth.uid()) AND is_team_member(team_id)));
create policy "parent_link_read" on public."parent_links" as permissive for select to "authenticated" using ((is_team_member(team_id) AND ((parent_user_id = auth.uid()) OR is_team_coach(team_id))));
create policy "events_coach_manage" on public."team_events" as permissive for all to "authenticated" using (is_team_coach(team_id)) with check (is_team_coach(team_id));
create policy "events_member_read" on public."team_events" as permissive for select to "authenticated" using (is_team_member(team_id));
create policy "member_read" on public."team_members" as permissive for select to "authenticated" using (((user_id = auth.uid()) OR is_team_coach(team_id)));
create policy "team_read" on public."teams" as permissive for select to "authenticated" using (is_team_member(id));
create policy "team_settings_update" on public."teams" as permissive for update to "authenticated" using (is_team_coach(id)) with check (is_team_coach(id));
create policy "logs_athlete_manage" on public."training_logs" as permissive for all to "authenticated" using ((is_team_member(team_id) AND (EXISTS ( SELECT 1
   FROM athletes a
  WHERE ((a.id = training_logs.athlete_id) AND (a.team_id = training_logs.team_id) AND (a.user_id = auth.uid()) AND (a.status = 'active'::text)))))) with check ((is_team_member(team_id) AND (EXISTS ( SELECT 1
   FROM athletes a
  WHERE ((a.id = training_logs.athlete_id) AND (a.team_id = training_logs.team_id) AND (a.user_id = auth.uid()) AND (a.status = 'active'::text))))));
create policy "logs_coach_manage" on public."training_logs" as permissive for all to "authenticated" using (is_team_coach(team_id)) with check (is_team_coach(team_id));
create policy "logs_parent_read" on public."training_logs" as permissive for select to "authenticated" using ((is_team_member(team_id) AND (EXISTS ( SELECT 1
   FROM parent_links p
  WHERE ((p.team_id = training_logs.team_id) AND (p.athlete_id = training_logs.athlete_id) AND (p.parent_user_id = auth.uid()))))));
create policy "training_coach_manage" on public."training_menus" as permissive for all to "authenticated" using (is_team_coach(team_id)) with check (is_team_coach(team_id));
create policy "training_member_read" on public."training_menus" as permissive for select to "authenticated" using ((is_team_member(team_id) AND (draft = false) AND (EXISTS ( SELECT 1
   FROM training_targets t
  WHERE ((t.team_id = training_menus.team_id) AND (t.menu_id = training_menus.id))))));
create policy "target_coach_manage" on public."training_targets" as permissive for all to "authenticated" using (is_team_coach(team_id)) with check (is_team_coach(team_id));
create policy "target_member_read" on public."training_targets" as permissive for select to "authenticated" using ((is_team_member(team_id) AND (EXISTS ( SELECT 1
   FROM athletes a
  WHERE ((a.id = training_targets.athlete_id) AND (a.team_id = training_targets.team_id) AND (a.status = 'active'::text) AND ((a.user_id = auth.uid()) OR (EXISTS ( SELECT 1
           FROM parent_links p
          WHERE ((p.team_id = a.team_id) AND (p.athlete_id = a.id) AND (p.parent_user_id = auth.uid()))))))))));
CREATE TRIGGER notify_record_status AFTER UPDATE ON public.competition_records FOR EACH ROW EXECUTE FUNCTION notify_athlete_update();
CREATE TRIGGER record_approval_check BEFORE INSERT OR UPDATE ON public.competition_records FOR EACH ROW EXECUTE FUNCTION check_record_approval();
CREATE TRIGGER attendance_time_update BEFORE UPDATE ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION update_attendance_time();
CREATE TRIGGER notify_attendance_update AFTER UPDATE ON public.event_attendance FOR EACH ROW EXECUTE FUNCTION notify_attendance_change();
CREATE TRIGGER notify_fee_status AFTER UPDATE ON public.monthly_fees FOR EACH ROW EXECUTE FUNCTION notify_athlete_update();
CREATE TRIGGER notify_team_event_change AFTER INSERT OR UPDATE ON public.team_events FOR EACH ROW EXECUTE FUNCTION notify_team_event();
CREATE TRIGGER notify_training_menu_update AFTER UPDATE ON public.training_menus FOR EACH ROW WHEN ((old.* IS DISTINCT FROM new.*)) EXECUTE FUNCTION notify_training_menu();
grant insert ("athlete_id","course_id","discount_amount","payment_method","team_id") on public."athlete_fee_settings" to authenticated;
grant select ("athlete_id","course_id","discount_amount","payment_method","team_id") on public."athlete_fee_settings" to authenticated;
grant update ("athlete_id","course_id","discount_amount","payment_method","team_id") on public."athlete_fee_settings" to authenticated;
grant insert ("created_at","event","grade","id","name","status","team_id","user_id") on public."athletes" to authenticated;
grant select ("created_at","event","grade","id","name","status","team_id","user_id") on public."athletes" to authenticated;
grant update ("event","grade","name","status") on public."athletes" to authenticated;
grant insert ("approval_status","approved_at","approved_by","athlete_id","competition_date","competition_name","created_at","created_by","event","id","notes","official","result_unit","result_value","team_id","wind") on public."competition_records" to authenticated;
grant select ("approval_status","approved_at","approved_by","athlete_id","competition_date","competition_name","created_at","created_by","event","id","notes","official","result_unit","result_value","team_id","wind") on public."competition_records" to authenticated;
grant update ("approval_status","approved_at","approved_by","competition_date","competition_name","event","notes","official","result_unit","result_value","wind") on public."competition_records" to authenticated;
grant insert ("athlete_id","event_id","reason","related_event_id","status","team_id","updated_at","updated_by") on public."event_attendance" to authenticated;
grant select ("athlete_id","event_id","reason","related_event_id","status","team_id","updated_at","updated_by") on public."event_attendance" to authenticated;
grant update ("reason","status") on public."event_attendance" to authenticated;
grant insert ("active","created_at","id","monthly_fee","name","team_id") on public."fee_courses" to authenticated;
grant select ("active","created_at","id","monthly_fee","name","team_id") on public."fee_courses" to authenticated;
grant update ("active","created_at","id","monthly_fee","name","team_id") on public."fee_courses" to authenticated;
grant insert ("deadline_day","deadline_type","month_offset","payment_method","team_id") on public."fee_deadlines" to authenticated;
grant select ("deadline_day","deadline_type","month_offset","payment_method","team_id") on public."fee_deadlines" to authenticated;
grant update ("deadline_day","deadline_type","month_offset","payment_method","team_id") on public."fee_deadlines" to authenticated;
grant select ("amount","athlete_id","base_amount","billing_month","confirmed_by","course_name","created_at","discount_amount","due_date","id","notes","paid_at","payment_method","payment_status","team_id") on public."monthly_fees" to authenticated;
grant select ("body","created_at","id","notification_type","read_at","reference_id","team_id","title","user_id") on public."notifications" to authenticated;
grant select ("athlete_id","parent_user_id","team_id") on public."parent_links" to authenticated;
grant insert ("attendance_required","cancelled","created_at","end_date","end_time","event_date","event_type","id","location","notes","start_time","team_id","title") on public."team_events" to authenticated;
grant select ("attendance_required","cancelled","created_at","end_date","end_time","event_date","event_type","id","location","notes","start_time","team_id","title") on public."team_events" to authenticated;
grant update ("attendance_required","cancelled","end_date","end_time","event_date","event_type","location","notes","start_time","title") on public."team_events" to authenticated;
grant select ("created_at","role","team_id","user_id") on public."team_members" to authenticated;
grant select ("album_member_upload_enabled","album_storage_limit_bytes","created_at","direct_chat_enabled","id","name","record_approval_required") on public."teams" to authenticated;
grant update ("album_member_upload_enabled","direct_chat_enabled","record_approval_required") on public."teams" to authenticated;
grant insert ("athlete_id","comment","condition","created_at","custom_fields","detail","distance_km","duration_minutes","fatigue","id","intensity","log_date","sleep_hours","team_id","times","weather","weight_kg") on public."training_logs" to authenticated;
grant select ("athlete_id","comment","condition","created_at","custom_fields","detail","distance_km","duration_minutes","fatigue","id","intensity","log_date","sleep_hours","team_id","times","weather","weight_kg") on public."training_logs" to authenticated;
grant update ("comment","condition","custom_fields","detail","distance_km","duration_minutes","fatigue","intensity","log_date","sleep_hours","times","weather","weight_kg") on public."training_logs" to authenticated;
grant insert ("created_at","detail","draft","id","notes","team_id","training_date") on public."training_menus" to authenticated;
grant select ("created_at","detail","draft","id","notes","team_id","training_date") on public."training_menus" to authenticated;
grant update ("detail","draft","notes","training_date") on public."training_menus" to authenticated;
grant insert ("athlete_id","menu_id","team_id") on public."training_targets" to authenticated;
grant select ("athlete_id","menu_id","team_id") on public."training_targets" to authenticated;
grant delete on public."training_targets" to authenticated;
grant delete on public."training_menus" to authenticated;
grant delete on public."team_events" to authenticated;
grant delete on public."training_logs" to authenticated;
grant delete on public."competition_records" to authenticated;
grant delete on public."event_attendance" to authenticated;
grant delete on public."athlete_fee_settings" to authenticated;
grant delete on public."fee_deadlines" to authenticated;
grant delete on public."fee_courses" to authenticated;
commit;
