import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  BOOSTERS,
  countBoosters,
  boosterCounts,
  boosterTotal,
  checkBoosterCount,
  TARGET_BOOSTERS_PER_FILE,
  TARGET_BOOSTERS_TOTAL,
} from '../lib/booster-validation.mjs';

const REAL_SKILLS = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', 'skills');

function fixture(files) {
  const dir = mkdtempSync(join(tmpdir(), 'booster-validation-'));
  for (const [rel, content] of Object.entries(files)) {
    const abs = join(dir, rel);
    mkdirSync(dirname(abs), { recursive: true });
    writeFileSync(abs, content);
  }
  return dir;
}

test('counts every booster in the list', () => {
  for (const booster of BOOSTERS) {
    assert.equal(countBoosters(`You ${booster} do the thing.`), 1, booster);
  }
});

test('counts each occurrence, not each distinct word', () => {
  assert.equal(countBoosters('MUST and MUST and IMPORTANT'), 3);
});

test('ignores boosters that are not upper case', () => {
  assert.equal(countBoosters('You must do this. It is important. Never do that.'), 0);
  assert.equal(countBoosters('Must Always Do Not'), 0);
});

test('requires whole words', () => {
  assert.equal(countBoosters('MUSTARD and ALWAYSON and CRITICALLY'), 0);
  assert.equal(countBoosters('UNIMPORTANT'), 0);
});

test('counts DO NOT once, not as two boosters', () => {
  assert.equal(countBoosters('DO NOT do that.'), 1);
});

test('counts MUST NOT once, as the MUST it contains', () => {
  assert.equal(countBoosters('It MUST NOT be null.'), 1);
});

test('ignores boosters inside fenced code blocks', () => {
  const text = ['Prose MUST count.', '', '```csharp', '// MUST not count', 'const ALWAYS = 1;', '```', '', 'IMPORTANT: this counts.'].join('\n');
  assert.equal(countBoosters(text), 2);
});

test('an unclosed fence swallows the rest of the file', () => {
  assert.equal(countBoosters(['MUST', '```', 'MUST', 'MUST'].join('\n')), 1);
});

test('counts boosters in inline code, which is prose formatting and not generated code', () => {
  assert.equal(countBoosters('The `MUST` keyword applies.'), 1);
});

test('boosterCounts reports files with boosters, highest first, repo-relative', () => {
  const dir = fixture({
    'a/SKILL.md': 'MUST MUST MUST',
    'b/SKILL.md': 'IMPORTANT',
    'c/SKILL.md': 'nothing here',
    'b/nested/REFERENCE.md': 'MUST CRITICAL',
  });
  assert.deepEqual(boosterCounts(dir), [
    ['a/SKILL.md', 3],
    ['b/nested/REFERENCE.md', 2],
    ['b/SKILL.md', 1],
  ]);
});

test('boosterCounts walks nested folders and skips non-markdown files', () => {
  const dir = fixture({
    'a/SKILL.md': 'MUST',
    'a/template.cs': 'MUST MUST MUST',
    'a/deep/deeper/notes.md': 'CRITICAL',
  });
  // Ties sort by path with localeCompare, which orders by letter rather than
  // by case, so the nested file comes before the capitalised SKILL.md.
  assert.deepEqual(boosterCounts(dir), [
    ['a/deep/deeper/notes.md', 1],
    ['a/SKILL.md', 1],
  ]);
});

test('boosterTotal sums every file', () => {
  const dir = fixture({ 'a/SKILL.md': 'MUST MUST', 'b/SKILL.md': 'IMPORTANT' });
  assert.equal(boosterTotal(dir), 3);
});

test('checkBoosterCount names only the files over the target, with their counts', () => {
  const dir = fixture({ 'a/SKILL.md': 'MUST MUST MUST', 'b/SKILL.md': 'MUST MUST' });
  assert.deepEqual(checkBoosterCount(dir, { maxEach: 2 }), ['a/SKILL.md -> 3 emphasis boosters, over 2']);
});

test('checkBoosterCount is empty when every file is at or under the target', () => {
  const dir = fixture({ 'a/SKILL.md': 'MUST MUST', 'b/SKILL.md': 'MUST' });
  assert.deepEqual(checkBoosterCount(dir, { maxEach: 2 }), []);
});

test('checkBoosterCount defaults to the per-file target', () => {
  const over = 'MUST '.repeat(TARGET_BOOSTERS_PER_FILE + 1);
  const at = 'MUST '.repeat(TARGET_BOOSTERS_PER_FILE);
  const dir = fixture({ 'over/SKILL.md': over, 'at/SKILL.md': at });
  assert.deepEqual(checkBoosterCount(dir), [
    `over/SKILL.md -> ${TARGET_BOOSTERS_PER_FILE + 1} emphasis boosters, over ${TARGET_BOOSTERS_PER_FILE}`,
  ]);
});

test('the repository total stays under its target', () => {
  const total = boosterTotal(REAL_SKILLS);
  assert.ok(
    total <= TARGET_BOOSTERS_TOTAL,
    `skills/ holds ${total} emphasis boosters, over the target of ${TARGET_BOOSTERS_TOTAL}; lower the count or raise the target with a reason`,
  );
});

test('the total target keeps its ratchet: no more than 20 above today', () => {
  const total = boosterTotal(REAL_SKILLS);
  assert.ok(
    TARGET_BOOSTERS_TOTAL - total <= 20,
    `the target is ${TARGET_BOOSTERS_TOTAL - total} above the real total of ${total}; lower TARGET_BOOSTERS_TOTAL`,
  );
});
