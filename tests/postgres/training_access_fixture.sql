-- Synthetic policy exercise for a fresh, isolated PostgreSQL database.
-- This fixture deliberately uses a different schema and role names from the app.
BEGIN;

CREATE ROLE sakura_fixture_authenticated NOLOGIN;
CREATE ROLE sakura_fixture_anonymous NOLOGIN;
CREATE SCHEMA sakura_fixture;
CREATE SCHEMA sakura_fixture_private;

CREATE FUNCTION sakura_fixture_private.viewer_identity()
RETURNS text LANGUAGE sql STABLE SET search_path = ''
AS $function$
    SELECT coalesce(
        nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub',
        current_setting('sakura_fixture.user', true)
    );
$function$;
REVOKE ALL ON FUNCTION sakura_fixture_private.viewer_identity() FROM PUBLIC;

CREATE TABLE sakura_fixture_private.memberships (
    team_id integer NOT NULL,
    user_id text NOT NULL,
    role text NOT NULL CHECK (role IN ('coach', 'athlete', 'parent')),
    active boolean NOT NULL DEFAULT true,
    PRIMARY KEY (team_id, user_id)
);

CREATE TABLE sakura_fixture_private.athletes (
    team_id integer NOT NULL,
    athlete_id integer NOT NULL,
    user_id text NOT NULL,
    active boolean NOT NULL DEFAULT true,
    PRIMARY KEY (team_id, athlete_id),
    FOREIGN KEY (team_id, user_id)
        REFERENCES sakura_fixture_private.memberships (team_id, user_id)
);

CREATE TABLE sakura_fixture_private.parent_links (
    team_id integer NOT NULL,
    athlete_id integer NOT NULL,
    parent_user_id text NOT NULL,
    PRIMARY KEY (team_id, athlete_id, parent_user_id),
    FOREIGN KEY (team_id, athlete_id)
        REFERENCES sakura_fixture_private.athletes (team_id, athlete_id),
    FOREIGN KEY (team_id, parent_user_id)
        REFERENCES sakura_fixture_private.memberships (team_id, user_id)
);

CREATE TABLE sakura_fixture.menus (
    team_id integer NOT NULL,
    id text NOT NULL,
    audience text NOT NULL CHECK (audience IN ('team', 'selected')),
    draft boolean NOT NULL,
    training_date date NOT NULL DEFAULT '2026-12-05',
    detail text NOT NULL DEFAULT '検証用の練習メニュー',
    PRIMARY KEY (team_id, id)
);

CREATE TABLE sakura_fixture_private.targets (
    team_id integer NOT NULL,
    menu_id text NOT NULL,
    athlete_id integer NOT NULL,
    PRIMARY KEY (team_id, menu_id, athlete_id),
    FOREIGN KEY (team_id, menu_id) REFERENCES sakura_fixture.menus (team_id, id),
    FOREIGN KEY (team_id, athlete_id)
        REFERENCES sakura_fixture_private.athletes (team_id, athlete_id)
);

-- The fixture uses a session setting to stand in for a verified auth.uid().
-- It is set by the test harness, not accepted as an input from a client.
CREATE FUNCTION sakura_fixture_private.can_read_menu(
    menu_team integer, menu_id text, menu_audience text, menu_draft boolean
)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = ''
AS $function$
    SELECT EXISTS (
        SELECT 1
        FROM sakura_fixture_private.memberships AS viewer
        WHERE viewer.team_id = menu_team
          AND viewer.user_id = sakura_fixture_private.viewer_identity()
          AND viewer.active
          AND (
              viewer.role = 'coach'
              OR (NOT menu_draft AND EXISTS (
                  SELECT 1
                  FROM sakura_fixture_private.athletes AS athlete
                  JOIN sakura_fixture_private.memberships AS athlete_membership
                    ON athlete_membership.team_id = athlete.team_id
                   AND athlete_membership.user_id = athlete.user_id
                   AND athlete_membership.role = 'athlete'
                   AND athlete_membership.active
                  WHERE athlete.team_id = viewer.team_id
                    AND athlete.active
                    AND (
                        (viewer.role = 'athlete' AND athlete.user_id = viewer.user_id)
                        OR (viewer.role = 'parent' AND EXISTS (
                            SELECT 1
                            FROM sakura_fixture_private.parent_links AS link
                            WHERE link.team_id = athlete.team_id
                              AND link.athlete_id = athlete.athlete_id
                              AND link.parent_user_id = viewer.user_id
                        ))
                    )
                    AND (menu_audience = 'team' OR EXISTS (
                        SELECT 1
                        FROM sakura_fixture_private.targets AS target
                        WHERE target.team_id = athlete.team_id
                          AND target.menu_id = can_read_menu.menu_id
                          AND target.athlete_id = athlete.athlete_id
                    ))
              ))
          )
    );
