import {checkLimits} from './ci.mjs';

const marker = '[[locale=pt-BR]]';
const history = [
  {type: 'system', content: marker},
  {type: 'human', content: 'Shipping date?'},
  {type: 'ai', content: 'Old setting: ' + marker},
  {type: 'human', content: 'And the ETA?'},
];
const rules = [marker, {role: 'system', marker, match: 'exact'}];

// Replace this function with your own (sync or async) compactor.
function compact([system, ...rest], limit) {
  return [system, ...rest.slice(Math.max(0, rest.length - limit + 1))];
}

const args = process.argv.slice(2);
if (args.length > 1 || (args.length && args[0] !== '--discard-system')) {
  console.error('Usage: node check.mjs [--discard-system]');
  process.exitCode = 2;
} else {
  const trim = args.length ? (rows, n) => rows.slice(-n) : compact;
  process.exitCode = await checkLimits(history, [4, 3, 2], trim, rules);
}
