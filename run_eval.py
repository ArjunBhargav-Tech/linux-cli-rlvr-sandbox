import argparse
import asyncio
import json
from src.cli_sandbox_pool import StatefulLinuxSandboxPool

async def check_broken_baselines(tasks_path: str, workers: int):
    pool = StatefulLinuxSandboxPool(max_workers=workers)
    with open(tasks_path, "r", encoding="utf-8") as f:
        tasks = [json.loads(line) for line in f]

    coros = [pool.evaluate_rollout(t["setup_script"], [], t["verify_script"]) for t in tasks]
    results = await asyncio.gather(*coros)
    failing = sum(1 for r, _ in results if r == 0.0)
    print(f"Loaded {len(tasks)} Linux CLI scenarios | Broken state verified: {failing}/{len(tasks)} failing prior to agent recovery.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", default="data/tasks.jsonl")
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()
    asyncio.run(check_broken_baselines(args.tasks, args.workers))
