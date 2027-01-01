-- Beta only. Require a single true result before enabling 1.0 writes.
-- Preserve the existing sender binding. Never decrypt, invoke a sender or edit the queue.
select (select count(*) = 1 and bool_and(enabled is false)
          from private.chat_push_config_v1)
   and (select count(*) = 1 and bool_and(enabled is false and bootstrap_requested is false)
          from private.chat_push_sender_control_v1)
   and (select count(*) = 1 from vault.secrets)
   and exists (select 1 from private.chat_push_sender_control_v1 s
               join vault.secrets v on v.id = s.vault_key_id
               where v.name = 'sakura_chat_push_v1_vapid') as beta_push_paused_and_binding_preserved;
