// JSON.parse silently keeps only the last occurrence of a repeated key.
// Check keys in the original, syntax-validated text before trusting any evidence.
export function parseEvidence(bytes) {
  const source = new TextDecoder('utf-8', {fatal: true}).decode(bytes);
  const value = JSON.parse(source);
  const objects = [];
  for (const match of source.matchAll(/[{}]|"(?:[^"\\]|\\.)*"(\s*:)?|(-?\d[\d.eE+-]*)/g)) {
    // Versions and counts are integers. Decimal DB values belong in strings.
    if (match[2] && (!Number.isSafeInteger(Number(match[2])) || String(Number(match[2])) !== match[2])) throw new Error('Inexact number');
    if (match[0] === '{') objects.push(new Set());
    else if (match[0] === '}') objects.pop();
    else if (match[1]) {
      const key = JSON.parse(match[0].slice(0, -match[1].length));
      const keys = objects.at(-1);
      if (keys.has(key)) throw new Error('Duplicate evidence field');
      keys.add(key);
    }
  }
  return value;
}
