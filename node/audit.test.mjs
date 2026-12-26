import {test} from 'node:test';
import assert from 'node:assert/strict';
import {audit, project} from './audit.mjs';

const marker = 'privado ç🙂\nsegunda linha';
const rules = [{role:'system', marker, match:'exact'}];
const baseline = () => [{type:'system', content:marker, metadata:'not projected'}];

test('capture a loss and recovery even with the same mutable array and object', async () => {
  const result = await audit(baseline(), [1,2,3], async (history, step) => {
    history[0].content = step < 3 ? 'obsolete ' + marker : marker;
    return history;
  }, rules);
  assert.deepEqual(result, {ok:false, steps:3, rules:1, events:[
    {step:1, rule:1, state:'lost'}, {step:3, rule:1, state:'restored'}]});
  assert.ok(!JSON.stringify(result).includes('privado'));
});

test('same text with a different type only satisfies the unscoped rule', async () => {
  const result = await audit(baseline(), [1], () => [{type:'ai',content:marker}], [marker,...rules]);
  assert.deepEqual(result.events, [{step:1, rule:2, state:'lost'}]);
});

test('preserve utf8 and newlines and omit metadata', async () => {
  assert.deepEqual(project(baseline()), [{role:'system',content:marker}]);
  assert.deepEqual(await audit(baseline(), [1], x=>x, rules),
    {ok:true, steps:1, rules:1, events:[]});
});

test('empty history after trimming reports loss, absent baseline fails closed', async () => {
  assert.equal((await audit(baseline(), [1], ()=>[], rules)).ok, false);
  await assert.rejects(audit([], [1], ()=>[], rules), e =>
    e.message.includes('baseline') && !e.message.includes('privado'));
});

test('do not quietly drop malformed entries or stringify content blocks', async () => {
  for (const input of [null, [null], Array(1), [{type:'ai',content:[]}],
    [{type:'human',content:' '}], [{content:marker}]]) {
    assert.throws(()=>project(input), TypeError);
  }
  await assert.rejects(audit(baseline(), [], x=>x, rules), TypeError);
});

test('reject invalid rules and missing baseline before running the callback', async () => {
  let calls = 0;
  const duplicate = {marker, role:'system'};
  for (const invalid of [[marker, marker], [duplicate, {...duplicate,match:'contains'}],
    [null], [{...duplicate,match:undefined}], [Object.create(duplicate)],
    [{...duplicate,typo:1}], [{role:'system ',marker}], ['absent'], Array(1),
    ['\u0085'], ['\u001f'], ['\ud800']]) {
    await assert.rejects(audit(baseline(), [1], () => {calls++;return [];}, invalid),
      e => e instanceof TypeError && !e.message.includes('privado'));
  }
  assert.equal(calls, 0);
});

test('freeze the plan before mutable application code gets control', async () => {
  const plan = [2, 1];
  const local = [{...rules[0]}];
  const result = await audit(baseline(), plan, (_,budget) => {
    plan.pop();
    local[0].marker = 'changed';
    return budget === 1 ? baseline() : [];
  }, local);
  assert.deepEqual(result.events, [
    {step:1, rule:1, state:'lost'}, {step:2, rule:1, state:'restored'}]);
  assert.equal(result.ok, false);
});

test('a rejected trim is not a clean result or a false loss', async () => {
  const failure = new Error('synthetic failure');
  await assert.rejects(audit(baseline(), [1], async () => {throw failure;}, rules),
    err => err === failure);
  await assert.rejects(audit(baseline(), [1,2], (_,n) => n === 1 ? [] : null, rules), TypeError);
});

test('large histories work without serializing a child process payload', async () => {
  const large = [{type:'system',content:'x'.repeat(2**20) + marker}];
  const result = await audit(large, [1], x => x, [marker]);
  assert.equal(result.ok, true);
  assert.ok(JSON.stringify(result).length < 100);
});
