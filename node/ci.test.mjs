import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

function run(status, ...args) {
  const result = spawnSync(process.execPath, args, {
    cwd: fileURLToPath(new URL('.', import.meta.url)),
    encoding: 'utf8', timeout: 10000
  });
  assert.ifError(result.error);
  assert.equal(result.status, status, result.stderr);
  assert.doesNotMatch(result.stdout + result.stderr, /SECRET_TEST|locale=|Shipping date/);
  if (status === 2) {
    assert.equal(result.stdout, '');
    assert.match(result.stderr, /^(Usage: |CompactWitness: )/);
    return;
  }
  assert.equal(result.stderr, '');
  return JSON.parse(result.stdout);
}

test('the entry point fails on a role loss even if a quote survives', () => {
  assert.deepEqual(run(0, 'check.mjs'), {ok:true, steps:3, rules:2, events:[]});
  assert.deepEqual(run(1, 'check.mjs', '--discard-system'), {
    ok:false, steps:3, rules:2, events:[{step:2, rule:2, state:'lost'}]
  });
  run(2, 'check.mjs', '--SECRET_TEST');
});

function exercise(status, plan, fn) {
  return run(status, '--input-type=module', '-e', `
    import {checkLimits} from './ci.mjs';
    const m = 'SECRET_TEST';
    const start = [{type:'system',content:m}];
    process.exitCode = await checkLimits(start, ${plan}, ${fn}, [m]);
  `);
}

test('do not leak thrown values or count an invalid application response as a loss', () => {
  for (const fn of ['() => {throw new Error(m)}','async () => {throw m}', 'async () => [{}]'])
    exercise(2, '[1]', fn);
});

test('empty, sparse or invalid plans cannot pass silently', () => {
  for (const plan of ['[]','[1,,2]','[0]','[1.5]','[Infinity]','["2"]'])
    exercise(2, plan, 'rows => rows');
});

test('a recovered loss still exits one', () => {
  assert.deepEqual(exercise(1, '[1,2]', 'async (_, n) => n === 1 ? [] : start'), {
    ok:false, steps:2, rules:1,
    events:[{step:1,rule:1,state:'lost'},{step:2,rule:1,state:'restored'}]
  });
});

test('a no-op over the limit cannot look like successful retention', () => {
  exercise(2, '[1]', 'rows => [...rows, ...rows]');
});

test('a compactor setting exitCode cannot turn a failed run green', () => {
  exercise(2, '[1,1]', 'async rows => {process.exitCode = 1; return rows}');
});

test('an existing failure stops the check before the compactor runs', () => {
  run(2, '--input-type=module', '-e', `
    import {checkLimits} from './ci.mjs';
    process.exitCode = 7;
    process.exitCode = await checkLimits([{type:'system',content:'x'}], [1],
      rows => {console.log('unexpected call'); return rows}, ['x']);
  `);
});

test('explicit zero is a valid process status', () => {
  assert.deepEqual(exercise(0, '[1]', 'rows => {process.exitCode = 0; return rows}'),
    {ok:true, steps:1, rules:1, events:[]});
});
