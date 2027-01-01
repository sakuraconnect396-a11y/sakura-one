-- Beta only. No plaintext, identifiers or key material returned.
select (select count(*) = 1 from vault.secrets)
   and (select count(*) = 1 from private.chat_push_sender_control_v1)
   and exists (
       select 1 from private.chat_push_sender_control_v1 s
       join vault.decrypted_secrets v on v.id = s.vault_key_id
       where v.name = 'sakura_chat_push_v1_vapid'
         and v.decrypted_secret ~ '^[A-Za-z0-9_-]{43}$'
         and octet_length(decode(translate(v.decrypted_secret, '-_', '+/') || '=', 'base64')) = 32
   ) as bound_secret_decryptable,
   not exists (
       select from (values ('anon'),('authenticated')) r(role_name)
       where has_schema_privilege(r.role_name, 'vault', 'USAGE')
         and has_column_privilege(r.role_name, 'vault.decrypted_secrets', 'decrypted_secret', 'SELECT')
   ) as no_direct_client_read;
