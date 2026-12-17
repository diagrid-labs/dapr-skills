// Validation helpers for the review skills' report format. No dependencies; Node.js 22+.
//
// Every review skill emits a report whose `Found:` line must equal the findings
// printed beneath its section headings (see skills/dapr-shared/review-report-format.md).
// The example reports in the skill documentation are what a model patterns off, so an
// example whose counts drift teaches the error. This check keeps them honest.
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join, relative, sep } from 'node:path';

const FOUND = /^Found: (\d+) critical, (\d+) warnings?, (\d+) suggestions?, (\d+) to verify\s*$/gm;
const SECTION = /^#{2,3} (Critical|Warnings|Suggestions|Please verify)\s*$/;
const NEXT_STEPS = /^#{2,3} Next steps\s*$/m;
const FINDING = /^- \[[A-Z]{3}-[A-Z]+-\d+\]/;
const ANY_HEADING = /^#{1,6} /;

/** Markdown files that may contain example review reports. */
function reportDocs(skillsDir) {
  const files = [];
  for (const folder of readdirSync(skillsDir, { withFileTypes: true })) {
    if (!folder.isDirectory()) continue;
    const dir = join(skillsDir, folder.name);
    for (const entry of readdirSync(dir)) {
      if (!entry.endsWith('.md')) continue;
      if (folder.name.startsWith('review-') || entry.startsWith('review-')) files.push(join(dir, entry));
    }
  }
  return files.sort();
}

/**
 * Count the findings under each section of one example report. The report runs
 * from its `Found:` line to its `## Next steps`, which the format defines as the
 * last section — without that boundary the count bleeds into the next example.
 * Returns [critical, warnings, suggestions, toVerify].
 */
export function countFindings(blockText) {
  const end = NEXT_STEPS.exec(blockText);
  const block = end ? blockText.slice(0, end.index) : blockText;
  const counts = { Critical: 0, Warnings: 0, Suggestions: 0, 'Please verify': 0 };
  let section = null;
  for (const line of block.split(/\r?\n/)) {
    const heading = SECTION.exec(line);
    if (heading) {
      section = heading[1];
      continue;
    }
    if (ANY_HEADING.test(line)) {
      section = null;
      continue;
    }
    if (section && FINDING.test(line)) counts[section] += 1;
  }
  return [counts.Critical, counts.Warnings, counts.Suggestions, counts['Please verify']];
}

/**
 * Check — every example report in the review skills' documentation has a `Found:`
 * line that matches the findings printed beneath its headings.
 * Returns an array of failure strings.
 */
export function checkReportExampleCounts(skillsDir) {
  if (!existsSync(skillsDir)) return [];
  const failures = [];
  const labels = ['critical', 'warnings', 'suggestions', 'to verify'];
  for (const file of reportDocs(skillsDir)) {
    const text = readFileSync(file, 'utf8');
    const where = relative(skillsDir, file).split(sep).join('/');
    FOUND.lastIndex = 0;
    let match;
    while ((match = FOUND.exec(text)) !== null) {
      const line = text.slice(0, match.index).split(/\r?\n/).length;
      const claimed = match.slice(1, 5).map(Number);
      const actual = countFindings(text.slice(match.index + match[0].length));
      for (let i = 0; i < 4; i += 1) {
        if (claimed[i] !== actual[i]) {
          failures.push(`${where}:${line} -> says ${claimed[i]} ${labels[i]}, ${actual[i]} printed`);
        }
      }
    }
  }
  return failures;
}

// Languages a review skill's description may name, with the suffix of the rule
// file that covers each. `\b` after "Java" keeps "JavaScript" from matching it;
// the lookbehind before ".NET" stops a word character or dot glued to the front.
const LANGUAGES = [
  { label: '.NET', suffix: 'dotnet', pattern: /(?<![\w.])\.NET\b/ },
  { label: 'Python', suffix: 'python', pattern: /\bPython\b/ },
  { label: 'Java', suffix: 'java', pattern: /\bJava\b/ },
  { label: 'TypeScript', suffix: 'typescript', pattern: /\bTypeScript\b/ },
];
const SUFFIXES = LANGUAGES.map((l) => l.suffix).join('|');
const RULE_LINK = new RegExp(`\\]\\([^)\\s]*?(review-[\\w-]+?)-(${SUFFIXES})\\.md\\)`, 'g');
const RULE_ID = /^\|\s*([A-Z]{3}-[A-Z]+-\d+)\s*\|/gm;

