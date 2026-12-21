// Pure preview arithmetic. Never use browser-calculated amounts to issue bills.
const yenInteger = value => Number.isSafeInteger(value) && value >= 0 && value <= 2147483647;
const validId = value => typeof value === 'string' && value.trim().length > 0;
const pairKey = (a, b) => JSON.stringify([a, b].sort());

/** Course IDs are team-specific, and child IDs identify an explicitly confirmed pair. */
export function previewSiblingFee({ enabled, teamId, rules, members }) {
  if (!validId(teamId) || !Array.isArray(members) || !Array.isArray(rules)) throw new TypeError('invalid input');
  const seen = new Set();
  for (const child of members) {
    if (!child || child.teamId !== teamId || !validId(child.id) || seen.has(child.id) ||
        !validId(child.courseId) || !yenInteger(child.amount)) throw new TypeError('invalid member');
    seen.add(child.id);
  }
  const amounts = new Map();
  for (const rule of rules) {
    if (!rule || rule.teamId !== teamId || !validId(rule.courseA) || !validId(rule.courseB) ||
        !yenInteger(rule.discount)) throw new TypeError('invalid rule');
    const key = pairKey(rule.courseA, rule.courseB);
    if (amounts.has(key)) throw new TypeError('duplicate rule');
    amounts.set(key, rule.discount);
  }
  const subtotal = members.reduce((total, child) => total + child.amount, 0);
  const key = members.length === 2 ? pairKey(members[0].courseId, members[1].courseId) : null;
  const reason = enabled !== true ? 'disabled' : members.length !== 2 ? 'not-pair' :
    !amounts.has(key) ? 'no-rule' : 'rule';
  const requested = reason === 'rule' ? amounts.get(key) : 0;
  // Do not silently cap a bad rule or obscure a zero/negative charge.
  const overAmount = requested > subtotal;
  const discount = overAmount ? 0 : requested;
  return { subtotal, discount, total: subtotal - discount, reason: overAmount ? 'over-amount' : reason };
}
