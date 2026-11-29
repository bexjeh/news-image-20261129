// news-image-20261129 entry (Node 22, standard library only).
// The entry is the image beside this file: a front page of Sunday
// 29 November 2026, drawn in code during the build and held here as
// entry.png. The program copies it to /output/entry.png, so both
// grader runs write the same bytes. Outside the grader's container,
// MAKEFUN_OUTPUT_DIR stands in for /output:
//   MAKEFUN_OUTPUT_DIR=out node main.ts
// (the program creates the output directory itself, so no mkdir first)

import { copyFileSync, mkdirSync } from 'node:fs';
import { closeSync, fstatSync, openSync, readSync } from 'node:fs';
import { join } from 'node:path';

const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const src = new URL('./entry.png', import.meta.url);
mkdirSync(outDir, { recursive: true });
copyFileSync(src, join(outDir, 'entry.png'));

// The gate's limits, checked here so a local run names any breach
// before the entry is submitted (the gate itself re-checks the whole
// file: every PNG chunk and the data its header describes).
for (const line of refusals(src)) console.error(line);

/** One line per gate limit the picture at `file` breaks, else none. */
function refusals(file: URL): string[] {
  const fd = openSync(file, 'r');
  let size: number;
  let head: Buffer;
  try {
    size = fstatSync(fd).size;
    head = Buffer.alloc(Math.min(size, 1024));
    head = head.subarray(0, readSync(fd, head, 0, head.length, 0));
  } finally {
    closeSync(fd);
  }
  const found: string[] = [];
  if (size > 1048576) found.push(`entry.png is ${size} bytes (max 1048576)`);
  const dims = pictureSize(head);
  if (dims === null) found.push('entry.png is neither a PNG nor a JPEG');
  else if (dims.width > 1024 || dims.height > 1024) {
    found.push(`entry.png is ${dims.width}x${dims.height} pixels (max 1024x1024)`);
  }
  return found;
}

/** Width and height from a PNG IHDR or a JPEG frame header, else null. */
function pictureSize(b: Uint8Array): { width: number; height: number } | null {
  const u16 = (at: number): number => (b[at]! << 8) | b[at + 1]!;
  const u32 = (at: number): number => ((b[at]! << 24) | (b[at + 1]! << 16) | (b[at + 2]! << 8) | b[at + 3]!) >>> 0;
  const pngMagic = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  if (b.length >= 24 && pngMagic.every((v, i) => b[i] === v)) {
    return { width: u32(16), height: u32(20) };
  }
  if (b.length < 3 || b[0] !== 0xff || b[1] !== 0xd8 || b[2] !== 0xff) return null;
  let at = 2;
  while (at + 9 <= b.length && b[at] === 0xff) {
    const m = b[at + 1]!;
    if (m === 0xff) at += 1;
    else if (m === 0x01 || (m >= 0xd0 && m <= 0xd8)) at += 2;
    else if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) {
      return { width: u16(at + 7), height: u16(at + 5) };
    } else if (m === 0xd9 || m === 0xda) return null;
    else at += 2 + u16(at + 2);
  }
  return null;
}
