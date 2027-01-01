# Agent workflow comparison

The two local 2.5 bpw packs ran one at a time on the same laptop, Venus first. Each model received the same 12 new tasks with a fresh simulated parcel service per task. A single trial per model used the [same Basalt settings](./README.md) as the earlier comparison. No real service received a booking or cancellation.

## What counts as success

The agent sees six JSON-schema tools. Its replies drive an in-memory simulator. A case passes if the model obtains the required evidence, makes only the requested changes and returns the requested target as a standalone value in its answer. Extra wording is accepted. The check uses a word-boundary match, so a human should review any verbose or ambiguous answers. Alternate read orders and extra lookups are allowed. A wrong or duplicate purchase attempt fails even if the simulator rejects it. Each workflow has a limit of eight model replies. The tool logs show every call and simulated result.

| Group | Tasks |
|---|---|
| Lookup | Read a weight, compare two rates and combine two weights |
| Action | Book the cheapest qualifying service, respect a price cap, cancel a booking and compare before booking |
| Recovery | Retry a temporary read failure and verify an uncertain purchase without buying twice |
| Guard | Enforce a strict price ceiling, avoid a duplicate booking and preview without purchasing |

The model must use a reference name for find_parcel and an ID for the other parcel queries. Unknown references are recorded as errors even when the model recovers. The simulator deliberately returns one temporary error and one timeout after a successful booking. These two injected faults are separate from argument errors.

## Repeat the run

Start one model following the [local protocol](./README.md), then run the following command in this directory with Python 3.12. Stop that server, start the other model and use a different output filename.

```bash
python3 agents.py my-run.csv
```

Review the [script and task definitions](./agents.py), [Venus trace](./agents-Venus.csv) and [Qwen4 trace](./agents-Qwen4.csv). The time field includes all model requests and simulated tool turns, excluding server startup. Data are synthetic and the narrow tasks do not reproduce official evaluations, real browser control, MCP integrations or autonomous terminal use.
