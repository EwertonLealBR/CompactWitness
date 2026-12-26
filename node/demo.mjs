import { audit } from './audit.mjs';
import assert from 'node:assert/strict';

const marker = '[[locale=pt-BR]]';
const history = [
  {type: 'system', content: marker},
  {type: 'human', content: 'What is the shipping date?'},
  {type: 'ai', content: 'Old setting: ' + marker},
  {type: 'human', content: 'And the ETA?'},
];

const rules = [marker, {role: 'system', marker, match: 'exact'}];
const trim = (messages, limit) => messages.slice(-limit);
const result = await audit(history, [4, 3, 2], trim, rules);
assert.deepEqual(result.events, [{step: 2, rule: 2, state: 'lost'}]);
console.log(JSON.stringify(result));

const preserve = ([system, ...rest], limit) =>
  [system, ...rest.slice(rest.length - Math.min(limit - 1, rest.length))];
const fixed = await audit(history, [4, 3, 2], preserve, rules);
assert.equal(fixed.ok, true);
console.log(JSON.stringify(fixed));
