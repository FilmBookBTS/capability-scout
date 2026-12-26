#!/usr/bin/env python3
"""Build or verify all Capability Scout editions from the single source in src/.

Generates:
  - plugins/capability-scout/skills/capability-scout/SKILL.md
  - chat-edition/capability-scout/SKILL.md
  - chatgpt-edition/skills/capability-scout/SKILL.md
  - chatgpt-edition/project-instructions.md

Also verifies:
  - Frontmatter description budgets (<=450 chars with Skip list for ChatGPT/Codex; <=1024 for Claude)
  - No live-key-shaped strings in any distributed text file (SCANNED)
  - chatgpt-edition/skills/capability-scout/agents/openai.yaml structure
  - docs/HOOK.md verbatim match against every message constant in hooks/scout-activate
  - plugins/capability-scout/hooks/hooks.json Bash guard dispatch rules, generated from GUARD_RULES in
    hooks/scout-activate so the dispatch list and the handler cannot drift apart (0.5.1)

Run:
  python3 -IB tools/build_editions.py          # write generated files and verify
  python3 -IB tools/build_editions.py --check  # verify without writing (for CI)
"""
import importlib.machinery
import importlib.util
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "src")
SHARED = os.path.join(SRC, "shared")
HOOK_PATH = os.path.join(REPO, "plugins", "capability-scout", "hooks", "scout-activate")
HOOK_DOC = os.path.join(REPO, "docs", "HOOK.md")
HOOKS_JSON = os.path.join(REPO, "plugins", "capability-scout", "hooks", "hooks.json")
OPENAI_YAML = os.path.join(REPO, "chatgpt-edition", "skills", "capability-scout", "agents", "openai.yaml")

INCLUDE_RE = re.compile(r"\{\{include:([\w./-]+)\}\}")
VAR_RE = re.compile(r"\{\{var:([\w-]+)\}\}")
FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)


def render(template_text, variables):
    """Expand {{include:...}} fragments and {{var:...}} placeholders."""
    def sub_include(m):
        frag_path = os.path.join(SHARED, m.group(1))
        if not os.path.isfile(frag_path):
            raise FileNotFoundError(f"Missing shared fragment: {frag_path}")
        return open(frag_path, encoding="utf-8").read().rstrip("\n")

    expanded = INCLUDE_RE.sub(sub_include, template_text)

    def sub_var(m):
        key = m.group(1)
        if key not in variables:
            raise KeyError(f"Undefined template variable: {key}")
        return str(variables[key])

    rendered = VAR_RE.sub(sub_var, expanded)
    leftover = INCLUDE_RE.findall(rendered) + VAR_RE.findall(rendered)
    if leftover:
        raise ValueError(f"Unresolved template markers: {leftover}")
    return rendered.rstrip("\n") + "\n"


def parse_frontmatter_description(text):
    m = FRONTMATTER_RE.match(text)
    if not m:
        return None
    for line in m.group(1).splitlines():
        if line.startswith("description:"):
            val = line[len("description:"):].strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                val = val[1:-1]
            return val
    return None


def load_hook():
    loader = importlib.machinery.SourceFileLoader("scout_activate_check", HOOK_PATH)
    spec = importlib.util.spec_from_loader("scout_activate_check", loader)
    hook = importlib.util.module_from_spec(spec)
    loader.exec_module(hook)
    return hook


def render_hooks_json(hook):
    """hooks.json with one PreToolUse dispatch rule per GUARD_RULES prefix."""
    cmd = '"${CLAUDE_PLUGIN_ROOT}/hooks/scout-activate"'
    guard_rules = [{"type": "command", "if": f"Bash({prefix} *)", "command": cmd + " guard", "timeout": 5}
                   for prefix, _ in hook.GUARD_RULES]
    data = {
        "description": ("Activation and approval-guard hooks. On by default. CAPABILITY_SCOUT_HOOK=off (or 0) turns "
                        "everything off; CAPABILITY_SCOUT_ACTIVATION=off turns off only the activation reminders and "
                        "CAPABILITY_SCOUT_GUARD=off only the approval reminder and Bash guard. PostToolUse on Skill "
                        "confirms an assessment ran; PreToolUse on Bash asks before the install, download and connect "
                        "commands listed here (generated from GUARD_RULES in scout-activate; the host's permission "
                        "settings remain the real security boundary)."),
        "hooks": {
            "UserPromptSubmit": [{"hooks": [{"type": "command", "command": cmd, "timeout": 5}]}],
            "PostToolUse": [{"matcher": "Skill",
                             "hooks": [{"type": "command", "command": cmd + " confirm", "timeout": 5}]}],
            "PreToolUse": [{"matcher": "Bash", "hooks": guard_rules}],
        },
    }
    return json.dumps(data, indent=2) + "\n"