$function$;

REVOKE ALL ON FUNCTION sakura_fixture_private.can_read_menu(integer, text, text, boolean)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sakura_fixture_private.can_read_menu(integer, text, text, boolean)
    TO sakura_fixture_authenticated;

ALTER TABLE sakura_fixture.menus ENABLE ROW LEVEL SECURITY;
GRANT USAGE ON SCHEMA sakura_fixture TO sakura_fixture_authenticated, sakura_fixture_anonymous;
GRANT SELECT ON sakura_fixture.menus TO sakura_fixture_authenticated;
CREATE POLICY fixture_menu_read ON sakura_fixture.menus
    FOR SELECT TO sakura_fixture_authenticated
    USING (sakura_fixture_private.can_read_menu(team_id, id, audience, draft));

-- A single operation publishes a draft and its complete audience together.
CREATE FUNCTION sakura_fixture.publish_training_draft(
    p_team integer, p_menu text, p_audience text, p_selected integer[]
)
RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = ''
AS $function$
DECLARE
    valid_targets integer;
BEGIN
    PERFORM 1
    FROM sakura_fixture_private.memberships AS member
    WHERE member.team_id = p_team
      AND member.user_id = sakura_fixture_private.viewer_identity()
      AND member.role = 'coach'
      AND member.active
    FOR SHARE;
    IF NOT FOUND THEN
        RAISE insufficient_privilege USING MESSAGE = 'active team coach required';
    END IF;

    IF p_audience IS NULL OR p_audience NOT IN ('team', 'selected') OR p_selected IS NULL
       OR (p_audience = 'team' AND cardinality(p_selected) <> 0)
       OR (p_audience = 'selected' AND cardinality(p_selected) = 0) THEN
        RAISE invalid_parameter_value USING MESSAGE = 'explicit audience required';
    END IF;

    PERFORM 1 FROM sakura_fixture.menus
    WHERE team_id = p_team AND id = p_menu AND draft
    FOR UPDATE;
    IF NOT FOUND THEN
        RAISE object_not_in_prerequisite_state USING MESSAGE = 'editable draft required';
    END IF;

    IF p_audience = 'selected' THEN
        SELECT count(*) INTO valid_targets
        FROM (
            SELECT athlete.athlete_id
            FROM sakura_fixture_private.athletes AS athlete
            JOIN sakura_fixture_private.memberships AS athlete_member
              ON athlete_member.team_id = athlete.team_id
             AND athlete_member.user_id = athlete.user_id
             AND athlete_member.role = 'athlete'
             AND athlete_member.active
            WHERE athlete.team_id = p_team
              AND athlete.athlete_id = ANY(p_selected)
              AND athlete.active
            FOR SHARE OF athlete, athlete_member
        ) AS eligible;
        IF valid_targets <> cardinality(p_selected) THEN
            RAISE invalid_parameter_value USING MESSAGE = 'some recipients are invalid';
        END IF;
    END IF;

    DELETE FROM sakura_fixture_private.targets
    WHERE team_id = p_team AND menu_id = p_menu;
    INSERT INTO sakura_fixture_private.targets (team_id, menu_id, athlete_id)
        SELECT p_team, p_menu, target FROM unnest(p_selected) AS target;
    UPDATE sakura_fixture.menus
    SET audience = p_audience, draft = false
    WHERE team_id = p_team AND id = p_menu;
END;
$function$;
REVOKE ALL ON FUNCTION sakura_fixture.publish_training_draft(integer, text, text, integer[]) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sakura_fixture.publish_training_draft(integer, text, text, integer[])
    TO sakura_fixture_authenticated;

CREATE TABLE sakura_fixture.training_logs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    team_id integer NOT NULL,
    athlete_id integer NOT NULL,
    log_date date NOT NULL,
    detail text NOT NULL CHECK (btrim(detail) <> ''),
    distance_km numeric CHECK (distance_km >= 0),
    UNIQUE (team_id, athlete_id, log_date),
    FOREIGN KEY (team_id, athlete_id)
        REFERENCES sakura_fixture_private.athletes (team_id, athlete_id)
);
ALTER TABLE sakura_fixture.training_logs ENABLE ROW LEVEL SECURITY;

CREATE FUNCTION sakura_fixture_private.owns_active_diary(di_team integer, di_athlete integer)
RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path = ''
AS $function$
    SELECT EXISTS (
        SELECT 1
        FROM sakura_fixture_private.athletes AS athlete
        JOIN sakura_fixture_private.memberships AS member
          ON member.team_id = athlete.team_id AND member.user_id = athlete.user_id
        WHERE athlete.team_id = di_team AND athlete.athlete_id = di_athlete
          AND athlete.active AND member.active AND member.role = 'athlete'
          AND member.user_id = sakura_fixture_private.viewer_identity()
    );
