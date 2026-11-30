// news-image-20261129, revision r3 ("Broadsheet 40").
// The entry is the picture beside this file: a front page of Sunday
// 29 November 2026 with 40 stories, drawn in code by gen.py during the
// build and held here as entry.png. This program copies it to the
// output directory the grader provides, so both runs write the same
// bytes. Run locally with:
//   MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const here = new URL('./entry.png', import.meta.url);
const bytes = readFileSync(here);

// A breach here fails the local run loudly instead of shipping a bad
// file: the server gate would refuse it anyway, so there is no point
// in copying it. On a valid file this branch never runs.
if (bytes.length > 1048576) {
  console.error(`entry.png is ${bytes.length} bytes (max 1048576)`);
  process.exit(1);
}
const pngMagic = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
if (!pngMagic.every((v, i) => bytes[i] === v)) {
  console.error('entry.png is not a PNG');
  process.exit(1);
}
const width = bytes.readUInt32BE(16);
const height = bytes.readUInt32BE(20);
if (width > 1024 || height > 1024) {
  console.error(`entry.png is ${width}x${height} (max 1024x1024)`);
  process.exit(1);
}

mkdirSync(outDir, { recursive: true });
copyFileSync(here, join(outDir, 'entry.png'));
