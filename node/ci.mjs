import {audit} from './audit.mjs';

// The caller assigns our result to process.exitCode. Never clear a failure.
function requireHealthyProcess() {
  if (process.exitCode !== undefined && process.exitCode !== 0) {
    throw new Error('Process already failed');
  }
}

// Entry point for a standalone CI process. Always await the returned promise.
// These limits count messages. Use audit() directly for other budget types.
export async function checkLimits(history, limits, compact, rules) {
  let report;
  try {
    requireHealthyProcess();
    if (!Array.isArray(limits)) throw new TypeError();
    const plan = Array.from(limits);
    if (!plan.every(n => Number.isSafeInteger(n) && n > 0)) throw new TypeError();
    report = await audit(history, plan, async (rows, limit) => {
      const next = await compact(rows, limit);
      requireHealthyProcess();
      if (!Array.isArray(next) || next.length > limit) throw new TypeError();
      return next;
    }, rules);
    requireHealthyProcess();
  } catch {
    // Application exceptions can embed messages, API responses or paths.
    console.error('CompactWitness: invalid input or compaction failed.');
    return 2;
  }
  process.stdout.write(JSON.stringify(report) + '\n');
  return report.ok ? 0 : 1;
}
