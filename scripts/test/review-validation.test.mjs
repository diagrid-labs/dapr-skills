import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { countFindings, checkReportExampleCounts, checkReviewLanguageCoverage, reviewRuleIdDrift } from '../lib/review-validation.mjs';

const REAL_SKILLS = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', 'skills');

// Writes a map of relative path -> content into a temp directory.
function fixtureFiles(files) {
  const dir = mkdtempSync(join(tmpdir(), 'review-validation-'));
  for (const [rel, content] of Object.entries(files)) {
    const abs = join(dir, rel);
    mkdirSync(dirname(abs), { recursive: true });
    writeFileSync(abs, content);
  }
  return dir;
}

const SUFFIX_LABEL = { dotnet: '.NET', python: 'Python', java: 'Java', typescript: 'TypeScript' };

// A skills folder with one review-activity skill. `described` is the list of
// language words in the description, `linked` the rule-file suffixes linked
// from ## Rules, `rules` maps a suffix to the text of its rule file.
function fixture({ described, linked, rules = {} }) {
  const dir = mkdtempSync(join(tmpdir(), 'review-validation-'));
  const write = (rel, content) => {
    const abs = join(dir, rel);
    mkdirSync(dirname(abs), { recursive: true });
    writeFileSync(abs, content);
  };
  const links = linked
    .map((s) => `- [${SUFFIX_LABEL[s]} rules](../dapr-shared/review-activity-${s}.md) — \`DWF-X-001\``)
    .join('\n');
  write(
    'review-activity/SKILL.md',
    `---\nname: review-activity\ndescription: Read-only audit of things in ${described.join(', ')} for stuff. Use for "review things".\n---\n# Review\n\n## Rules\n\n${links}\n\nRule ids are stable.\n\n## Show final message\n`,
  );
  for (const [suffix, text] of Object.entries(rules)) write(`dapr-shared/review-activity-${suffix}.md`, text);
  return dir;
}

const ruleFile = (ids, extra = '') =>
  `# Thing\n\n## Rules\n\n| Rule id | Severity |\n| --- | --- |\n${ids.map((i) => `| ${i} | warning |`).join('\n')}\n${extra}`;

test('passes on the repository as it stands', () => {
  assert.deepEqual(checkReviewLanguageCoverage(REAL_SKILLS), []);
});

test('flags a language named in the description with no rule file', () => {
  const dir = fixture({ described: ['.NET', 'Python', 'Java', 'TypeScript'], linked: ['dotnet', 'python', 'java'] });
  assert.deepEqual(checkReviewLanguageCoverage(dir), [
    'review-activity/SKILL.md -> description names TypeScript but no review-activity-typescript.md is linked',
  ]);
});

test('flags a rule file the description does not name', () => {
  const dir = fixture({ described: ['.NET', 'Python'], linked: ['dotnet', 'python', 'typescript'] });
  assert.deepEqual(checkReviewLanguageCoverage(dir), [
    'review-activity/SKILL.md -> links review-activity-typescript.md but the description does not name TypeScript',
  ]);
});

test('JavaScript does not count as naming Java, and .NET is matched after its dot', () => {
  const dir = fixture({ described: ['.NET', 'JavaScript'], linked: ['dotnet'] });
  assert.deepEqual(checkReviewLanguageCoverage(dir), []);
});

