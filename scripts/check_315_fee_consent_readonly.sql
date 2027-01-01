-- Both sources, separately. Return no member or payment data.
select not exists(select from public.monthly_fees where amount is distinct from base_amount-discount_amount or discount_amount not between 0 and base_amount) as amount_preserved;
-- Beta only. Run this statement only against beta.
select not exists(select from public.monthly_fees where sibling_discount_amount not between 0 and discount_amount) as sibling_within_discount,
 not exists(select from public.diary_parent_grants g where not exists (select from public.athletes a where (a.team_id,a.id,a.user_id)=(g.team_id,g.athlete_id,g.owner_id))) as owner_matches,not exists(select from public.wellness_preferences w where not exists(select from public.athletes a where (a.team_id,a.id)=(w.team_id,w.athlete_id))) as wellness_linked;
