# CompactWitness · Guide

**Node CI** · [Use the standalone check](node/README.md#ci). The demo tests its own examples and exits zero on an expected loss.

[Português do Brasil](GUIDE.pt-BR.md)

## Choose one runtime

Run directly from the extracted folder. No installer, network or API key is needed for the examples below.

| Runtime | First check | Replay the same failing example |
|---|---|---|
| Python 3.10+ | `python carrycheck.py retained.json` | `python carrycheck.py shared.json` |
| Node 24 | `node node/demo.mjs` | `node node/shared.mjs` |

Both commands in the last column exit **1** by design. In [shared.json](shared.json) an assistant quotes a missing system instruction. Rule 2 detects the loss at step 1. Rule 1 loses the text at step 2. Both return at step 3. Earlier losses still count. Use the [Node guide](node/README.md) to test your own function.

A marker can survive even when a decision is reversed. Test the resulting action separately. Keep an independent baseline. Use well-formed Unicode, including in escaped JSON text. The examples use synthetic data.

## Python CLI

Find the first summary that dropped a literal marker, even if a later summary restores it. Python 3.10+, standard library only. Tested on Windows with Python 3.14.

Start with `python carrycheck.py retained.json` for a passing example. Use `python carrycheck.py --help` for CLI options.

Then run `python carrycheck.py demo.json`. The example intentionally exits 1. Rule 2 disappears at step 2 and returns at step 3. Run `python -B -m unittest -v` for the tests. Three optional tests use LangChain and four use Pydantic AI. Change to the `node` folder before following the separate Node guide.

## Test your compactor

1. Use a synthetic conversation. Add distinct markers such as `[[locale=pt-BR]]` to the facts you expect to survive.
2. Record the initial list of message texts and a new list after **each** compaction. Keep the lists in order in `snapshots`. In `rules`, put the exact markers to retain. See [demo.json](demo.json).
3. Run the command on the resulting UTF-8 file or pass JSON on stdin with `python carrycheck.py -`. Keep actual conversations out of version control.

Exit 0 means all markers persisted. Exit 1 means at least one disappeared. Exit 2 means invalid input, unreadable file or a marker missing from the baseline. JSON output gives 1-based rule positions and step numbers relative to baseline 0. No input text is printed. The file is loaded into memory.

Matching uses case-sensitive substrings inside individual messages. A quote or negation can still match. Paraphrases can fail. This checks text retention only, never compliance, permissions or semantic equivalence.

## Check a stream without saving the conversation

Pipe UTF-8 JSON Lines into `python carrycheck.py --jsonl -` or replace the dash with a file path. Start with one rules object. Follow with one array per line, including the baseline. Blank lines and incomplete JSON are invalid.

```jsonl
{"rules":["[[review]]"]}
["[[review]]"]
[]
["[[review]]"]
```

Checking just the first and last arrays passes. Checking all three exits 1 and reports the missing marker at step 1. Output is emitted only after EOF.

### Fail CI if a run ends early

Use `python carrycheck.py --jsonl --expect-steps 2 -` for the example above. Count transitions after the baseline, excluding the header and baseline. For JSON files, try `python carrycheck.py --expect-steps 3 demo.json`. In Python, pass `expected_steps=3` to `check`, `check_steps` or `check_lines`.

Set the positive count from the test plan, independently of the captured output. Missing or excess steps take precedence over marker failures. Expect exit 2, a diagnostic on stderr and no JSON report. Python callers can catch `StepMismatch` (a `ValueError`). Without a count, a clean cut between complete rows can look valid. Counts alone cannot detect a missing row replaced with a duplicate. Also check your producer's exit code.

Python callers can use `check_steps(rules, iterable_of_snapshots)` directly. Memory depends on the largest snapshots, the rules and the number of transitions. Run `python measure_memory.py` to compare Python allocations for stable synthetic histories.

## When a quote hides a loss

Run `python carrycheck.py quoted.json` to compare two rules on the same system message. Both initially see `Review only`. After it changes to `Obsolete: Review only`, the default substring rule still passes. Only the rule with `"match": "exact"` reports a loss, then recovery. The process exits 1.

Choose exact matching only for a message that must survive unchanged, including whitespace. It compares the entire decoded string in one message of the specified role. A new summary containing the same valid instruction plus other text will fail. An identical message can still be contradicted elsewhere. For markers embedded in summaries, keep the default `"contains"` mode.

Run `python carrycheck.py roles.json` without installing anything. In [roles.json](roles.json), rule 1 looks anywhere. Rule 2 requires the same marker in a system message. Only rule 2 reports a loss at step 1 and recovery at step 2. Exit 1 is expected.

Use `{"role":"system","marker":"[[locale=pt-BR]]"}` to scope a rule. With any scoped rule, every message must be an object with exactly `role` and `content` as nonblank strings. An empty list is allowed after the baseline. Role names are exact and case-sensitive. Use the same labels throughout, such as `human` for LangChain or `user` for your own export. No alias conversion is performed.

With `langchain-core==1.9.6` available, run `python langchain_example.py`. The example uses the real `trim_messages` function with message counts as the budget (4, 3, then 2). It never calls a model.

The assistant quotes the original instruction. Searching every role reports success even after the system message disappears. Use `audit(history, [marker], "system")` to check only system messages. Expect one loss at step 2 when `include_system=False` and no losses when it is true. The optional adapter accepts text messages only. A conflicting quote in the same role still needs human review.

## Tool pairs can survive while instructions disappear

Put a [toolturn-check checkout](https://github.com/EwertonLealBR/toolturn-check/tree/v0.6.1) on PYTHONPATH and run `python -B toolturn_example.py`. The example checks the full OpenAI-style call/result history before projecting only system and assistant text. The assistant repeats the system instruction. A plain substring search could therefore miss a loss.

Across all result orders for one to four calls and all suffix sizes, 251 of 284 synthetic cuts dropped the leading system instruction. That count follows from where we placed it. It is **not** a production loss rate. Keeping that message separately preserved it in every case. This control can exceed a strict message budget and does not ensure the remaining conversation is valid for an API. Another 119 controls deliberately removed a result to verify the pairing check.

## Detect a dropped snapshot replaced by a duplicate

Run `python carrycheck.py --jsonl --indexed --expect-steps 2 indexed.jsonl`. The [sample](indexed.jsonl) passes even though the messages repeat. Change step 1 to 0 and the command exits 2 without a report.

Assign each step **at capture time**, before transport. Keep the rules header. Each subsequent line must contain exactly `step` (a consecutive integer starting at zero) and `messages` (the snapshot array). In Python use `check_lines(stream, indexed=True, expected_steps=2)`. Set the expected count from the plan to catch a missing tail. Check the producer exit status separately. Renumbering on receipt hides gaps. This cannot detect incorrect contents carrying valid numbers.

## Pydantic AI

Optional example tested with Python 3.14 and pydantic-ai-slim 2.84.0 already installed. Run from the extracted folder. Both requests use a local FunctionModel with synthetic data. No provider is required.

```sh
python pydantic_example.py
python pydantic_example.py --system-prompt
```

The sample policy keeps only the last two messages. The first command keeps the marker in active instructions and exits 0. The second puts it in the initial system prompt, which falls outside the window. The previous assistant reply still quotes the marker, so rule 1 passes. Rule 2 requires the original role and reports a loss at step 1. The process exits 1.

To check your own policy, replace just last_two in [pydantic_example.py](pydantic_example.py). The example captures input at the local model boundary. It reads info.instructions once per request and ignores historical instructions. Only plain text parts are supported. The two modes are separate scenarios. Instructions and system prompts are not interchangeable in general. This does not check model decisions or provider serialization.

## Check a Python producer in CI

Use this optional wrapper when the program exporting your snapshots can fail after writing a complete stream. The stdin checker alone cannot see that exit status.

```sh
python check_producer.py 2 sample_producer.py
python check_producer.py 2 sample_producer.py --fail
```

The first command exits 0. The second emits identical input, then the producer exits 17. The wrapper exits 2 without printing a success report. A completed run with any lost marker exits 1, even after recovery.

Replace [sample_producer.py](sample_producer.py) with your **trusted** Python script. Set the step count from your test plan. Emit the rules and indexed rows on stdout as in [indexed.jsonl](indexed.jsonl). Extra arguments go directly to the script. It runs with your permissions, working directory and environment. Do not run unreviewed scripts or pass secrets as arguments. The wrapper discards child stderr, closes stdin and waits up to 60 seconds for the direct child. Run a single producer without descendants inheriting stdout. Set a job timeout too. For debugging, run the producer separately with synthetic data.

## Did the next call change?

Run `python check_actions.py 2 actions.json` from the extracted folder. The [synthetic trace](actions.json) returns 1. The system instruction survives every reduction, yet the preview requests English at step 1. The later recovery does not erase that mismatch. This example reads data only. It does not run a tool or a model.

To adapt it, choose one fixed probe and write the expected calls independently before testing. At the initial state and after each reduction, run the same probe against a copy with stub tools. Record the ordered calls before dispatch, using just name and decoded arguments. Use an empty list when no call is allowed. Keep the probe itself out of the saved conversation. Record messages before the probe, starting at step 0. The number on the command line is the planned number of reductions.

Exit 0 requires both checks to pass. Exit 1 means a missing marker or unexpected calls. Exit 2 means invalid input. The report omits text and arguments. The input file does not. Use synthetic data. A mismatch at step 0 means the baseline already disagrees. Do not attribute it to compaction. Object key order is ignored, list order matters, and 1, 1.0 and true differ after JSON decoding. This strict example cannot assess free-form meaning or prove why a decision changed.

The CLI reads decimal arguments without binary floating-point rounding. It treats 1.0 and 1e0 as equal, but distinguishes 1.0 from 1.0000000000000001 and negative decimal zero from positive zero. For Python callers, use json.loads with parse_float=Decimal and object_pairs_hook=unique from carrycheck. Digits discarded before capture cannot be recovered. Unsupported exponents return code 2.

## Try your own reducer without writing a trace

Run `python probe_example.py` for the synthetic conflict above (exit 1), then `python probe_example.py --fixed` for the same reductions with a preview that respects the system preference (exit 0). Neither command sends a request.

In [probe_example.py](probe_example.py), replace the two local functions. Call `observe(history, budgets, reduce, probe, rules, expected)` with a nonempty list of budgets. The synchronous reducer returns text messages for the next step. The synchronous probe gets a separate copy at baseline and after every step. Return ordered proposed calls only, never dispatch them. Supply the expected calls independently. A mismatch at index 0 predates reduction. Check `report["ok"]` in CI and let exceptions fail the test.

Use trusted, deterministic local functions and plain synthetic data. The probe runs once more than the number of budgets. A copy cannot prevent external side effects or stop callbacks from logging their input. This test does not assess live model behavior.

### Optional LangChain comparison

With langchain-core 1.9.6 available, run `python langchain_probe.py`. This [four-case demonstration](langchain_probe.py) prints JSON lines. It exits zero after printing all cases, including intentional failures. In CI import run and check the returned ok field. The real trim_messages counts messages here. The preview is a deterministic stub. Without system retention, the marker disappears at step 2 but a redundant user reminder masks the change until step 3. With retention and a stub that ignores the system, text passes but the preview changes at steps 2 and 3. Only retention plus a stub that honors the system passes both checks.