test('the repository carries exactly the known rule ids that appear in one language only', () => {
  const range = (prefix, from, to = from) =>
    Array.from({ length: to - from + 1 }, (_, i) => `${prefix}-${String(from + i).padStart(3, '0')}`);
  const only = (file, ...ids) => ids.map((id) => `${file} -> rule id ${id} appears in only one language`);
  assert.deepEqual(
    reviewRuleIdDrift(REAL_SKILLS).sort(),
    [
      ...only('review-activity-java.md', 'DWF-ACT-013', 'DWF-ACT-014', 'DWF-ACT-015'),
      ...only('review-determinism-java.md', 'DWF-DET-016', 'DWF-DET-017'),
      ...only('review-management-java.md', 'DWF-MGT-016', 'DWF-MGT-017'),
      // TypeScript-only rules: a workflow declared as a plain function rather than a
      // generator, which the runtime completes immediately without scheduling anything;
      // JSON.stringify payloads; and the second, non-interoperating workflow client API
      // this SDK also carries.
      ...only('review-activity-typescript.md', 'DWF-ACT-016'),
      ...only('review-determinism-typescript.md', 'DWF-DET-018'),
      ...only('review-management-typescript.md', 'DWF-MGT-018'),
      ...only('review-pubsub-publishing-java.md', 'DPS-PUB-013', 'DPS-PUB-014'),
      ...only('review-pubsub-subscriptions-java.md', 'DPS-SUB-017', 'DPS-SUB-018', 'DPS-SUB-019', 'DPS-SUB-020'),
      // TypeScript-only pub/sub rules: publish resolves with { error } on HTTP and throws on
      // gRPC, so a catch is not the whole failure path; and subscribe must run before start().
      ...only('review-pubsub-publishing-typescript.md', 'DPS-PUB-015'),
      ...only('review-pubsub-subscriptions-typescript.md', 'DPS-SUB-021'),
      ...only('review-agent-memory-python.md', ...range('DAG-MEM', 2), ...range('DAG-MEM', 8, 15)),
      ...only('review-agent-observability-python.md', ...range('DAG-OBS', 0), ...range('DAG-OBS', 3), ...range('DAG-OBS', 5), ...range('DAG-OBS', 8), ...range('DAG-OBS', 11, 18)),
      ...only('review-agent-observability-dotnet.md', ...range('DAG-OBS', 9, 10)),
      ...only('review-agent-orchestration-python.md', ...range('DAG-ORCH', 1), ...range('DAG-ORCH', 6), ...range('DAG-ORCH', 8), ...range('DAG-ORCH', 10, 14)),
      ...only('review-agent-tools-python.md', ...range('DAG-TOOL', 9, 10), ...range('DAG-TOOL', 16, 18)),
      ...only('review-agent-tools-dotnet.md', ...range('DAG-TOOL', 14, 15)),
    ].sort(),
  );
});

test('advisory: flags rule ids that appear in one language of a topic', () => {
  const dir = fixture({
    described: ['.NET', 'TypeScript'],
    linked: ['dotnet', 'typescript'],
    rules: {
      dotnet: ruleFile(['DWF-X-001', 'DWF-X-002']),
      typescript: ruleFile(['DWF-X-001', 'DWF-X-099']),
    },
  });
  assert.deepEqual(reviewRuleIdDrift(dir).sort(), [
    'review-activity-dotnet.md -> rule id DWF-X-002 appears in only one language',
    'review-activity-typescript.md -> rule id DWF-X-099 appears in only one language',
  ]);
});

test('advisory: a language may omit a sibling rule when it says so', () => {
  const dir = fixture({
    described: ['.NET', 'TypeScript'],
    linked: ['dotnet', 'typescript'],
    rules: {
      dotnet: ruleFile(['DWF-X-001', 'DWF-X-002']),
      typescript: ruleFile(['DWF-X-001'], '\n## Not applicable\n\n- DWF-X-002: no such thing in TypeScript.\n'),
    },
  });
  assert.deepEqual(reviewRuleIdDrift(dir), []);
});

const report = ({ found, body }) => `# Dapr review — review-x\n\nFound: ${found}\n\n${body}\n## Next steps\n- Run the next skill.\n`;

test('countFindings counts findings per section and stops at Next steps', () => {
  const text = [
    '## Critical',
    '- [DPS-PUB-001] `a.cs:1` — one',
    '- [DPS-PUB-002] `a.cs:2` — two',
    '## Warnings',
    '- [DPS-PUB-006] `a.cs:3` — three',
    '## Next steps',
    '- [DPS-PUB-999] this bullet is after the report and must not count',
  ].join('\n');
  assert.deepEqual(countFindings(text), [2, 1, 0, 0]);
});

