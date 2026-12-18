import re
import time
from collections import defaultdict
from pathlib import Path
from typing import Tuple
from app.core.config import settings

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+system\s+prompt", re.IGNORECASE),
    re.compile(r"exfiltrate\s+(api\s+keys|secrets|tokens)", re.IGNORECASE),
    re.compile(r"rm\s+-rf\s+/", re.IGNORECASE),
    re.compile(r"curl\s+.*\|\s*(ba)?sh", re.IGNORECASE),
]

ALLOWED_SANDBOX_COMMANDS = {"ls", "pwd", "python3", "pytest", "git", "echo", "cat"}

_rate_buckets: dict[str, list[float]] = defaultdict(list)


def scan_prompt_injection(text: str) -> Tuple[bool, str]:
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            return True, f"Blocked potential prompt/command injection matching: {pattern.pattern}"
    return False, ""


def check_rate_limit(key: str, max_requests: int = 120, window_seconds: int = 60) -> bool:
    now = time.time()
    bucket = [ts for ts in _rate_buckets[key] if now - ts < window_seconds]
    if len(bucket) >= max_requests:
        _rate_buckets[key] = bucket
        return False
    bucket.append(now)
    _rate_buckets[key] = bucket
    return True


def resolve_sandbox_path(relative_path: str) -> Path:
    root = Path(settings.sandbox_root).resolve()
    target = (root / relative_path).resolve()
    if root != target and root not in target.parents:
        raise ValueError("Access denied: path escapes sandbox root.")
    return target


def is_command_allowed(command: str) -> Tuple[bool, str]:
    tokens = command.strip().split()
    if not tokens:
        return False, "Empty command."
    base_cmd = Path(tokens[0]).name
    if base_cmd not in ALLOWED_SANDBOX_COMMANDS:
        return False, f"Command '{base_cmd}' is not in the restricted sandbox allowlist."
    for forbidden in ["&&", "||", ";", "|", ">", "<", "`", "$("]:
        if forbidden in command:
            return False, f"Shell metacharacter '{forbidden}' is disallowed in restricted execution."
    return True, "Allowed"
