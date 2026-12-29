// Server only. Inject an authenticated RPC client and a local preparation
// function. The returned sender must issue a single request with retries off.
const notice = Object.freeze({title: 'SAKURA ONE', body: '新しいお知らせがあります。'});
const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;

async function bounded(action, timeout) {
  const controller = new AbortController();
  let timer;
  try {
    return await Promise.race([
      new Promise((_, reject) => {
        timer = setTimeout(() => {
          reject(new Error('Timeout'));
          controller.abort();
        }, timeout);
      }),
      Promise.resolve().then(() => action(controller.signal)),
    ]);
  } finally {
    clearTimeout(timer);
  }
}

export async function runPushBatch({client, prepare, limit = 10, timeout = 10000}) {
  if (!Number.isInteger(limit) || limit < 1 || limit > 100 ||
      !Number.isInteger(timeout) || timeout < 1 || timeout > 60000 ||
      typeof prepare !== 'function') throw new TypeError('Invalid push configuration');

  // An RPC timeout may hide a committed change. Never repeat the call.
  async function rpc(name, args) {
    try {
      const result = await bounded(signal => {
        const request = client.rpc(name, args);
        return request.abortSignal ? request.abortSignal(signal) : request;
      }, timeout);
      if (result?.error === null) return result.data;
    } catch {
      // Provider errors can contain subscription URLs. Expose counts only.
    }
  }

  const jobs = await rpc('claim_push_deliveries', {p_limit: limit});
  if (!Array.isArray(jobs) || jobs.length > limit) throw new Error('Push claim failed');
  const counts = {sent: 0, cancelled: 0, deferred: 0, denied: 0, unresolved: 0};
  const seen = new Set();
  for (const job of jobs) {
    if (job?.status !== 'processing' || typeof job.id !== 'string' || !uuid.test(job.id) ||
        typeof job.subscription_id !== 'string' || !uuid.test(job.subscription_id) || !Number.isInteger(job.attempt_count) ||
        job.attempt_count < 1 || job.attempt_count > 5 || seen.has(job.id.toLowerCase())) {
      counts.unresolved++;
      continue;
    }
    seen.add(job.id.toLowerCase());
    const args = {p_id: job.id, p_attempt: job.attempt_count};
    const finish = async sent => {
      const saved = await rpc('finish_push_delivery_v1', {...args, p_sent: sent});
      if (saved !== true) counts.unresolved++;
      else if (sent) counts.sent++;
      else counts.cancelled++;
    };
    let send;
    try {
      send = await bounded(signal => prepare(job.subscription_id, signal), timeout);
      if (typeof send !== 'function') throw new TypeError('Missing sender');
    } catch {
      // At the limit only maintenance may cancel an unowned job.
      if (args.p_attempt === 5) counts.unresolved++;
      else if (await rpc('defer_unsent_push_v1', args) === true) counts.deferred++;
      else counts.unresolved++;
      continue;
    }
    const ticket = await rpc('authorize_push_send_once_v1', args);
    if (ticket !== true) {
      // A competing worker may own this attempt. Do not finish its job.
      if (ticket === false) counts.denied++;
      else counts.unresolved++;
      continue;
    }
    let accepted = false;
    try {
      const response = await bounded(signal => send(notice, signal), timeout);
      accepted = Number.isInteger(response?.status) && response.status >= 200 && response.status < 300;
    } catch {
      // The request may already have arrived. Never defer after authorization.
    }
    await finish(accepted);
  }
  return counts;
}
