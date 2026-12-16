import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkMetricsScenarios } from '../lib/metrics-validation.mjs';

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');

function fixture(files) {
  const dir = mkdtempSync(join(tmpdir(), 'metrics-validation-'));
  for (const [rel, content] of Object.entries(files)) {
    const abs = join(dir, rel);
    mkdirSync(dirname(abs), { recursive: true });
    writeFileSync(abs, content);
  }
  return dir;
}

const scenario = (overrides = {}) => ({
  id: 'create-thing',
  skill: 'create-thing',
  eval: 2,
  covers: ['skills/create-thing/**'],
  prompt_source: 'evals/create-thing/evals.json',
  ...overrides,
});

// A repository with a create-thing skill whose suite has cases 1 and 2, plus
// the given scenario files (stem -> record).
function repo(scenarios, extra = {}) {
  const files = {
    'skills/create-thing/SKILL.md': '---\nname: create-thing\n---\n',
    'evals/create-thing/evals.json': JSON.stringify({ skill_name: 'create-thing', evals: [{ id: 1 }, { id: 2 }] }),
    ...extra,
  };
  for (const [stem, record] of Object.entries(scenarios)) {
    files[`evals/metrics/scenarios/${stem}.json`] = JSON.stringify(record, null, 2);
  }
  return fixture(files);
}

test('passes on the repository as it stands', () => {
  assert.deepEqual(checkMetricsScenarios(repoRoot), []);
});

test('passes on a valid scenario, including one saved with CRLF line endings', (t) => {
  const dir = fixture({
    'skills/create-thing/SKILL.md': '---\nname: create-thing\n---\n',
    'evals/create-thing/evals.json': JSON.stringify({ evals: [{ id: 2 }] }, null, 2).replace(/\n/g, '\r\n'),
    'evals/metrics/scenarios/create-thing.json': JSON.stringify(scenario(), null, 2).replace(/\n/g, '\r\n'),
  });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  assert.deepEqual(checkMetricsScenarios(dir), []);
});

test('fails when there are no scenarios at all', (t) => {
  const dir = fixture({ 'README.md': 'x' });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  assert.equal(checkMetricsScenarios(dir).length, 1);
});

test('fails when a scenario names a skill folder that does not exist', (t) => {
  const dir = repo({ 'create-thing': scenario({ skill: 'create-missing' }) });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /create-thing/);
  assert.match(failures[0], /create-missing/);
});

test('fails when a scenario names an eval id its suite does not have', (t) => {
  const dir = repo({ 'create-thing': scenario({ eval: 9 }) });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /create-thing/);
  assert.match(failures[0], /eval 9/);
});

test('fails when the prompt source does not exist', (t) => {
  const dir = repo({ 'create-thing': scenario({ prompt_source: 'evals/nope/evals.json' }) });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /create-thing/);
  assert.match(failures[0], /evals\/nope\/evals\.json/);
});

test('fails when the id does not equal the file stem', (t) => {
  const dir = repo({ 'create-thing': scenario({ id: 'create-other' }) });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /create-other/);
  assert.match(failures[0], /create-thing/);
});

test('fails when the id is not lowercase and hyphenated', (t) => {
  const dir = repo({ 'Create_Thing': scenario({ id: 'Create_Thing' }) });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /Create_Thing/);
});

test('fails when covers is empty', (t) => {
  const dir = repo({ 'create-thing': scenario({ covers: [] }) });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /create-thing/);
  assert.match(failures[0], /covers/);
});

test('fails when a required key is missing', (t) => {
  const record = scenario();
  delete record.prompt_source;
  const dir = repo({ 'create-thing': record });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /create-thing/);
  assert.match(failures[0], /prompt_source/);
});

test('fails when a scenario file is not valid JSON', (t) => {
  const dir = fixture({ 'evals/metrics/scenarios/create-thing.json': '{ nope' });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /create-thing/);
});

test('fails when two scenarios cover the same skill-folder pattern', (t) => {
  const dir = repo(
    {
      'create-thing': scenario(),
      'create-thing-again': scenario({
        id: 'create-thing-again',
        skill: 'create-thing-again',
        covers: ['skills/create-thing-again/**', 'skills/create-thing/**'],
      }),
    },
    { 'skills/create-thing-again/SKILL.md': '---\nname: create-thing-again\n---\n' },
  );
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /create-thing-again/);
  assert.match(failures[0], /skills\/create-thing\/\*\*/);
});

test('passes when two scenarios share a dapr-shared pattern', (t) => {
  const shared = 'skills/dapr-shared/running-*';
  const dir = repo(
    {
      'create-thing': scenario({ covers: ['skills/create-thing/**', shared] }),
      'create-thing-again': scenario({
        id: 'create-thing-again',
        skill: 'create-thing-again',
        covers: ['skills/create-thing-again/**', shared],
      }),
    },
    { 'skills/create-thing-again/SKILL.md': '---\nname: create-thing-again\n---\n' },
  );
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  assert.deepEqual(checkMetricsScenarios(dir), []);
});

test('fails when a scenario file holds JSON that is not an object', (t) => {
  for (const body of ['null', '3', '[]']) {
    const dir = fixture({ 'evals/metrics/scenarios/create-thing.json': body });
    t.after(() => rmSync(dir, { recursive: true, force: true }));
    const failures = checkMetricsScenarios(dir);
    assert.equal(failures.length, 1, body);
    assert.match(failures[0], /create-thing/);
    assert.match(failures[0], /not a JSON object/);
  }
});

test('passes when two scenarios repeat a skills/ pattern for a folder no scenario measures', (t) => {
  const dir = repo(
    {
      'create-thing': scenario({ covers: ['skills/create-thing/**', 'skills/unmeasured/**'] }),
      'create-thing-again': scenario({
        id: 'create-thing-again',
        skill: 'create-thing-again',
        covers: ['skills/create-thing-again/**', 'skills/unmeasured/**'],
      }),
    },
    { 'skills/create-thing-again/SKILL.md': '---\nname: create-thing-again\n---\n' },
  );
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  assert.deepEqual(checkMetricsScenarios(dir), []);
});

test('fails when a scenario covers no pattern for the skill folder it measures', (t) => {
  const dir = repo({ 'create-thing': scenario({ covers: ['skills/dapr-shared/running-*'] }) });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /create-thing/);
  assert.match(failures[0], /skills\/create-thing\//);
});

test('fails when two scenarios measure the same skill', (t) => {
  const dir = repo({
    'create-thing': scenario(),
    'create-thing-again': scenario({ id: 'create-thing-again', covers: ['skills/create-thing/SKILL.md'] }),
  });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkMetricsScenarios(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /skill "create-thing"/);
  assert.match(failures[0], /already measured/);
});
