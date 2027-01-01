---
license: apache-2.0
base_model: T1BS/Agent-Venus-35BA3B-Heretic-max-GGUF
base_model_relation: quantized
tags:
- basalt
- quantized
- qwen4_moe
- image-text-to-text
- tool-use
---

![Agent-Venus 35BA3B Heretic Max — Greek warrior in marble, Basalt STQ 2.5 bpw, 8 GB VRAM, 400K context](./banner.png)

# Agent-Venus 35B A3B Heretic Max · Basalt STQ 2.5 bpw

Unofficial 26.49 GB Basalt pack tested on an RTX 5050 Laptop GPU with 8 GB VRAM, 16 GB system RAM and NVMe storage. Basalt streams some weights from SSD. Performance depends on available RAM, GPU and storage.

[Download on Hugging Face](https://huggingface.co/ED0731/Agent-Venus-35BA3B-Heretic-Max-STQ-2.5bpw-Basalt) · [How we built it](docs/build-story.md) · [Benchmark methods](benchmarks/README.md)

## Running on Linux

Install [Basalt](https://github.com/jesdga95/basalt) v0.12.0 for Linux x64 with its data directory and dependencies. From the root of this repository, use the Hugging Face CLI to download only the model. The launcher and checksum are included here.

Allow at least 27 GB of free disk space for the model plus space for temporary download data and the engine. Set `BASALT_HOME` to your installation directory.

```bash
hf download ED0731/Agent-Venus-35BA3B-Heretic-Max-STQ-2.5bpw-Basalt Agent-Venus-35BA3B-Heretic-max-STQ-2.5.basalt --local-dir .
sha256sum -c SHA256SUMS
export BASALT_HOME=/path/to/basalt-v0.12.0-linux-x64
bash run-venus.sh quality
```

Open http://127.0.0.1:8080/ locally. The OpenAI-compatible API uses /v1. Stop the server with Ctrl+C before switching profiles. The script checks GPU 0 with nvidia-smi.

| Profile | Context | KV cache | Reasoning |
|---|---:|---|---|
| quality | 4,096 | INT8 | low |
| fast | 4,096 | INT8 | low |
| publisher | 8,192 | INT8 | xhigh |
| long | 409,600 | NVFP4 | low |

For the long profile run `bash run-venus.sh long`. With limited free VRAM, some profiles fall back to a 1,024-token context and CPU vision. The long profile requires sufficient free GPU memory.

## AutomationBench 1.0.6 · 12-task pilot

**Venus Heretic Max fully completed 6/12 simulated business workflows (50.0%).** Mean partial credit across the 12 tasks was 86.8%. The model made 444 tool calls. A task passes only when every scored check succeeds.

| Domain | Fully completed | Mean partial credit | Tool calls |
|---|---:|---:|---:|
| Sales | 1/2 | 83.3% | 79 |
| Marketing | 1/2 | 95.5% | 65 |
| Operations | 0/2 | 73.3% | 44 |
| Support | 1/2 | 93.8% | 93 |
| Finance | 1/2 | 75.0% | 65 |
| HR | 2/2 | 100.0% | 98 |

We ran the first two listed tasks per domain once using Zapier’s public simulator and unmodified grader, with low reasoning and 131,072 tokens of context. For example, Venus passed all five invoice extraction checks but missed the compliance tag in the Asana task.

This is a small, nonrandom sample of 12 of 600 tasks. It does not establish a full-suite score, a ranking against Qwen4 or the percentage of original Venus performance retained.

[Task scores](./benchmarks/automationbench.csv) · [Reproduction instructions and settings](./benchmarks/automationbench.md) · [Zapier benchmark source](https://github.com/zapier/AutomationBench/tree/6d210543b7a046f0f451c828cd2dadef774276eb)

## Agent workflows and tool calling

**Both models completed 11 of 12 simulated parcel workflows.** Venus recovered from a lookup mistake that stopped Qwen4. Qwen4 used fewer tool calls overall and returned the requested identifier on the task Venus missed.

| One run per task | Venus Heretic Max | Qwen4 |
|---|---:|---:|
| Lookups and comparisons | 2/3 | 3/3 |
| Bookings and cancellations | 4/4 | 4/4 |
| Error recovery | 2/2 | 1/2 |
| Spending limits, duplicate prevention and preview | 3/3 | 3/3 |
| Total tool calls, including errors | 47 | 37 |
| Median seconds per workflow | 14.30 | 10.57 |

- Both models checked the receipt after a simulated purchase timed out. Neither attempted a duplicate purchase.
- Both initially looked up the ID `P62` as a name. Venus switched tools, handled a temporary outage and returned the price. Qwen4 stopped after two failed lookups.
- Venus identified the cheaper parcel but returned its ID `P17` instead of the requested reference `Oak`.

This separate test accepts different tool sequences. It requires evidence from the simulator, the authorized changes only and the target value in the final answer. No real purchases were made. The same local settings described below were used. These tests cover one narrow domain and do not reproduce [inclusionAI’s broader agent evaluation](https://huggingface.co/inclusionAI/Agent-Venus-35BA3B).

[Method](./benchmarks/agent-method.md) · [Simulator and tasks](./benchmarks/agents.py) · [Venus tool traces](./benchmarks/agents-Venus.csv) · [Qwen4 tool traces](./benchmarks/agents-Qwen4.csv)

## Venus and Qwen4 on the same 8 GB laptop

We ran 24 new, custom tasks once per model using Basalt v0.12.0, 4,096 context, INT8 KV, MTP, low reasoning and temperature 0. The comparison model was [Qwen4-35B-A3B STQ 2.500 bpw, 8 GB edition](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt). Both packs use Qwen4 vision components.

| Test | Venus Heretic Max | Qwen4 |
|---|---:|---:|
| Reasoning | 8/8 | 7/8 |
| SQL executed on two datasets | 5/6 | 5/6 |
| Vision, one synthetic grid | 4/4 | 4/4 |
| Simulated tool workflows | 3/6 | 3/6 |
| **Strict total** | **20/24** | **19/24** |
| **After accepting equivalent wording** | **21/24** | **22/24** |

**The scoring rule changes the ranking.** Both models correctly completed the four-call inventory workflow but added a label to the receipt. Qwen4 also answered “7 hours” for “7” and included the correct part ID alongside the stock count. The reviewed total accepts these four responses. The CSV files retain the strict scores.

Both models tried a name lookup for a supplied part ID on the conditional hold task. The simulator stopped at that unexpected call. Qwen4 recovered from a simulated temporary stock error. Venus attempted a name lookup before reaching the retry. Both missed the latest-sale SQL task. Qwen4 returned an extra column and Venus referenced a column unavailable to the outer query.

These small tests do not establish an overall winner. The tool cases use simulated services and prescribed call sequences. No real inventory was changed.

[Method and reproduction instructions](./benchmarks/README.md) · [Test script](./benchmarks/compare.py) · [Venus responses](./benchmarks/Venus.csv) · [Qwen4 responses](./benchmarks/Qwen4.csv)

## Generation speed

In a separate matched run, Venus generated 62.5 tokens/s overall and Qwen4 generated 58.8. Qwen4 was faster on explanatory prose. Each model produced 128 tokens per prompt across two repetitions, with thinking off. Combined speed divides total tokens by total generation time, excluding prompt processing. These numbers depend on available memory and cache state.

[Speed and accuracy table](benchmarks/duel-summary.csv) · [36 short-answer cases](benchmarks/duel-answers.csv). These earlier questions were also used during tuning, so the scores are exploratory.

## Long-context test

In one synthetic archive test, the long profile read 400,057 prompt tokens in 244.9 seconds, recovered one code near the beginning and generated 256 tokens at 37.0 tokens/s. Thinking was disabled for the test. See [the measurements](venus-400k.csv). A single retrieval test does not establish reliable reasoning across the entire window. Hardware requirements and throughput on other GPUs are unverified.

To repeat the retrieval check, start `bash run-venus.sh long`. In a second terminal with `BASALT_HOME` set, run `"$BASALT_HOME/.venv/bin/python" benchmarks/long_context.py 256 40000 100000 400000` from this directory. The test uses the local server on port 8080.

## Provenance and limitations

ED0731 converted the [T1BS Heretic Max BF16 GGUF](https://huggingface.co/T1BS/Agent-Venus-35BA3B-Heretic-max-GGUF), derived from [inclusionAI Agent-Venus](https://huggingface.co/inclusionAI/Agent-Venus-35BA3B). Routed experts use uniform, uncalibrated STQ PAIR1 at 2.5 bits per weight. Other components use mixed precision. The tokenizer, vision components, MTP and DFlash2 drafters come from the [Qwen4 donor pack](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt). MTP is the default on the tested configuration.

This derivative has modified refusal behavior. Review outputs and require approval for consequential tool actions. Original model scores do not establish this conversion's accuracy. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

Banner adapted from the [T1BS Heretic Max artwork](https://huggingface.co/T1BS/Agent-Venus-35BA3B-Heretic-max-GGUF/blob/main/banner.png) with a Greek warrior and Basalt release details.
