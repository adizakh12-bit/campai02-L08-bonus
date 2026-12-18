"""One call = one new agent: a fresh `claude -p` process with a clean context."""
import json
import shutil
import subprocess
import tempfile
import time

CLAUDE = shutil.which("claude")
# An empty folder, so that no project file can reach the agent.
CLEAN_DIR = tempfile.mkdtemp(prefix="l08-clean-")
ATTEMPTS = 3


class CallFailed(RuntimeError):
    """refused=True: the model answered but declined (stop_reason refusal)."""

    def __init__(self, message, refused=False):
        super().__init__(message)
        self.refused = refused


def _once(model, system_prompt, text):
    if CLAUDE is None:
        raise CallFailed("claude was not found on PATH")
    cmd = [CLAUDE, "-p", "--model", model, "--system-prompt", system_prompt,
           "--output-format", "json", "--tools", "", "--safe-mode",
           "--no-session-persistence"]
    start = time.perf_counter()
    run = subprocess.run(cmd, input=text, capture_output=True, text=True,
                         encoding="utf-8", cwd=CLEAN_DIR, timeout=180)
    seconds = time.perf_counter() - start
    try:
        data = json.loads(run.stdout)
    except json.JSONDecodeError:
        raise CallFailed(f"exit {run.returncode}: "
                         f"{(run.stderr or run.stdout)[:300]}") from None
    if data.get("stop_reason") == "refusal":
        raise CallFailed(f"refused: {str(data)[:300]}", refused=True)
    if data.get("is_error") or not data.get("result", "").strip():
        raise CallFailed(f"error or empty result: {str(data)[:300]}")
    use = data["usage"]
    return {
        "text": data["result"].strip(),
        "model": ",".join(data.get("modelUsage", {})),
        "input_tokens": (use["input_tokens"]
                         + use.get("cache_creation_input_tokens", 0)
                         + use.get("cache_read_input_tokens", 0)),
        "output_tokens": use["output_tokens"],
        "cost_usd": data["total_cost_usd"],
        "seconds": seconds,
    }


def call(model, system_prompt, text, parse=None):
    """Call an agent; retry technical failures, never hide the last one.

    `parse` turns the reply into a value and raises ValueError if the reply
    is unusable. Replies that were paid for but rejected are added to usage.
    """
    spent = {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
    for attempt in range(1, ATTEMPTS + 1):
        try:
            reply = _once(model, system_prompt, text)
            for key in spent:
                spent[key] += reply[key]
            reply["parsed"] = parse(reply["text"]) if parse else None
            return {**reply, **spent, "attempts": attempt}
        except (CallFailed, ValueError, subprocess.TimeoutExpired) as err:
            if attempt == ATTEMPTS:
                raise CallFailed(f"{ATTEMPTS} attempts failed: {err}",
                                 refused=getattr(err, "refused", False)) from err
            time.sleep(5 * attempt)
