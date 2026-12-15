import {chromium, webkit} from 'playwright';

export const chromiumPath = process.env.SAKURA_TEST_CHROMIUM || process.env.REFLECTION_CHROMIUM_PATH;
const filter = process.env.REFLECTION_BROWSER || (process.env.SAKURA_TEST_CHROMIUM ? 'Android' : '');
export const targets = [
  ['Android Chromium', chromium, 'Pixel 7'],
  ['iPhone WebKit', webkit, 'iPhone 13'],
].filter(([label]) => label.startsWith(filter));
if (!targets.length) throw new Error('Unknown REFLECTION_BROWSER: ' + filter);

export function launchOptions(engine) {
  return engine === chromium && chromiumPath ? {executablePath: chromiumPath} : {};
}