$function$;
REVOKE ALL ON FUNCTION sakura_fixture_private.owns_active_diary(integer, integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sakura_fixture_private.owns_active_diary(integer, integer)
    TO sakura_fixture_authenticated;
GRANT SELECT ON sakura_fixture.training_logs TO sakura_fixture_authenticated;
GRANT INSERT (team_id, athlete_id, log_date, detail, distance_km)
    ON sakura_fixture.training_logs TO sakura_fixture_authenticated;
GRANT UPDATE (detail, distance_km) ON sakura_fixture.training_logs TO sakura_fixture_authenticated;

CREATE POLICY fixture_diary_read ON sakura_fixture.training_logs
    FOR SELECT TO sakura_fixture_authenticated
    USING (sakura_fixture_private.owns_active_diary(team_id, athlete_id));
CREATE POLICY fixture_diary_create ON sakura_fixture.training_logs
    FOR INSERT TO sakura_fixture_authenticated
    WITH CHECK (sakura_fixture_private.owns_active_diary(team_id, athlete_id));
CREATE POLICY fixture_diary_edit ON sakura_fixture.training_logs
    FOR UPDATE TO sakura_fixture_authenticated
    USING (sakura_fixture_private.owns_active_diary(team_id, athlete_id))
    WITH CHECK (sakura_fixture_private.owns_active_diary(team_id, athlete_id));

INSERT INTO sakura_fixture_private.memberships VALUES
    (1, 'coach', 'coach', true),
    (1, 'athlete_a', 'athlete', true),
    (1, 'athlete_b', 'athlete', true),
    (1, 'parent', 'parent', true),
    (1, 'unlinked_parent', 'parent', true),
    (1, 'retired', 'athlete', false),
    (2, 'other_coach', 'coach', true);

INSERT INTO sakura_fixture_private.athletes VALUES
    (1, 1, 'athlete_a', true),
    (1, 2, 'athlete_b', true),
    (1, 3, 'retired', false);

INSERT INTO sakura_fixture_private.parent_links VALUES
    (1, 1, 'parent'),
    (1, 2, 'parent'),
    (1, 3, 'unlinked_parent');

INSERT INTO sakura_fixture.menus VALUES
    (1, 'team', 'team', false),
    (1, 'selected_a', 'selected', false),
    (1, 'selected_b', 'selected', false),
    (1, 'empty_selection', 'selected', false),
    (1, 'draft', 'team', true),
    (2, 'other_team', 'team', false);

INSERT INTO sakura_fixture_private.targets VALUES
    (1, 'selected_a', 1),
    (1, 'selected_b', 2);

INSERT INTO sakura_fixture.training_logs (team_id, athlete_id, log_date, detail)
    VALUES (1, 3, '2026-12-05', '所属解除前の架空記録');

\if :{?start_api_fixture}
-- The non-superuser gateway can only switch to the two fixture API roles.
CREATE ROLE sakura_fixture_gateway LOGIN NOINHERIT;
GRANT sakura_fixture_authenticated, sakura_fixture_anonymous TO sakura_fixture_gateway;
COMMIT;
\else
CREATE FUNCTION sakura_fixture.assert_visible(identity text, expected text[])
RETURNS void
LANGUAGE plpgsql SECURITY INVOKER SET search_path = ''
AS $function$
DECLARE
    actual text[];
BEGIN
    PERFORM set_config('sakura_fixture.user', identity, true);
    SELECT coalesce(array_agg(id ORDER BY id COLLATE "C"), '{}'::text[])
    INTO actual FROM sakura_fixture.menus;
    IF actual IS DISTINCT FROM expected THEN
        RAISE EXCEPTION '%: expected %, got %', identity, expected, actual;
    END IF;
    RAISE NOTICE '%: PASS', identity;
END;
$function$;
REVOKE ALL ON FUNCTION sakura_fixture.assert_visible(text, text[]) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sakura_fixture.assert_visible(text, text[])
    TO sakura_fixture_authenticated;

SET LOCAL ROLE sakura_fixture_authenticated;
SELECT sakura_fixture.assert_visible('coach', '{draft,empty_selection,selected_a,selected_b,team}');
SELECT sakura_fixture.assert_visible('athlete_a', '{selected_a,team}');
SELECT sakura_fixture.assert_visible('athlete_b', '{selected_b,team}');
SELECT sakura_fixture.assert_visible('parent', '{selected_a,selected_b,team}');
SELECT sakura_fixture.assert_visible('unlinked_parent', '{}');
SELECT sakura_fixture.assert_visible('retired', '{}');
SELECT sakura_fixture.assert_visible('other_coach', '{other_team}');

DO $test$
BEGIN
    PERFORM set_config('sakura_fixture.user', 'athlete_a', true);
    BEGIN
        PERFORM sakura_fixture.publish_training_draft(1, 'draft', 'team', '{}'::integer[]);
        RAISE EXCEPTION 'athlete unexpectedly published a draft';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE 'athlete publish denied: PASS';
    END;
    BEGIN
        UPDATE sakura_fixture.menus SET draft = false WHERE id = 'draft';
        RAISE EXCEPTION 'athlete unexpectedly wrote a draft';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE 'athlete write denied: PASS';
    END;
    BEGIN
        PERFORM athlete_id FROM sakura_fixture_private.targets;
        RAISE EXCEPTION 'athlete unexpectedly read targeting records';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE 'direct targeting records denied: PASS';
    END;
END;
$test$;
RESET ROLE;

SET LOCAL ROLE sakura_fixture_anonymous;
DO $test$
BEGIN
    BEGIN
        PERFORM id FROM sakura_fixture.menus;
        RAISE EXCEPTION 'anonymous unexpectedly read menus';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE 'anonymous: PASS';
    END;
END;
$test$;
RESET ROLE;

SET LOCAL ROLE sakura_fixture_authenticated;
DO $test$
DECLARE
    bad record;
BEGIN
    PERFORM set_config('sakura_fixture.user', 'other_coach', true);
    BEGIN
        PERFORM sakura_fixture.publish_training_draft(1, 'draft', 'team', '{}'::integer[]);
        RAISE EXCEPTION 'coach unexpectedly published a different team menu';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE 'other team publish denied: PASS';
    END;
    PERFORM set_config('sakura_fixture.user', 'coach', true);
    FOR bad IN SELECT * FROM (VALUES
        ('selected', '{}'::integer[]),
        ('selected', ARRAY[1, 3]),
        ('selected', ARRAY[1, 99]),
        ('selected', ARRAY[1, 1]),
        ('team', ARRAY[1])
    ) AS cases(audience, recipients)
    LOOP
        BEGIN
            PERFORM sakura_fixture.publish_training_draft(1, 'draft', bad.audience, bad.recipients);
            RAISE EXCEPTION 'invalid audience unexpectedly published';
        EXCEPTION WHEN invalid_parameter_value THEN
            RAISE NOTICE 'invalid audience %, % denied: PASS', bad.audience, bad.recipients;
        END;
    END LOOP;
END;
$test$;
SELECT sakura_fixture.assert_visible('athlete_a', '{selected_a,team}');
RESET ROLE;

DO $test$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM sakura_fixture.menus WHERE team_id = 1 AND id = 'draft' AND draft)
        OR EXISTS (SELECT 1 FROM sakura_fixture_private.targets WHERE team_id = 1 AND menu_id = 'draft')
    THEN
        RAISE EXCEPTION 'a failed operation changed the draft or its audience';
    END IF;
    RAISE NOTICE 'invalid requests left the draft and targets intact: PASS';
