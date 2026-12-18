"""Thin wrapper around a local, non-interactive Claude Code call (`claude -p`): uses your existing subscription,
no API key. config.json:
  "claude_cli": "claude"     path of the CLI if it is not on PATH (launchd has a short PATH)
When the usage limit is reached, the call waits for the reset (up to 6 h) instead of failing the night's run.
Swap this file for another provider if you like; the pipeline only uses ask() and ask_json()."""
import datetime as dt, json, os, re, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import get

CLAUDE = os.path.expanduser(get("claude_cli", "claude"))
MAX_WAIT = 6 * 3600     # wait out a usage limit that resets within this many seconds; longer -> fail


def ask(prompt, model="sonnet", timeout=600, tools=""):
    extra = ["--tools", tools] + (["--allowedTools", tools] if tools else [])
    for attempt in range(3):
        r = subprocess.run([CLAUDE, "-p", "--model", model, "--output-format", "json", *extra],
                           input=prompt, capture_output=True, text=True, timeout=timeout)
        if not r.returncode:
            return json.loads(r.stdout)["result"]
        msg = _error(r)
        limited, wait = _limit(msg)
        if not limited or wait is None or attempt == 2:
            raise RuntimeError(msg)
        print(f"{dt.datetime.now():%H:%M} {msg} -> waiting {wait // 60} min", flush=True)
        time.sleep(wait)


def _error(r):
    try:
        j = json.loads(r.stdout)
        return f"Claude {j.get('api_error') or 'error'}: {j.get('result') or j.get('terminal_reason')}"
    except (ValueError, AttributeError):
        return (r.stderr or r.stdout).strip()[-500:]


def _limit(msg):
    """(usage/rate limit?, seconds until reset + 2 min, or None if unknown or more than MAX_WAIT away)."""
    m = re.search(r"resets (\d{1,2})(?::(\d{2}))?\s*(am|pm)", msg, re.I)
    if m:
        h, mi = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0), int(m.group(2) or 0)
        now = dt.datetime.now(); at = now.replace(hour=h, minute=mi, second=0, microsecond=0)
        if at <= now:
            at += dt.timedelta(days=1)
        wait = int((at - now).total_seconds()) + 120
        return True, (wait if wait <= MAX_WAIT else None)
    if re.search(r"rate_limit|overloaded|529|usage_limit", msg, re.I):
        return True, 300
    return False, None


def ask_json(prompt, **kw):
    txt = ask(prompt + "\n\nReturn ONLY valid JSON, no prose, no code fences.", **kw)
    i = min([k for k in (txt.find("["), txt.find("{")) if k >= 0])
    return json.JSONDecoder().raw_decode(txt[i:])[0]   # tolerate trailing prose
