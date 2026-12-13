-- Draft only. Apply in isolated integration tests before release.
-- Sharing is governed exclusively by the athlete's per-period privacy settings.
-- Retire the obsolete per-record mutation; retain existing record data.
begin;
drop function if exists private.reflection_parent_consent_052(uuid,uuid,uuid,boolean,bigint);
-- Parent access remains denied until the new linkage/privacy policy is verified.
commit;
