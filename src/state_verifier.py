import asyncio
from typing import Dict, List
from src.bash_agent import extract_bash_commands
from src.cli_sandbox_pool import StatefulLinuxSandboxPool

def cli_grpo_reward_func(completions: List[str], tasks: List[Dict], **kwargs) -> List[float]:
    pool = StatefulLinuxSandboxPool(max_workers=32)

    async def _score_batch():
        coros = []
        for comp, task in zip(completions, tasks):
            cmds = extract_bash_commands(comp)
            if not cmds:
                coros.append(asyncio.sleep(0, result=(-0.5, "NO_COMMANDS")))
            else:
                coros.append(pool.evaluate_rollout(task["setup_script"], cmds, task["verify_script"]))
        results = await asyncio.gather(*coros)
        return [r[0] for r in results]

    return asyncio.run(_score_batch())
