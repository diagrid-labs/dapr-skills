import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkReviewLanguageCoverage, reviewRuleIdDrift } from '../lib/review-validation.mjs';

const REAL_SKILLS = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', 'skills');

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
  const only = (file, ...ids) => ids.map((id) => `${file} -> rule id ${id} appears in only one language`);
  assert.deepEqual(
    reviewRuleIdDrift(REAL_SKILLS).sort(),
    [
      ...only('review-activity-java.md', 'DWF-ACT-013', 'DWF-ACT-014', 'DWF-ACT-015'),
      ...only('review-determinism-java.md', 'DWF-DET-016', 'DWF-DET-017'),
      ...only('review-management-java.md', 'DWF-MGT-016', 'DWF-MGT-017'),
      ...only('review-pubsub-publishing-java.md', 'DPS-PUB-013', 'DPS-PUB-014'),
      ...only('review-pubsub-subscriptions-java.md', 'DPS-SUB-017', 'DPS-SUB-018', 'DPS-SUB-019', 'DPS-SUB-020'),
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
