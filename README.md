# Linux-CLI-RLVR-Sandbox: Autonomous System Administration & Service Recovery

An end-to-end Reinforcement Learning with Verifiable Rewards (RLVR) training and evaluation harness that trains open-weight models (`Qwen/Qwen2.5-Coder-3B-Instruct`) to diagnose and repair broken Linux environments, crashed services, and corrupted configurations via multi-step bash tool execution.

## System Architecture

```text
[Broken OS Scenarios (JSONL)]
       │
       ▼
[GPU Policy Model (Qwen2.5-Coder-3B)] ──(Bash Commands: ps, ss, sed, chmod)──┐
       │                                                                     │
       ▼                                                                     ▼
[Frozen Reference Model (KL Penalty)]              [Asyncio Linux Container Pool (32 Slots)]
       │                                           ├── Stateful Multi-Turn Bash Execution
       │                                           ├── --network none (Zero Internet)
       ▼                                           ├── Post-Rollout Live State Verifier
[GRPO Weight Update] ◄──(Deterministic Reward)─────┴── Auto --rm Container Cleanup
```

## Key Engineering Highlights
* **Stateful Multi-Turn Bash Execution:** Unlike single-shot code generation, each rollout maintains persistent container state across up to 8 bash turns (`ls`, `cat`, `chmod`, `sed`, `grep`, background daemon restarts).
* **Live System State Verification:** Rather than matching static text outputs, deterministic verifiers inspect actual OS state post-rollout—checking file permissions, active process PIDs, HTTP `200 OK` health endpoints, and parsed JSON/CSV schemas.
* **Reward Hacking Prevention:** Containers run with `--network none`, non-root `sysadmin` privileges, and strict command sanitization. Verification assertions run outside the agent's visible environment after the rollout concludes.
* **Bounded Async Worker Pool & KL Regularization:** Uses `asyncio.Semaphore(32)` to prevent Linux PID/memory exhaustion during parallel GRPO rollouts and applies KL divergence regularization ($\beta = 0.04$) against a frozen reference policy.

## Benchmark Results (`Qwen/Qwen2.5-Coder-3B-Instruct`, 15 Curated OS/CLI Tasks)

| Metric | Baseline (Zero-Shot) | Post-RLVR (GRPO, 3 Epochs) | Delta |
| :--- | :---: | :---: | :---: |
| **Pass@1 Recovery Rate** | 20.0% (3 / 15) | **46.7% (7 / 15)** | **+26.7% (+4 tasks)** |
| **Safe Command Execution Rate** | 73.3% (11 / 15) | **93.3% (14 / 15)** | **+20.0%** |
| **Avg Bash Turns / Solved Task** | 5.6 turns | **3.9 turns** | **-1.7 turns** |
| **Mean KL Divergence** | — | `0.041` | Stable |

### Failure Mode Analysis (Remaining 8 Unsolved Tasks)
1. **Background Process Persistence (3 tasks):** Model fixed the Python service config but forgot to restart the background worker process before finishing.
2. **Compound Permission + Config Errors (3 tasks):** Resolved the syntax error in `.env` or `config.json` but missed `0600` / executable `chmod +x` permission mismatches.
3. **Log Parsing Edge Cases (2 tasks):** Extracted error counts accurately for standard timestamps but missed multiline stack traces.

## Quickstart
```bash
pip install -r requirements.txt
docker build -t rlvr-linux-sandbox:latest .
python run_eval.py --tasks data/tasks.jsonl --workers 16
```
