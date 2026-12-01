#!/usr/bin/env node
/**
 * Copies the research report written by `oscc-ml report` into the static site so the UI shows
 * real numbers ("Results from run folders") instead of sample data.
 *
 *   npm run sync-report                                   # ../ml_research/runs/report/summary.json
 *   npm run sync-report -- <summary.json>                 # another summary.json (e.g. imported results)
 *   npm run sync-report -- <summary.json> --runs <runs dir> --dataset <extraction.json>
 *
 * `--runs` adds the run folder name of each model (`<UTC timestamp>_<architecture>_<seed>`, the
 * newest per architecture; folders with a suffix such as `_mag` are ignored) and `--dataset` adds
 * the image counts per split (from `oscc-ml tabular-extract`'s extraction.json). Both go to
 * `public/report/context.json`. Nothing is computed or typed by hand: the values are copied.
 *
 * Without a report nothing is copied and the app keeps using clearly labelled sample data.
 */
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  statSync,
  writeFileSync,
} from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const frontendDir = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const targetDir = resolve(frontendDir, 'public', 'report');

function parseArgs(argv) {
  const out = { summary: null, runs: null, dataset: null };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--runs' || arg === '--dataset') {
      const value = argv[i + 1];
      if (!value) {
        console.error(`${arg} needs a path`);
        process.exit(1);
      }
      out[arg.slice(2)] = resolve(value);
      i += 1;
    } else if (out.summary === null) {
      out.summary = resolve(arg);
    } else {
      console.error(`Unexpected argument: ${arg}`);
      process.exit(1);
    }
  }
  return out;
}

function readJson(path) {
  try {
    return JSON.parse(readFileSync(path, 'utf8'));
  } catch (error) {
    console.error(`Not valid JSON: ${path}\n${error}`);
    process.exit(1);
  }
}

const args = parseArgs(process.argv.slice(2));
const source =
  args.summary ?? resolve(frontendDir, '..', 'ml_research', 'runs', 'report', 'summary.json');

if (!existsSync(source)) {
  console.log(`No research report at ${source}.`);
  console.log('The app will show sample data (labelled "Sample data — not real results").');
  process.exit(0);
}

const report = readJson(source);
if (!report || !Array.isArray(report.rows)) {
  console.error(`Not an oscc-ml report summary (no "rows" array): ${source}`);
  process.exit(1);
}

mkdirSync(targetDir, { recursive: true });
copyFileSync(source, resolve(targetDir, 'summary.json'));
console.log(`Copied ${report.rows.length} rows from ${source}`);
console.log(`  -> ${resolve(targetDir, 'summary.json')} (served as /report/summary.json)`);

const context = { runs: {}, dataset: null };
const architectures = new Set(report.rows.map((r) => r.architecture));

if (args.runs) {
  if (!existsSync(args.runs) || !statSync(args.runs).isDirectory()) {
    console.error(`--runs is not a folder: ${args.runs}`);
    process.exit(1);
  }
  const pattern = /^\d{8}T\d{6}Z_(.+)_(\d+)$/;
  for (const name of readdirSync(args.runs).sort()) {
    const match = pattern.exec(name);
    if (!match || !statSync(resolve(args.runs, name)).isDirectory()) continue;
    const arch = match[1];
    if (architectures.has(arch)) context.runs[arch] = name; // sorted: the newest wins
  }
  const missing = [...architectures].filter((a) => !(a in context.runs));
  console.log(
    `Run folders found for ${Object.keys(context.runs).length} of ${architectures.size} models`,
  );
  if (missing.length > 0) console.log(`  no run folder for: ${missing.join(', ')}`);
}

if (args.dataset) {
  const info = readJson(args.dataset);
  const counts = info?.counts;
  const split = {
    train: counts?.train?.images,
    val: counts?.val?.images,
    test: counts?.test?.images,
  };
  const images = info?.n_images;
  if (![images, split.train, split.val, split.test].every(Number.isInteger)) {
    console.error(`No n_images / counts.<split>.images in ${args.dataset}`);
    process.exit(1);
  }
  if (split.train + split.val + split.test !== images) {
    console.error(`Split counts do not add up to n_images in ${args.dataset}`);
    process.exit(1);
  }
  context.dataset = { images, split };
  console.log(
    `Dataset: ${images} images (train ${split.train}, val ${split.val}, test ${split.test})`,
  );
}

if (args.runs || args.dataset) {
  writeFileSync(resolve(targetDir, 'context.json'), `${JSON.stringify(context, null, 2)}\n`);
  console.log(`  -> ${resolve(targetDir, 'context.json')} (served as /report/context.json)`);
}
