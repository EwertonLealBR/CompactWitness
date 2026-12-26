# CompactWitness for Node

[Português](README.pt-BR.md)

Does your summarizer preserve a system instruction, or just a quote of it? Run `node demo.mjs` on Node 24. No setup, Python, network, API key or model required. Run `node --test audit.test.mjs` for regression tests.

The first run keeps only the last 4, 3 and 2 messages. At step 2 the assistant still quotes the marker, so the global rule passes. Only rule 2 catches the missing system message. The second run reserves a slot for that message. Both demonstrations exit 0 if their assertions pass.

## Bring your own compactor

Copy audit.mjs into your test folder. Use synthetic data. Pass your function instead of the slice in demo.mjs. It receives the current array and one budget at a time and returns a message array or a promise of one. Choose your own budget units. If your compactor mutates its input, supply a fresh history.

```js
import assert from 'node:assert/strict';
import { audit } from './audit.mjs';

const marker = '[[language=pt]]';
const history = [{type: 'system', content: marker}, {type: 'human', content: 'Hi'}];
const report = await audit(history, [2, 1], (rows, n) => rows.slice(0, n),
  [{role: 'system', marker, match: 'exact'}]);
assert.equal(report.ok, true, JSON.stringify(report.events));
```

Each message needs nonblank text in type and content. Blocks and empty tool placeholders are rejected. A plain string rule searches all roles. A rule object requires role and marker, with optional match set to contains (default) or exact (whole message). Matching is literal and case-sensitive. No normalization or role mapping. The baseline must satisfy every rule before the first trim. Duplicate rules, invalid data and callback errors reject the promise. Application errors may contain sensitive data.

Events use one-based budget and rule numbers. A restoration does not erase an earlier loss. A passing result cannot establish semantic equivalence or detect contradictory messages. This adapter checks live callbacks, not JSONL sequence numbers. No child process or transcript file. Reports include only counts, status and transitions.

Optional example with @langchain/core 1.5.1 already available in your project: run `node langchain.mjs`. It counts messages, not tokens. The result demonstrates the effect of includeSystem.

## CI

From the extracted root, run `node node/check.mjs` (exit 0). Run `node node/check.mjs --discard-system` once as a negative control (exit 1). Neither command exercises your application until you replace the sample.

Copy check.mjs, ci.mjs and audit.mjs together. Replace compact in check.mjs with your own function. Supply a fresh synthetic history, rules and positive integer message limits. Each step receives the previous result. Keep the top-level await and process.exitCode assignment in a dedicated process. In CI run only your adapted check without the negative-control flag. Do not pipe the command through a step that discards its exit code.

- 0 means every marker survived within the message limits.
- 1 means a marker was lost, even if it returned later.
- 2 means invalid inputs, a compactor exception, too many messages or a nonzero process exit code detected before or during the check. There is no JSON report in this case.

Await all work inside the compactor. A callback that exits the process directly can skip the check entirely. A failure scheduled after the callback returns may arrive too late for the report.

The helper omits exception details. It cannot silence logs emitted by your code. Set a job timeout for a stalled callback. Treat any other exit or missing report as an incomplete run. Limits count messages, not tokens. Use the lower-level audit function for other units. A passing report does not prove a summary is accurate.

Run `node --test node/ci.test.mjs node/audit.test.mjs` to verify the examples.
