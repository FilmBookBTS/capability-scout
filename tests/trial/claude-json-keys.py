#!/usr/bin/env python3
"""Historical helper (v0.3.2 trial): print persistent ~/.claude.json settings in readable form.

PRIVACY: `mcpServers` entries in `~/.claude.json` can contain API keys, tokens, auth headers or
private URLs. Since 0.5.1 the script redacts by default: every value under `env` and `headers`,
and the query string and user info of every URL, are replaced with "<redacted>". Pass --raw to
print values unredacted (never share that output). Still check the output before sharing it.

Read-only. Prints the account-level MCP servers, enabled plugins and permissions, plus each
project's MCP and allowed-tool fields. The trial folder's own project entry is printed separately,
because opening a new folder in Claude Code can add an entry for it; that entry is expected and
must not be mistaken for a change elsewhere. Run it before and after the trial and diff the output.
Usage: claude-json-keys.py TRIAL_FOLDER [--raw]
"""
import json
import os
import re
import sys

RAW = "--raw" in sys.argv[2:]
URL_SECRET = re.compile(r"(https?://)[^/@\s]*@|\?[^\s\"]*")


def redact(v, key=None):
    if RAW:
        return v
    if key in ("env", "headers") and isinstance(v, dict):
        return {k: "<redacted>" for k in v}
    if isinstance(v, dict):
        return {k: redact(x, k) for k, x in v.items()}
    if isinstance(v, list):
        return [redact(x) for x in v]
    if isinstance(v, str) and "://" in v:
        return URL_SECRET.sub(lambda m: (m.group(1) + "<redacted>@") if m.group(1) else "?<redacted>", v)
    return v


FIELDS = ("mcpServers", "enabledMcpjsonServers", "disabledMcpjsonServers", "allowedTools")
trial = {os.path.abspath(os.path.expanduser(sys.argv[1])), os.path.realpath(os.path.expanduser(sys.argv[1]))}
path = os.path.expanduser("~/.claude.json")
d = json.load(open(path)) if os.path.exists(path) else {}
out = {k: d.get(k) for k in ("mcpServers", "enabledPlugins", "permissions") if k in d}
out["projects"], out["trial_folder_entry"] = {}, None
for k, v in (d.get("projects") or {}).items():
    fields = {f: v.get(f) for f in FIELDS if f in v} if isinstance(v, dict) else v
    if k in trial:
        out["trial_folder_entry"] = fields
    else:
        out["projects"][k] = fields
print(json.dumps(redact(out), indent=1, sort_keys=True))
