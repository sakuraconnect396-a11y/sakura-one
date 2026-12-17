// Compare two independently produced manifests without logging their contents.
import {parseEvidence} from './promotion_json_v1.mjs';
import {readEvidenceFile} from './promotion_file_v1.mjs';
import {constants} from 'node:fs';
import {open} from 'node:fs/promises';
import {verifyPromotionManifest} from '../drafts/beta-promotion-manifest-v1.mjs';

async function main(paths) {
  if (paths.length !== 2) {
    console.error('Usage: node scripts/check_beta_promotion_v1.mjs BEFORE.json AFTER.json');
    return 2;
  }
  const files = [];
  try {
    for (const path of paths) files.push(await open(path, constants.O_RDONLY | constants.O_NONBLOCK | constants.O_NOFOLLOW));
    const stats = await Promise.all(files.map(file => file.stat({bigint: true})));
    if (stats.some(s => !s.isFile() || s.size > 65_536n)
        || (stats[0].dev === stats[1].dev && stats[0].ino === stats[1].ino)) {
      console.error('Invalid inputs: use two separate manifest files (up to 64 KiB each).');
      return 2;
    }
    const manifests = await Promise.all(files.map(async (file, index) =>
      parseEvidence(await readEvidenceFile(file, stats[index], 65_536))));
    if (manifests.some(v => !v || typeof v !== 'object' || Array.isArray(v))) {
      console.error('Invalid inputs: both manifests must be JSON objects.');
      return 2;
    }
    const {ok, failures} = verifyPromotionManifest(...manifests);
    if (ok) console.log('Promotion manifest: verified');
    else console.error('Promotion manifest: blocked: ' + failures.join(', '));
    return ok ? 0 : 1;
  } catch {
    console.error('Invalid inputs: could not read two valid JSON manifests.');
    return 2;
  } finally {
    await Promise.allSettled(files.map(file => file.close()));
  }
}

process.exitCode = await main(process.argv.slice(2));