END;
$test$;

INSERT INTO sakura_fixture.menus VALUES (1, 'all_new', 'team', true);
SET LOCAL ROLE sakura_fixture_authenticated;
SELECT set_config('sakura_fixture.user', 'coach', true);
SELECT sakura_fixture.publish_training_draft(1, 'draft', 'selected', ARRAY[1]);
SELECT sakura_fixture.publish_training_draft(1, 'all_new', 'team', '{}'::integer[]);
DO $test$
BEGIN
    BEGIN
        PERFORM sakura_fixture.publish_training_draft(1, 'draft', 'team', '{}'::integer[]);
        RAISE EXCEPTION 'a repeated request unexpectedly broadened an existing audience';
    EXCEPTION WHEN object_not_in_prerequisite_state THEN
        RAISE NOTICE 'repeat publish denied: PASS';
    END;
END;
$test$;
SELECT sakura_fixture.assert_visible('athlete_a', '{all_new,draft,selected_a,team}');
SELECT sakura_fixture.assert_visible('athlete_b', '{all_new,selected_b,team}');
SELECT sakura_fixture.assert_visible('parent', '{all_new,draft,selected_a,selected_b,team}');
RESET ROLE;

UPDATE sakura_fixture_private.memberships
SET active = false
WHERE team_id = 1 AND user_id = 'athlete_a';

SET LOCAL ROLE sakura_fixture_authenticated;
SELECT sakura_fixture.assert_visible('athlete_a', '{}');
SELECT sakura_fixture.assert_visible('parent', '{all_new,selected_b,team}');
RESET ROLE;

ROLLBACK;
\endif