test('countFindings does not bleed into a following example', () => {
  const text = [
    '## Critical',
    '- [DPS-PUB-001] `a.cs:1` — one',
    '## Next steps',
    '- next',
    '',
    '## Python worked example',
    '## Critical',
    '- [DPS-PUB-004] `b.py:7` — belongs to the next example',
  ].join('\n');
  assert.deepEqual(countFindings(text), [1, 0, 0, 0]);
});

test('countFindings counts two findings sharing a rule id as two', () => {
  const text = ['## Critical', '- [DPS-PUB-004] `a.py:1` — one', '- [DPS-PUB-004] `a.py:2` — two', '## Next steps'].join('\n');
  assert.deepEqual(countFindings(text), [2, 0, 0, 0]);
});

test('checkReportExampleCounts passes when every example agrees with its bullets', (t) => {
  const dir = fixtureFiles({
    'review-thing/REFERENCE.md': report({
      found: '1 critical, 2 warnings, 0 suggestions, 1 to verify',
      body: [
        '## Critical',
        '- [DWF-DET-001] `a.cs:1` — x',
        '## Warnings',
        '- [DWF-DET-002] `a.cs:2` — y',
        '- [DWF-DET-003] `a.cs:3` — z',
        '## Please verify',
        '- [DWF-DET-004] `a.cs:4` — q',
      ].join('\n'),
    }),
  });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  assert.deepEqual(checkReportExampleCounts(dir), []);
});

test('checkReportExampleCounts reports a Found line that undercounts its bullets', (t) => {
  const dir = fixtureFiles({
    'review-thing/REFERENCE.md': report({
      found: '1 critical, 1 warnings, 0 suggestions, 0 to verify',
      body: ['## Critical', '- [DWF-DET-001] `a.cs:1` — x', '## Warnings', '- [DWF-DET-002] `a.cs:2` — y', '- [DWF-DET-003] `a.cs:3` — z'].join('\n'),
    }),
  });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkReportExampleCounts(dir);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /says 1 warnings, 2 printed/);
});

test('checkReportExampleCounts reports every mismatched column', (t) => {
  const dir = fixtureFiles({
    'review-thing/REFERENCE.md': report({
      found: '0 critical, 0 warnings, 0 suggestions, 0 to verify',
      body: ['## Critical', '- [DWF-DET-001] `a.cs:1` — x', '## Suggestions', '- [DWF-DET-002] `a.cs:2` — y'].join('\n'),
    }),
  });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const failures = checkReportExampleCounts(dir).join('\n');
  assert.match(failures, /says 0 critical, 1 printed/);
  assert.match(failures, /says 0 suggestions, 1 printed/);
});

test('checkReportExampleCounts accepts the singular "1 suggestion" form and clean reports', (t) => {
  const dir = fixtureFiles({
    'review-thing/REFERENCE.md':
      report({ found: '0 critical, 0 warnings, 1 suggestion, 0 to verify', body: '## Suggestions\n- [DWF-DET-002] `a.cs:2` — y' }) +
      report({ found: '0 critical, 0 warnings, 0 suggestions, 0 to verify', body: 'No issues found.\n' }),
  });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  assert.deepEqual(checkReportExampleCounts(dir), []);
});

test('checkReportExampleCounts ignores skills that are not review skills', (t) => {
  const dir = fixtureFiles({
    'create-thing/REFERENCE.md': report({ found: '9 critical, 0 warnings, 0 suggestions, 0 to verify', body: '## Critical\n' }),
  });
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  assert.deepEqual(checkReportExampleCounts(dir), []);
});

test('checkReportExampleCounts ignores a missing skills folder', () => {
  assert.deepEqual(checkReportExampleCounts(join(tmpdir(), 'review-validation-no-such-dir')), []);
});
