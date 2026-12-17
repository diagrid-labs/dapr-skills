// Counts emphasis boosters in the skills, so prescription drift shows up
// between measurements instead of a year later.
import { readFileSync, readdirSync } from 'node:fs';
import { join, relative, sep } from 'node:path';

/**
 * The boosters counted, longest phrase first so DO NOT is matched before the
 * words it contains. NEVER and ALWAYS appear nowhere in the skills today; they
 * stay on the list because the point of the check is to notice them arriving.
 */
export const BOOSTERS = ['DO NOT', 'IMPORTANT', 'CRITICAL', 'ALWAYS', 'NEVER', 'MUST'];

/**
 * Per-file target. 10 is the 90th percentile of the measured distribution and
 * the line the six create-workflow-* skills sit on, so a file over it is out of
 * step with the family it belongs to rather than merely prescriptive.
 */
export const TARGET_BOOSTERS_PER_FILE = 10;

/**
 * Repository target, set just above today's total. It is lowered whenever the
 * total drops and raised only with a reason in the commit message. The ratchet
 * test in booster-validation.test.mjs keeps it close to the real number.
 */
export const TARGET_BOOSTERS_TOTAL = 240;

const BOOSTER_RE = new RegExp(`\\b(?:${BOOSTERS.join('|')})\\b`, 'g');

/** Every .md file under dir, at any depth. */
function walkMarkdown(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = join(dir, e.name);
    if (e.isDirectory()) return walkMarkdown(p);
    return e.name.endsWith('.md') ? [p] : [];
  });
}

/**
 * Lines outside fenced code blocks. Generated code legitimately contains these
 * words, and a skill is not more prescriptive for showing a sample that does.
 * An unclosed fence swallows the rest of the file, which is the safe direction:
 * it undercounts rather than blaming a skill for its own code samples.
 */
function unfenced(text) {
  const kept = [];
  let inFence = false;
  for (const line of text.split(/\r?\n/)) {
    if (/^\s*```/.test(line)) {
      inFence = !inFence;
      continue;
    }
    if (!inFence) kept.push(line);
  }
  return kept.join('\n');
}

/** How many emphasis boosters the text uses outside fenced code blocks. */
export function countBoosters(text) {
  return (unfenced(text).match(BOOSTER_RE) ?? []).length;
}

/**
 * Every markdown file under skillsDir that uses at least one booster, as
 * [repo-relative path, count], most boosters first and ties by path.
 */
export function boosterCounts(skillsDir) {
  return walkMarkdown(skillsDir)
    .map((file) => [relative(skillsDir, file).split(sep).join('/'), countBoosters(readFileSync(file, 'utf8'))])
    .filter(([, n]) => n > 0)
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

/** Every booster in skillsDir, summed. */
export function boosterTotal(skillsDir) {
  return boosterCounts(skillsDir).reduce((sum, [, n]) => sum + n, 0);
}

/**
 * Files over the per-file target, as warning strings. Advisory: a booster is
 * not yet known to be worth removing, and will not be until the ablation study
 * says so, so this never fails the build.
 */
export function checkBoosterCount(skillsDir, { maxEach = TARGET_BOOSTERS_PER_FILE } = {}) {
  return boosterCounts(skillsDir)
    .filter(([, n]) => n > maxEach)
    .map(([file, n]) => `${file} -> ${n} emphasis boosters, over ${maxEach}`);
}
