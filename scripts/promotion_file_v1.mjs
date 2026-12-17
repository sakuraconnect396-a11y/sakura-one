// Read an offline evidence snapshot from an already opened regular file.
// Bound the read itself, not just the size observed before reading.
export async function readEvidenceFile(file, before, limit) {
  if (!before.isFile() || before.size > BigInt(limit)) throw new Error('Invalid evidence file');
  const bytes = Buffer.alloc(Number(before.size) + 1);
  let offset = 0;
  while (offset < bytes.length) {
    const {bytesRead} = await file.read(bytes, offset, bytes.length - offset, offset);
    if (!bytesRead) break;
    offset += bytesRead;
  }
  const after = await file.stat({bigint: true});
  if (BigInt(offset) !== before.size || before.size !== after.size
      || before.mtimeNs !== after.mtimeNs || before.ctimeNs !== after.ctimeNs)
    throw new Error('Evidence changed while reading');
  return bytes.subarray(0, offset);
}
