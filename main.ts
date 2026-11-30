// news-image-20261129, revision r7 ("Broadsheet Meridian + 4 leads").
// The entry is the picture beside this file: a classic white broadsheet
// summing up Sunday 29 November 2026 with 50 stories across 11 regions,
// 13 of them pictured with flat vector scenes drawn in code by gen.py
// during the build and held here as entry.png. This program
// checks the picture is a well-formed PNG inside the gate's limits, then
// copies it byte-for-byte to the output directory the grader provides, so
// every run writes the same bytes. Run locally with:
//   MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, mkdirSync, readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';

const MAX_BYTES = 1048576;
const MAX_SIDE = 1024;
const PNG_MAGIC = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const here = new URL('./entry.png', import.meta.url);
const bytes = readFileSync(here);

function fail(msg) {
  console.error(`entry.png rejected: ${msg}`);
  process.exit(1);
}

if (bytes.length > MAX_BYTES) fail(`${bytes.length} bytes (max ${MAX_BYTES})`);
if (!PNG_MAGIC.every((v, i) => bytes[i] === v)) fail('not a PNG file');
const width = bytes.readUInt32BE(16);
const height = bytes.readUInt32BE(20);
if (width > MAX_SIDE || height > MAX_SIDE) {
  fail(`${width}x${height} (max ${MAX_SIDE}x${MAX_SIDE})`);
}

const digest = createHash('sha256').update(bytes).digest('hex');
mkdirSync(outDir, { recursive: true });
copyFileSync(here, join(outDir, 'entry.png'));
console.log(`entry.png ${width}x${height} ${bytes.length} bytes sha256:${digest.slice(0, 12)}… -> ${outDir}/entry.png`);