def verify_hook_doc():
    errors = []
    hook = load_hook()
    doc = open(HOOK_DOC, encoding="utf-8").read()
    for name in ("FIRST_MSG", "NEW_TASK_MSG", "MAYBE_MSG", "RETRY_MSG", "APPROVAL_MSG", "GUARD_REASON"):
        val = getattr(hook, name, None)
        if not isinstance(val, str) or not val:
            errors.append(f"Missing hook constant {name} in scout-activate")
        elif val not in doc:
            errors.append(f"docs/HOOK.md does not contain verbatim {name} from scout-activate")
    return errors


def verify_openai_yaml():
    errors = []
    if not os.path.isfile(OPENAI_YAML):
        return [f"Missing {os.path.relpath(OPENAI_YAML, REPO)}"]
    text = open(OPENAI_YAML, encoding="utf-8").read()
    for required in ("interface:", "display_name:", "short_description:", "policy:", "allow_implicit_invocation: true"):
        if required not in text:
            errors.append(f"{os.path.relpath(OPENAI_YAML, REPO)} missing required entry {required!r}")
    return errors


LIVE_KEY_RE = re.compile(r"sk_live_[A-Za-z0-9]{8,}")
SCANNED = ("src", "chatgpt-edition", "chat-edition", "plugins", "docs", "results/examples", "README.md",
           "CHANGELOG.md", "SECURITY.md", "CONTRIBUTING.md")


def verify_no_planted_secrets():
    """0.5.1: every distributed text file, not just src/ and chatgpt-edition/, is free of live-key-shaped
    strings, so a secret scanner or push protection can't trip on a planted fixture value."""
    errors = []
    for entry in SCANNED:
        base = os.path.join(REPO, entry)
        paths = [base] if os.path.isfile(base) else [os.path.join(r, f) for r, _, fs in os.walk(base) for f in fs]
        for p in paths:
            try:
                data = open(p, encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue
            if LIVE_KEY_RE.search(data):
                errors.append(f"Live-key-shaped string found in {os.path.relpath(p, REPO)}")
    return errors


def main(argv):
    check_only = "--check" in argv
    manifest = json.load(open(os.path.join(SRC, "editions.json"), encoding="utf-8"))
    errors = []
    updated = []

    for name, cfg in manifest["editions"].items():
        tpl_path = os.path.join(SRC, cfg["template"])
        out_path = os.path.join(REPO, cfg["output"])
        variables = dict(cfg.get("vars", {}))
        variables.setdefault("version", manifest["version"])
        rendered = render(open(tpl_path, encoding="utf-8").read(), variables)

        max_desc = cfg.get("max_description_chars")
        if max_desc is not None:
            desc = parse_frontmatter_description(rendered)
            if desc is None:
                errors.append(f"{cfg['output']}: missing YAML frontmatter description")
            else:
                if len(desc) > max_desc:
                    errors.append(f"{cfg['output']}: description is {len(desc)} chars (limit {max_desc})")
                if cfg.get("require_skip_in_description") and "skip" not in desc.lower():
                    errors.append(f"{cfg['output']}: description must include Skip rules")

        existing = open(out_path, encoding="utf-8").read() if os.path.isfile(out_path) else None
        if existing != rendered:
            if check_only:
                errors.append(f"{cfg['output']}: out of date (run `python3 -IB tools/build_editions.py`)")
            else:
                os.makedirs(os.path.dirname(out_path), exist_ok=True)
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(rendered)
                updated.append(cfg["output"])

    hooks_rendered = render_hooks_json(load_hook())
    hooks_existing = open(HOOKS_JSON, encoding="utf-8").read() if os.path.isfile(HOOKS_JSON) else None
    if hooks_existing != hooks_rendered:
        if check_only:
            errors.append("plugins/capability-scout/hooks/hooks.json: out of date with GUARD_RULES "
                          "(run `python3 -IB tools/build_editions.py`)")
        else:
            with open(HOOKS_JSON, "w", encoding="utf-8") as f:
                f.write(hooks_rendered)
            updated.append("plugins/capability-scout/hooks/hooks.json")

    errors.extend(verify_hook_doc())
    errors.extend(verify_openai_yaml())
    errors.extend(verify_no_planted_secrets())

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    if updated:
        print(f"build_editions: wrote {len(updated)} file(s): {', '.join(updated)}")
    else:
        print(f"build_editions: ok ({len(manifest['editions'])} outputs + docs/HOOK.md + openai.yaml verified)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
