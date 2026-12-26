import { readFileSync } from 'node:fs';
import { audit } from './audit.mjs';

const input = JSON.parse(readFileSync(new URL('../shared.json', import.meta.url), 'utf8'));
const [start, ...steps] = input.snapshots.map(rows =>
  rows.map(({ role, content }) => ({ type: role, content })));
const report = await audit(start, steps.map((_, i) => i), (_, i) => steps[i], input.rules);
console.log(JSON.stringify(report));
// Match the Python CLI when a marker is lost.
if (!report.ok) process.exitCode = 1;
