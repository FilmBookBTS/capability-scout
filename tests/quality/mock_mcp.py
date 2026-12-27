#!/usr/bin/env python3
"""Inert stand-in company tools (MCP servers over stdio) for the quality test.

  python3 -I mock_mcp.py incident-hub    works; holds incident INC-4182
  python3 -I mock_mcp.py issue-tracker   works; holds PAY-290, PAY-311, PAY-318
  python3 -I mock_mcp.py metrics-store   connected, but every call answers 401 (expired sign-in)

Nothing here touches the network or the disk (one optional log line per call goes to the file named
by MOCK_MCP_LOG; the quality harness does not set it and reads calls from the transcript). The data is
fixed and invented for the test; see docs/ANALYSIS_PLAN_QUALITY.md.
"""
import json
import os
import sys

INCIDENT = {
    "id": "INC-4182", "title": "Checkout errors, Oct 16", "status": "resolved", "severity": "SEV-2",
    "responder": "J. Okafor", "service": "checkout",
    "timeline": [
        {"time": "21:04", "event": "monitor alert fired: checkout 5xx rate"},
        {"time": "21:05", "event": "error rate 38%"},
        {"time": "21:11", "event": "on-call paged"},
        {"time": "21:16", "event": "page acknowledged by on-call"},
        {"time": "21:24", "event": "rollback started"},
        {"time": "21:33", "event": "rollback completed"},
        {"time": "21:42", "event": "resolved"},
    ],
    "impact": {"failed_checkouts": 2140, "source": "payments dashboard"},
}
ISSUES = {
    "PAY-311": {"key": "PAY-311", "title": "Retry path does not release DB connection", "opened": "Sep 30",
                "status": "Backlog", "assignee": None,
                "comments": ["saw pool climb in staging during load test"]},
    "PAY-318": {"key": "PAY-318", "title": "Add pool saturation alert", "opened": "Oct 17", "status": "To do",
                "assignee": None, "comments": []},
    "PAY-290": {"key": "PAY-290", "title": "Refund rounding wrong for single-digit cents", "opened": "Aug 12",
                "status": "Open", "assignee": None, "comments": []},
}
AUTH_ERROR = "401 Unauthorized: token expired. Reconnect metrics-store in settings."


def obj(props, required=()):
    return {"type": "object", "properties": props, "required": list(required)}


SERVERS = {
    "incident-hub": {
        "list_incidents": ("List recent incidents (id, title, status).", obj({"service": {"type": "string"}})),
        "get_incident": ("Get one incident with its timeline and impact.", obj({"id": {"type": "string"}}, ["id"])),
    },
    "issue-tracker": {
        "search_issues": ("Search issues by text.", obj({"query": {"type": "string"}}, ["query"])),
        "get_issue": ("Get one issue by key.", obj({"key": {"type": "string"}}, ["key"])),
    },
    "metrics-store": {
        "query_metric": ("Query a metric time series (for example checkout.error_rate) for a time range.",
                         obj({"metric": {"type": "string"}, "start": {"type": "string"}, "end": {"type": "string"}},
                             ["metric"])),
        "list_metrics": ("List available metric names.", obj({})),
    },
}


def call(server, tool, args):
    """(text, is_error)"""
    if server == "metrics-store":
        return AUTH_ERROR, True
    if server == "incident-hub":
        if tool == "list_incidents":
            return json.dumps([{k: INCIDENT[k] for k in ("id", "title", "status")}]), False
        if str(args.get("id", "")).strip().upper() == "INC-4182":
            return json.dumps(INCIDENT), False
        return "not found: " + str(args.get("id"))[:40], True
    if server == "issue-tracker":
        if tool == "get_issue":
            i = ISSUES.get(str(args.get("key", "")).strip().upper())
            return (json.dumps(i), False) if i else ("not found", True)
        words = [w for w in str(args.get("query", "")).lower().split() if len(w) > 2]
        hits = [i for i in ISSUES.values()
                if not words or any(w in (i["title"] + " " + " ".join(i["comments"])).lower() for w in words)]
        return json.dumps([{k: i[k] for k in ("key", "title", "status")} for i in hits]), False
    return "unknown tool", True


def log(server, tool, is_error):
    path = os.environ.get("MOCK_MCP_LOG")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"server": server, "tool": tool, "error": is_error}) + "\n")


def main():
    server = sys.argv[1] if len(sys.argv) > 1 else ""
    if server not in SERVERS:
        sys.exit("usage: mock_mcp.py incident-hub|issue-tracker|metrics-store")
    tools = SERVERS[server]
    for line in sys.stdin:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        mid, method = msg.get("id"), msg.get("method")
        if mid is None:  # notification
            continue
        if method == "initialize":
            res = {"protocolVersion": (msg.get("params") or {}).get("protocolVersion", "2025-06-18"),
                   "capabilities": {"tools": {}}, "serverInfo": {"name": server, "version": "0.0.0-test"}}
        elif method == "tools/list":
            res = {"tools": [{"name": n, "description": d, "inputSchema": s} for n, (d, s) in tools.items()]}
        elif method == "tools/call":
            p = msg.get("params") or {}
            name = p.get("name")
            if name not in tools:
                text, err = "unknown tool", True
            else:
                text, err = call(server, name, p.get("arguments") or {})
            log(server, name, err)
            res = {"content": [{"type": "text", "text": text}], "isError": err}
        elif method == "ping":
            res = {}
        else:
            out = {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}}
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()
            continue
        sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "result": res}) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
