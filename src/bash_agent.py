import json
import re
from typing import List

CLI_SYSTEM_PROMPT = """You are an autonomous Linux Systems Engineer. Diagnose and repair the environment inside /srv/app.
Respond with ONE JSON command per turn:
1. {"tool": "bash_exec", "command": "ls -la /srv/app"}
2. {"tool": "finish"}
Never guess—inspect logs, permissions, processes, and configs before applying fixes."""

def extract_bash_commands(transcript: str) -> List[str]:
    commands: List[str] = []
    for match in re.finditer(r"\{.*?\}", transcript, re.DOTALL):
        try:
            payload = json.loads(match.group(0))
            if payload.get("tool") == "bash_exec" and isinstance(payload.get("command"), str):
                commands.append(payload["command"])
        except json.JSONDecodeError:
            continue
    return commands