function descriptionOf(text) {
  const match = /^description:[ \t]*([\s\S]*?)(?=^[A-Za-z_-]+:|^---\s*$)/m.exec(text);
  return match ? match[1] : '';
}

function rulesSectionOf(text) {
  const match = /^## Rules\s*$([\s\S]*?)(?=^## |(?![\s\S]))/m.exec(text);
  return match ? match[1] : '';
}

/** Review skill folders as { name, text }, sorted. */
function reviewSkills(skillsDir) {
  if (!existsSync(skillsDir)) return [];
  const skills = [];
  for (const folder of readdirSync(skillsDir, { withFileTypes: true })) {
    if (!folder.isDirectory() || !folder.name.startsWith('review-')) continue;
    const file = join(skillsDir, folder.name, 'SKILL.md');
    if (existsSync(file)) skills.push({ name: folder.name, text: readFileSync(file, 'utf8') });
  }
  return skills.sort((a, b) => a.name.localeCompare(b.name));
}

/**
 * Check — a language named in a review skill's description has a rule file linked
 * from its `## Rules` section, and a linked rule file's language is named in the
 * description. Returns an array of failure strings.
 */
export function checkReviewLanguageCoverage(skillsDir) {
  const failures = [];
  for (const { name, text } of reviewSkills(skillsDir)) {
    const description = descriptionOf(text);
    const named = LANGUAGES.filter((l) => l.pattern.test(description));
    const linked = new Map(); // suffix -> first linked file name
    RULE_LINK.lastIndex = 0;
    for (const m of rulesSectionOf(text).matchAll(RULE_LINK)) {
      if (!linked.has(m[2])) linked.set(m[2], `${m[1]}-${m[2]}.md`);
    }
    if (named.length === 0 && linked.size === 0) continue;
    for (const lang of named) {
      if (!linked.has(lang.suffix)) {
        failures.push(`${name}/SKILL.md -> description names ${lang.label} but no ${name}-${lang.suffix}.md is linked`);
      }
    }
    for (const [suffix, file] of linked) {
      const lang = LANGUAGES.find((l) => l.suffix === suffix);
      if (!named.includes(lang)) {
        failures.push(`${name}/SKILL.md -> links ${file} but the description does not name ${lang.label}`);
      }
    }
  }
  return failures;
}

// Topics whose languages share one rule-id space. The agent topics number their
// rules independently per language, so id drift between them means nothing.
const SHARED_ID_TOPICS = new Set([
  'review-activity',
  'review-determinism',
  'review-management',
  'review-pubsub-publishing',
  'review-pubsub-subscriptions',
]);

/**
 * Advisory — rule ids that appear in only one language of a topic. A language
 * file that names an id under a `## Not applicable` heading is not counted as
 * drifting from it. Only topics in SHARED_ID_TOPICS are compared. Returns an array of messages; never a build failure.
 */
export function reviewRuleIdDrift(skillsDir) {
  const topics = new Map(); // topic -> [{ file, ids, notApplicable }]
  const seen = new Set();
  for (const { text } of reviewSkills(skillsDir)) {
    for (const m of rulesSectionOf(text).matchAll(RULE_LINK)) {
      const file = `${m[1]}-${m[2]}.md`;
      if (seen.has(file)) continue;
      seen.add(file);
      const path = join(skillsDir, 'dapr-shared', file);
      if (!existsSync(path)) continue;
      const body = readFileSync(path, 'utf8');
      const ids = new Set([...body.matchAll(RULE_ID)].map((x) => x[1]));
      const na = /^## Not applicable\s*$([\s\S]*?)(?=^## |(?![\s\S]))/m.exec(body);
      const notApplicable = new Set(na ? na[1].match(/[A-Z]{3}-[A-Z]+-\d+/g) ?? [] : []);
      if (!topics.has(m[1])) topics.set(m[1], []);
      topics.get(m[1]).push({ file, ids, notApplicable });
    }
  }
  const messages = [];
  for (const [topic, files] of [...topics].sort()) {
    if (!SHARED_ID_TOPICS.has(topic)) continue;
    if (files.length < 2) continue;
    for (const entry of files) {
      for (const id of [...entry.ids].sort()) {
        const others = files.filter((f) => f !== entry);
        const elsewhere = others.some((f) => f.ids.has(id) || f.notApplicable.has(id));
        if (!elsewhere) messages.push(`${entry.file} -> rule id ${id} appears in only one language`);
      }
    }
  }
  return messages;
}
