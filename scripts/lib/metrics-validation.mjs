// Validation for the session-metrics scenarios in evals/metrics/scenarios/.
// No dependencies; Node.js 22+.
//
// A scenario is one fixed, named piece of work a skill is measured on: an
// existing eval case, rerun by hand. These checks keep each scenario pointing
// at a skill folder and an eval case that exist.
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { join } from 'node:path';

export const SCENARIO_KEYS = ['id', 'skill', 'eval', 'covers', 'prompt_source'];

const ID_PATTERN = /^[a-z0-9]+(-[a-z0-9]+)*$/;

function readJson(file) {
  return JSON.parse(readFileSync(file, 'utf8'));
}

/**
 * Check — every scenario file names a skill folder and an eval case that exist,
 * has an id equal to its file stem, covers at least one path pattern, covers
 * its own skill folder, measures a skill no other scenario measures, and
 * shares no skill-folder pattern (`skills/<skill>/...`, for a skill some
 * scenario measures) with another scenario. Shared `skills/dapr-shared/...`
 * patterns may repeat: those templates really do serve several scenarios. Returns an array of failure
 * strings, one per violated rule.
 */
export function checkMetricsScenarios(repoRoot) {
  const failures = [];
  const dir = join(repoRoot, 'evals', 'metrics', 'scenarios');
  const files = existsSync(dir)
    ? readdirSync(dir).filter((f) => f.endsWith('.json')).sort()
    : [];
  if (files.length === 0) {
    return ['evals/metrics/scenarios -> has no scenario files'];
  }

  const claims = []; // [scenario id, pattern], in file order
  const skills = new Set();
  for (const file of files) {
    const stem = file.slice(0, -'.json'.length);
    let record;
    try {
      record = readJson(join(dir, file));
    } catch (err) {
      failures.push(`${stem} -> ${file} is not valid JSON: ${err.message}`);
      continue;
    }
    if (record === null || typeof record !== 'object' || Array.isArray(record)) {
      failures.push(`${stem} -> ${file} is not a JSON object`);
      continue;
    }
    const name = typeof record?.id === 'string' && record.id !== '' ? record.id : stem;
    const fail = (message) => failures.push(`${name} -> ${message}`);

    const missing = SCENARIO_KEYS.filter((key) => !(key in record));
    if (missing.length > 0) {
      fail(`${file} is missing ${missing.map((k) => `\`${k}\``).join(', ')}`);
      continue;
    }

    if (record.id !== stem) {
      fail(`id "${record.id}" does not equal its file stem "${stem}"`);
    } else if (!ID_PATTERN.test(record.id)) {
      fail(`id "${record.id}" must be lowercase and hyphenated`);
    }

    const skill = String(record.skill);
    // Two scenarios measuring one skill is the copy-paste mistake: the second file was meant to
    // name a different skill, and nothing else in the record would catch it.
    if (skills.has(skill)) {
      fail(`skill "${skill}" is already measured by another scenario`);
    }
    skills.add(skill);
    const skillDir = join(repoRoot, 'skills', skill);
    const skillExists = existsSync(skillDir) && statSync(skillDir).isDirectory();
    if (!skillExists) {
      fail(`skill "${record.skill}" has no folder under skills/`);
    }

    const suiteFile = join(repoRoot, String(record.prompt_source));
    if (!existsSync(suiteFile)) {
      fail(`prompt_source ${record.prompt_source} does not exist`);
    } else {
      let ids = null;
      try {
        ids = readJson(suiteFile).evals.map((c) => c.id);
      } catch {
        fail(`prompt_source ${record.prompt_source} is not an eval suite with an \`evals\` array`);
      }
      if (ids && !ids.includes(record.eval)) {
        fail(`eval ${record.eval} is not an id in ${record.prompt_source}`);
      }
    }

    if (!Array.isArray(record.covers) || record.covers.length === 0) {
      fail('`covers` must list at least one path pattern');
    } else if (!record.covers.every((p) => typeof p === 'string' && p !== '')) {
      fail('`covers` must hold only non-empty strings');
    } else {
      // `skill` is read nowhere in the gate, so `covers` is the only thing tying a scenario to the
      // skill it measures. Without this, deleting "skills/<skill>/**" from one file would let every
      // change to that skill fall through to the uncovered-path rule, which asks for no rows at all.
      const prefix = `skills/${skill}/`;
      if (skillExists && !record.covers.some((p) => p.startsWith(prefix))) {
        fail(`covers has no pattern under "${prefix}", so nothing makes a change to the skill "${name}" measures need its rows`);
      }
      for (const pattern of new Set(record.covers)) claims.push([name, pattern]);
    }
  }

  const owners = new Map(); // skill-folder pattern -> scenario id that claimed it first
  for (const [name, pattern] of claims) {
    const folder = /^skills\/([^/]+)\//.exec(pattern);
    if (!folder || !skills.has(folder[1])) continue;
    if (owners.has(pattern)) {
      failures.push(`${name} -> covers "${pattern}", the skill folder ${owners.get(pattern)} already covers`);
    } else {
      owners.set(pattern, name);
    }
  }
  return failures;
}
