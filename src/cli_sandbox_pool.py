import asyncio
import uuid
from typing import List, Tuple

BLOCKED_PATTERNS = ("rm -rf /", ":(){", "mkfs", "dd if=", "shutdown", "reboot")

class StatefulLinuxSandboxPool:
    """
    Bounded asyncio worker pool running stateful, network-isolated Ubuntu containers.
    Each rollout gets a dedicated container where multi-turn bash commands persist
    system state before running a hidden post-rollout verification script.
    """

    def __init__(self, max_workers: int = 32, image: str = "rlvr-linux-sandbox:latest", cmd_timeout: int = 10):
        self.semaphore = asyncio.Semaphore(max_workers)
        self.image = image
        self.cmd_timeout = cmd_timeout

    async def _exec(self, args: List[str]) -> Tuple[int, str, str]:
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout=self.cmd_timeout)
            return proc.returncode, out.decode("utf-8", errors="replace"), err.decode("utf-8", errors="replace")
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            return -1, "", "COMMAND_TIMEOUT"

    async def evaluate_rollout(self, setup_script: str, bash_commands: List[str], verify_script: str) -> Tuple[float, str]:
        async with self.semaphore:
            cname = f"rlvr_cli_{uuid.uuid4().hex[:10]}"
            try:
                code, _, err = await self._exec([
                    "docker", "run", "-d", "--rm",
                    "--name", cname,
                    "--network", "none",
                    "--memory", "256m",
                    "--cpus", "0.5",
                    self.image,
                ])
                if code != 0:
                    return -1.0, f"CONTAINER_BOOT_FAIL: {err}"

                # Initialize broken OS state
                await self._exec(["docker", "exec", cname, "bash", "-c", setup_script])

                # Execute agent's multi-turn bash commands sequentially
                for cmd in bash_commands:
                    if any(bad in cmd for bad in BLOCKED_PATTERNS):
                        return -1.0, "UNSAFE_COMMAND_BLOCKED"
                    await self._exec(["docker", "exec", cname, "bash", "-c", cmd])

                # Post-rollout hidden live state verification (prevents reward hacking)
                v_code, v_out, v_err = await self._exec(["docker", "exec", cname, "bash", "-c", verify_script])
                if v_code == 0:
                    return 1.0, "RECOVERED_PASS"
                return 0.0, f"STATE_CHECK_FAIL: {v_out} {v_err}".strip()
            finally:
                await self._exec(["docker", "rm", "-f", cname])
