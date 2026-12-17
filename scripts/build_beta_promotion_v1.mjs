// Offline only: turn explicitly captured projections into a private, keyed manifest.
import {createHmac} from 'node:crypto';
import {constants} from 'node:fs';
import {link, mkdtemp, open, rm, writeFile} from 'node:fs/promises';
import {dirname, join} from 'node:path';
import {formatVersion, required, validEndpoint} from '../drafts/beta-promotion-manifest-v1.mjs';

const projectionLimit = 8 * 1024 * 1024;
const fieldNames = ['projectionVersion', 'authIssuer', 'publicOrigin',
  'restoreVerified', 'roleAccessVerified', 'datasets'];
const exactly = (value, keys) => value !== null && typeof value === 'object'
  && !Array.isArray(value) && Object.keys(value).length === keys.length
  && keys.every(key => Object.hasOwn(value, key));

function invalid() {
  throw new Error('Invalid projection or key');
}

// Canonical JSON with object keys in JS code-unit order. Array field order matters.
// Numeric DB values must be exported as exact decimal strings by the capture step.
function canonical(value, depth = 0) {
  if (depth > 24) invalid();
  if (typeof value === 'number') invalid();
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  const encode = child => canonical(child, depth + 1);
  if (Array.isArray(value)) return '[' + value.map(encode).join(',') + ']';
  return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + encode(value[key])).join(',') + '}';
}

function build(projection, key) {
  if (!exactly(projection, fieldNames) || projection.projectionVersion !== 1
      || !validEndpoint(projection.authIssuer, false) || !validEndpoint(projection.publicOrigin, true)
      || typeof projection.restoreVerified !== 'boolean' || typeof projection.roleAccessVerified !== 'boolean'
      || !exactly(projection.datasets, required)) invalid();

  const {authIssuer, publicOrigin, restoreVerified, roleAccessVerified} = projection;
  const datasets = Object.fromEntries(required.map(name => {
    const rows = projection.datasets[name];
    if (!Array.isArray(rows)) invalid();
    const digest = (domain, ...parts) => {
      const hmac = createHmac('sha256', key).update('sakura-promotion-v1\0' + name + '\0' + domain + '\0');
      for (const part of parts) hmac.update(part);
      return hmac.digest('hex');
    };
    const rowDigests = rows.map(row => {
      if (!Array.isArray(row) || row.length === 0) invalid();
      return digest('row', canonical(row));
    }).sort();
    return [name, {count: rows.length, sha256: digest('dataset', String(rows.length), '\0', rowDigests.join(''))}];
  }));
  return {formatVersion, authIssuer, publicOrigin, restoreVerified, roleAccessVerified, datasets};
}

async function readPrivate(path, limit) {
  const file = await open(path, constants.O_RDONLY | constants.O_NONBLOCK | constants.O_NOFOLLOW);
  try {
    const stat = await file.stat();
    if (!stat.isFile() || (stat.mode & 0o077) !== 0 || stat.size > limit) invalid();
    const bytes = Buffer.alloc(limit + 1);
    let offset = 0;
    while (offset < bytes.length) {
      const {bytesRead} = await file.read(bytes, offset, bytes.length - offset, null);
      if (!bytesRead) break;
      offset += bytesRead;
    }
    if (offset !== stat.size) invalid();
    return bytes.subarray(0, offset);
  } finally {
    await file.close();
  }
}

async function main(args) {
  if (args.length !== 3) {
    console.error('Usage: node scripts/build_beta_promotion_v1.mjs PROJECTION.json KEY.bin NEW_MANIFEST.json');
    return 2;
  }
  const [input, keyPath, output] = args;
  const decoder = new TextDecoder('utf-8', {fatal: true});
  let key;
  let temp;
  try {
    key = await readPrivate(keyPath, 32);
    if (key.length !== 32) invalid();
    const projection = JSON.parse(decoder.decode(await readPrivate(input, projectionLimit)));
    const manifest = build(projection, key);
    temp = await mkdtemp(join(dirname(output), '.sakura-promotion-'));
    const staged = join(temp, 'manifest');
    await writeFile(staged, JSON.stringify(manifest) + '\n', {mode: 0o600, flag: 'wx'});
    await link(staged, output); // Atomic and refuses to replace any existing file.
    console.log('Promotion manifest: created');
    return 0;
  } catch {
    console.error('Invalid input or output: could not create a private promotion manifest.');
    return 2;
  } finally {
    key?.fill(0);
    if (temp) await rm(temp, {recursive: true, force: true}).catch(() => {});
  }
}

process.exitCode = await main(process.argv.slice(2));
