# AutomationBench 1.0.6 · Local pilot

We used Zapier’s [version 1.0.6](https://github.com/zapier/AutomationBench/tree/6d210543b7a046f0f451c828cd2dadef774276eb) and its unmodified assertion grader. This is a sample of 12 of the 600 public tasks. We took the first two task definitions in each domain in source order, one per domain in each batch, before reviewing any results. This deterministic sample may overrepresent some difficulty levels. Do not extrapolate it to the full suite or compare the percentage directly with [inclusionAI’s full-run results](https://github.com/inclusionAI/Agent-Venus/blob/main/benchmarks/README.md).

## Procedure

- Model SHA-256 `0b3f4a2fb18ef45d92ab6cf65e5ac6760bf9f9ae6a5fde5f2c402618d9567c4f`. Basalt v0.12.0 on Linux, NVIDIA RTX 5050 Laptop GPU with 8 GB VRAM, Intel Core i5-13420H, 16 GB system RAM, local NVMe.
- Local OpenAI-compatible chat completions. The official API toolset acts on simulated applications. No real account data, purchases, messages or business operations were used.
- One attempt per task. One task at a time, up to 50 model responses per workflow. Low reasoning, temperature 0, INT8 KV cache, 131,072-token maximum context, MTP with two draft tokens. Vision off for this text benchmark. The settings differ from the larger models and serving environments on published leaderboards.
- **Strict completion** requires passing every scored assertion for a task. **Mean partial credit** averages each task's fraction of passed assertions, weighting tasks equally. It is possible to receive high partial credit and still fail a task. Tool-call counts are from the runner and may include retries and failed calls.
- See [per-task results](./automationbench.csv). The summary omits raw model conversations and simulated application data.

## Reproduce

From Basalt's install directory, set MODEL_PATH to the downloaded model file, then start the same configuration.

```bash
bin/basalt serve --model "$MODEL_PATH" --host 127.0.0.1 --port 18097 \
  --expert-profile data/profiles/qwen4exp-40x256.prof --kv int8 \
  --max-context 131072 --prefill auto --vram-reserve-mib 320 \
  --ram-reserve-mib 1536 --ple-io direct --resident-budget-gib 6 \
  --vision off --spec 2 --drafter mtp --temperature 0 --reasoning-effort low
```

In a separate terminal with Git and uv installed, run the commands below. The local endpoint accepts a dummy key. JSON exports contain full task conversations. Keep them local.

```bash
git clone https://github.com/zapier/AutomationBench.git
cd AutomationBench
git checkout 6d210543b7a046f0f451c828cd2dadef774276eb
uv sync --frozen --no-dev
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false
names=sales.multi_hop_lookup,marketing.social_engagement_response,operations.asana_fire_drill,support.zendesk_sf_case_sync,finance.invoice_email_extract,hr.offboarding_automation
.venv/bin/auto-bench --model Agent-Venus-35BA3B-Heretic-max-STQ-2.5 --base-url http://127.0.0.1:18097/v1 --api-key localhost --api chat_completions --max-concurrent 1 --tasks "$names" --reasoning-effort low --toolset api --no-ensure-complete --input-cost 0 --output-cost 0 --export-json "ab-0.json"
names=sales.negative_selection,marketing.lead_enrichment,operations.trello_basecamp_compliance,support.helpscout_jira_bugs,finance.expense_anomaly_detection,hr.training_compliance
.venv/bin/auto-bench --model Agent-Venus-35BA3B-Heretic-max-STQ-2.5 --base-url http://127.0.0.1:18097/v1 --api-key localhost --api chat_completions --max-concurrent 1 --tasks "$names" --reasoning-effort low --toolset api --no-ensure-complete --input-cost 0 --output-cost 0 --export-json "ab-1.json"
```
