"""Shared paths and settings for the scripts in <project>/tools/ (copied there from the ai-character-lab skills).
All settings live in <project>/config.json (template: character-channel/assets/config.example.json)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # <project>/tools/project.py -> <project>
SECRETS = ROOT / "secrets"                          # git-ignored; never print or commit anything in it


def config():
    p = ROOT / "config.json"
    return json.loads(p.read_text()) if p.exists() else {}


def get(dotted, default=None):
    """get("lora.scale", 1.0) -> config()["lora"]["scale"] or the default."""
    cur = config()
    for k in dotted.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def path(p):
    """A config path: ~ is expanded, relative paths are relative to the project root."""
    p = Path(str(p)).expanduser()
    return p if p.is_absolute() else ROOT / p
