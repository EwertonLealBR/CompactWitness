// Use Python's str.strip whitespace set, including U+001C..1F, excluding BOM.
const blank = /^[\p{White_Space}\u001c-\u001f]*$/u;
const padded = /^[\p{White_Space}\u001c-\u001f]|[\p{White_Space}\u001c-\u001f]$/u;
const text = s => typeof s === 'string' && !blank.test(s) && s.isWellFormed();
const roleName = s => text(s) && !padded.test(s);

export function project(messages) {
  if (!Array.isArray(messages)) throw new TypeError('Expected a message array');
  return Array.from(messages, message => {
    const role = message?.type;
    const content = message?.content;
    if (!roleName(role) || !text(content)) {
      throw new TypeError('Expected text messages with a type and nonblank content');
    }
    return {role, content};
  });
}

function parseRule(value) {
  if (text(value)) return {role: null, marker: value, match: 'contains'};
  if (value && typeof value === 'object' && !Array.isArray(value) &&
      Object.hasOwn(value, 'marker') && Object.hasOwn(value, 'role') &&
      Reflect.ownKeys(value).every(k => ['marker','role','match'].includes(k))) {
    const {role, marker} = value;
    const match = Object.hasOwn(value, 'match') ? value.match : 'contains';
    if (roleName(role) && text(marker) && ['exact','contains'].includes(match)) {
      return {role, marker, match};
    }
  }
  throw new TypeError('Invalid marker rule');
}

// Evaluate before each trim so in-place edits cannot change earlier observations.
export async function audit(messages, budgets, trim, rules) {
  if (!Array.isArray(budgets) || !budgets.length || typeof trim !== 'function' ||
      !Array.isArray(rules) || !rules.length) {
    throw new TypeError('Expected budgets, a trim function and rules');
  }
  const steps = Array.from(budgets);
  const checks = Array.from(rules, parseRule);
  if (new Set(checks.map(r => JSON.stringify(r))).size !== checks.length) {
    throw new TypeError('Duplicate marker rules');
  }
  const events = [];
  const present = checks.map(() => true);
  function observe(step) {
    const snapshot = project(messages);
    checks.forEach(({role, marker, match}, i) => {
      const found = snapshot.some(row =>
        (role === null || row.role === role) &&
        (match === 'exact' ? row.content === marker : row.content.includes(marker)));
      if (!step && !found) throw new TypeError('Marker missing from baseline');
      if (found !== present[i]) {
        events.push({step, rule: i+1, state: found ? 'restored' : 'lost'});
        present[i] = found;
      }
    });
  }
  observe(0);
  for (const [i, budget] of steps.entries()) {
    messages = await trim(messages, budget);
    observe(i+1);
  }
  return {ok: !events.length, steps: steps.length, rules: checks.length, events};
}
