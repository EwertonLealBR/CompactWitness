# CompactWitness

[Português do Brasil](README.pt-BR.md)

**Did your agent keep the instruction, or just a quote of it?** Check what disappears when a conversation gets shorter. Find the first step that lost a marker and see whether it ever came back.

## Try it offline

Pick one row and run the commands separately from the project root. No packages, model or API key required.

| Runtime | Passing control · exit 0 | Lost instruction · exit 1 |
| --- | --- | --- |
| Python 3.10+ | `python carrycheck.py retained.json` | `python carrycheck.py shared.json` |
| Node 24 | `node node/check.mjs` | `node node/shared.mjs` |

Both commands on the right read [the same conversation](shared.json). One rule looks for the text anywhere. The other requires the original system message.

| Step | What remains | Text anywhere | System rule |
| --- | --- | --- | --- |
| 0 | Original instruction | Present | Present |
| 1 | Assistant quotes the instruction | Present | **Lost** |
| 2 | Empty history | **Lost** | Missing |
| 3 | System message returns | Restored | Restored |

The report lists transitions. A later recovery cannot undo a loss. Exit 1 in this example is intentional. Exit 2 from the Python checker means the input or command needs attention.

## Test your own code

- **Saved snapshots or JSON Lines** · [Python guide](GUIDE.md). Set an independent step count so a truncated run cannot pass.
- **In-memory reducer** · [Node guide](node/README.md#ci). Use the CI entry point. The demo only checks its own expectations.
- **A decision changed even though the text survived** · Run `python probe_example.py` and then `python probe_example.py --fixed`. The [local preview](probe_example.py) switches language at step 1 in the first run. No tool is dispatched.

Use synthetic inputs. Reports omit the conversation, but your files and callbacks can expose it. Literal checks cannot tell whether a paraphrase preserved meaning or whether a real model will follow an instruction.

[Tests and contributions](CONTRIBUTING.md) · [MIT license](LICENSE)
