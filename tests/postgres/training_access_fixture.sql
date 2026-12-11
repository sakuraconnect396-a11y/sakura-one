-- Synthetic policy exercise for a fresh, isolated PostgreSQL database.
-- This fixture deliberately uses a different schema and role names from the app.
BEGIN;

CREATE ROLE sakura_fixture_authenticated NOLOGIN;
CREATE ROLE sakura_fixture_anonymous NOLOGIN;
CREATE SCHEMA sakura_fixture;
CREATE SCHEMA sakura_fixture_private;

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
          AND viewer.user_id = current_setting('sakura_fixture.user', true)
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

UPDATE sakura_fixture_private.memberships
SET active = false
WHERE team_id = 1 AND user_id = 'athlete_a';

SET LOCAL ROLE sakura_fixture_authenticated;
SELECT sakura_fixture.assert_visible('athlete_a', '{}');
SELECT sakura_fixture.assert_visible('parent', '{selected_b,team}');
RESET ROLE;

ROLLBACK;
