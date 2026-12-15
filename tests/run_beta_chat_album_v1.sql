\set ON_ERROR_STOP on
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then raise exception 'Isolated restore required'; end if;
end $$;
\ir ../drafts/beta_chat_album_schema_v1.sql
\ir ../drafts/beta_chat_album_read_access_v1.sql
\ir ../drafts/beta_chat_album_write_access_v1.sql
\ir ../drafts/beta_album_private_storage_v1.sql
\ir ../drafts/beta_album_upload_reservation_v1.sql
\ir ../drafts/beta_album_pending_state_v1.sql
\ir ../drafts/beta_album_finalize_v1.sql
\ir ../drafts/beta_album_quota_v1.sql
\ir ../drafts/beta_album_delete_v1.sql
\ir beta_chat_album_catalog_v1.sql
-- Each draft commits separately. Discard the entire disposable database on failure.
-- Behavior tests require synthetic fixtures and are not implied by catalog success.
