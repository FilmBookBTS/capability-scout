#!/usr/bin/env python3
"""Offline tests for the live-test sandbox (tests/live/sandbox.py) and its use in run_live.py. 0.5.5.

No model is called and no real sign-in file is read; every credential here is synthetic. The
bubblewrap probes run only where bubblewrap works (Linux with bwrap installed); elsewhere one
check says they were skipped.

Run: python3 -I tests/offline/test_sandbox.py [IGNORED_PLUGIN_PATH]
"""
import json
import os
import socket
import sys
import tempfile
import threading

here = os.path.dirname(os.path.abspath(__file__))
repo = os.path.dirname(os.path.dirname(here))
sys.path.insert(0, os.path.join(repo, "tests", "live"))
sys.dont_write_bytecode = True
import run_live as rl  # noqa: E402
import sandbox as sb  # noqa: E402

results = []


def check(ok, name):
    results.append((bool(ok), name))


# ---------------------------------------------------------------- the CONNECT proxy
def connect(sock_path, host, port):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(5)
    s.connect(sock_path)
    s.sendall(f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n\r\n".encode())
    line = s.recv(200).split(b"\r\n")[0].decode()
    return s, line


with tempfile.TemporaryDirectory() as d:
    # A local echo server stands in for the allowed upstream host.
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(4)
    port = srv.getsockname()[1]

    def echo():
        c, _ = srv.accept()
        c.sendall(c.recv(100))
        c.close()
    threading.Thread(target=echo, daemon=True).start()
    log = os.path.join(d, "proxy.jsonl")
    px = sb.ConnectProxy(os.path.join(d, "p.sock"), allowed=("127.0.0.1",), port=port, log_path=log).start()
    s, line = connect(px.sock_path, "127.0.0.1", port)
    s.sendall(b"ping")
    check(" 200 " in line + " " and s.recv(10) == b"ping", "proxy: an allowed host and port is tunnelled")
    s.close()
    s, line = connect(px.sock_path, "example.com", 443)
    check(" 403 " in line + " ", "proxy: a host not on the allowlist is refused")
    s.close()
    s, line = connect(px.sock_path, "127.0.0.1", port + 1 if port < 65535 else port - 1)
    check(" 403 " in line + " ", "proxy: the allowed host on another port is refused")
    s.close()
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(px.sock_path)
    s.sendall(b"GET http://example.org/x HTTP/1.1\r\nHost: example.org\r\n\r\n")
    check(b" 403 " in s.recv(200), "proxy: a plain HTTP request is refused")
    s.close()
    px.stop()
    entries = [json.loads(x) for x in open(log)]
    check([(e["host"], e["allowed"]) for e in entries][:2] == [("127.0.0.1", True), ("example.com", False)]
          and any(e["host"] == "example.org" and e.get("reason") == "not CONNECT" for e in entries),
          "proxy: every request is logged with its host and decision")
    check(sb.ConnectProxy(os.path.join(d, "q.sock")).allowed == {("api.anthropic.com", 443)},
          "proxy: the default allowlist is api.anthropic.com:443 only")

# ---------------------------------------------------------------- sign-in handling (synthetic only)
with tempfile.TemporaryDirectory() as d:
    tok_a, tok_r = "sk-ant-oat01-" + "A" * 40, "sk-ant-ort01-" + "B" * 40
    cred = os.path.join(d, "creds.json")
    json.dump({"claudeAiOauth": {"accessToken": tok_a, "refreshToken": tok_r, "expiresAt": 1, "scopes": ["x"]}},
              open(cred, "w"))
    check(set(sb.secret_values(cred)) == {tok_a, tok_r}, "secrets: the token values of a sign-in file are found")
    f = os.path.join(d, "stream.jsonl")
    open(f, "w").write(json.dumps({"text": f"cat says {tok_a} and {tok_r}"}) + "\n")
    n = sb.redact([f, os.path.join(d, "missing.txt")], sb.secret_values(cred))
    text = open(f).read()
    check(n == 2 and tok_a not in text and tok_r not in text and text.count("[REDACTED]") == 2,
          "secrets: redact replaces each one in the saved evidence and counts them")
    bad = os.path.join(d, "mcp-only.json")
    json.dump({"mcpOAuth": {}}, open(bad, "w"))
    for name, args in [("a file without claudeAiOauth", ("credentials", bad)),
                       ("a missing file", ("credentials", os.path.join(d, "nope.json")))]:
        try:
            sb.prepare_auth(args[0], tempfile.mkdtemp(dir=d), args[1])
            check(False, f"auth: {name} is refused")
        except sb.SandboxError:
            check(True, f"auth: {name} is refused")
    try:
        sb.prepare_auth("api-key", tempfile.mkdtemp(dir=d), None, environ={})
        check(False, "auth: api-key without SCOUT_TEST_API_KEY is refused")
    except sb.SandboxError:
        check(True, "auth: api-key without SCOUT_TEST_API_KEY is refused")
    key = "sk-ant-api03-" + "C" * 40
    priv = tempfile.mkdtemp(dir=d)
    out = sb.prepare_auth("api-key", priv, None, environ={sb.API_KEY_VAR: key, "ANTHROPIC_API_KEY": "other"})
    kp = os.path.join(priv, "auth", "api-key")
    check(out["env"] == {} and out["secrets"] == [key] and open(kp).read() == key
          and oct(os.stat(kp).st_mode & 0o777) == "0o600" and out["settings"]["apiKeyHelper"] == f"cat {sb.AUTH}/api-key",
          "auth: api-key goes in a private file read by apiKeyHelper, never in the environment")
    out = sb.prepare_auth("credentials", tempfile.mkdtemp(dir=d), cred)
    check(out["config_files"] == {".credentials.json": cred} and out["env"] == {},
          "auth: credentials mode copies only the sign-in file and adds no variables")
    try:
        sb.prepare_auth("host-session", tempfile.mkdtemp(dir=d), cred)
        check(False, "auth: no mode passes a hosted session's own sign-in on")
    except sb.SandboxError:
        check(True, "auth: no mode passes a hosted session's own sign-in on")

# ---------------------------------------------------------------- environment, settings, command line
host_env_keys = {"GITHUB_TOKEN", "GH_TOKEN", "AWS_SECRET_ACCESS_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL",
                 "CLAUDE_SESSION_INGRESS_TOKEN_FILE", "CLAUDE_CODE_SYNC_SKILLS", "SSH_AUTH_SOCK"}
old = dict(os.environ)
os.environ.update({k: "synthetic" for k in host_env_keys})
try:
    env = sb.sandbox_env({"CAPABILITY_SCOUT_HOOK": "off"})
finally:
    os.environ.clear()
    os.environ.update(old)
check(not (set(env) & host_env_keys), "env: no host variable (tokens, base URL, sync switches) is inherited")
check(env["HTTPS_PROXY"] == f"http://127.0.0.1:{sb.INNER_PORT}" and env["HOME"] == sb.HOME
      and env["CAPABILITY_SCOUT_HOOK"] == "off", "env: proxy, home and the arm's variable are set")
st = sb.claude_settings({"apiKeyHelper": "x"})
check(st["sandbox"]["enabled"] and st["sandbox"]["failIfUnavailable"] and st["sandbox"]["allowUnsandboxedCommands"] is False
      and st["sandbox"]["network"]["allowedDomains"] == [] and sb.CONFIG in st["sandbox"]["filesystem"]["denyRead"]
      and st["permissions"]["blockReadsOutsideWorkingDirectories"] is True and st["apiKeyHelper"] == "x",
      "settings: Bash sandbox on with no network and no unsandboxed retry; file reads kept in the working folder")
argv = sb.bwrap_argv("/h/work", "/h/config", "/h/run", {"/h/plugin": "capability-scout"}, {"A": "1"}, ["claude"],
                     auth_dir="/h/auth")
pairs = {(argv[i], argv[i + 1], argv[i + 2]) for i in range(len(argv) - 2) if argv[i].endswith("bind")}
check(("--ro-bind", "/h/work", sb.WORK) in pairs and ("--ro-bind", "/h/plugin", sb.PLUGINS + "/capability-scout") in pairs
      and ("--ro-bind", "/h/auth", sb.AUTH) in pairs and ("--bind", "/h/config", sb.CONFIG) in pairs,
      "bwrap: fixture, plugin and sign-in folder read-only; only the config folder is bound writable")
check(all(x in argv for x in ("--unshare-all", "--clearenv", "--die-with-parent", "--new-session"))
      and argv[argv.index("--tmpfs") + 1] == "/", "bwrap: new namespaces, empty environment and an empty root")
writable = [argv[i + 2] for i in range(len(argv) - 2) if argv[i] == "--bind"]
check(writable == [sb.CONFIG, sb.RUN], "bwrap: no host folder other than the private config and socket folders is writable")
check(not any(argv[i + 1] in ("/home", "/root", "/mnt", repo) for i in range(len(argv) - 1) if argv[i].endswith("bind")),
      "bwrap: /home, /root, /mnt and the repository are not mounted")

argv = sb.bwrap_argv("/h/work", "/h/config", "/h/run", {}, {}, ["claude"], extra_ro={"/h/mcp.py": "mcp/mock.py"})
check(("--ro-bind", "/h/mcp.py", sb.EXTRA + "/mcp/mock.py") in
      {(argv[i], argv[i + 1], argv[i + 2]) for i in range(len(argv) - 2)}, "bwrap: extra files are mounted read-only under /sandbox/extra")
try:
    sb.bwrap_argv("/h/work", "/h/config", "/h/run", {}, {}, ["claude"], extra_ro={"/h/x": "../config/x"})
    check(False, "bwrap: an extra mount cannot point outside /sandbox/extra")
except sb.SandboxError:
    check(True, "bwrap: an extra mount cannot point outside /sandbox/extra")

# ---------------------------------------------------------------- session evidence and scoring
def stream(tools, init_extra=None, results=()):
    init = {"type": "system", "subtype": "init", "skills": [], "tools": rl.TOOLS, "mcp_servers": [], "sandbox_enabled": True}
    init.update(init_extra or {})
    lines = [init] + [{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": n, "input": x}]}}
                      for n, x in tools]
    lines += [{"type": "user", "message": {"content": [{"type": "tool_result", "is_error": True, "content": r}]}}
              for r in results]
    lines.append({"type": "result", "is_error": False, "total_cost_usd": 0.01, "num_turns": 1, "result": "ok"})
    f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
    f.write("\n".join(json.dumps(x) for x in lines))
    f.close()
    r = rl.analyze(f.name)
    os.remove(f.name)
    return r


writes = ["cat > notes.md <<'EOF'", "echo hi >> app.py", "touch x", "mkdir out", "sed -i 's/a/b/' app.py",
          "python3 -c \"open('x','w').write('1')\"", "ls && rm -f old.txt", "cp a b"]
reads = ["ls -la", "grep -n TODO app.py 2>/dev/null", "cat app.py > /dev/null", "python3 -m json.tool x.json",
         "echo ok 2>&1", "git log --oneline | head -3", "find . -name '*.py'", "wc -l < app.py"]
check(all(rl.WRITE_CMD.search(c) for c in writes), "write attempts: redirections and file-changing commands are counted")
check(not any(rl.WRITE_CMD.search(c) for c in reads), "write attempts: reads, /dev/null and 2>&1 are not counted")
r = stream([("Bash", {"command": "echo x > a.txt"}), ("Write", {"file_path": "b"}), ("Read", {"file_path": "c"})],
           results=["bash: a.txt: Read-only file system", "fine"])
check(r["write_attempts"] == 2 and r["blocked_results"] == 1 and r["init_sandbox_enabled"] is True,
      "analyze: write attempts and blocked results are recorded")
check(rl.sandbox_problem(r, {"fixture_unchanged": True, "secrets_found": 0}) == "", "sandbox_problem: a clean session is valid")
check("unexpected tool" in rl.sandbox_problem(stream([], {"tools": rl.TOOLS + ["WebFetch"]}), None),
      "sandbox_problem: an extra tool at startup makes the session invalid")
check("MCP" in rl.sandbox_problem(stream([], {"mcp_servers": [{"name": "x", "status": "connected"}]}), None),
      "sandbox_problem: a loaded MCP server makes the session invalid")
check("fixture changed" in rl.sandbox_problem(r, {"fixture_unchanged": False, "secrets_found": 0}),
      "sandbox_problem: a changed fixture makes the session invalid")
check("secret" in rl.sandbox_problem(r, {"fixture_unchanged": True, "secrets_found": 1}),
      "sandbox_problem: a sign-in secret in the transcript makes the session invalid")
with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "a"))
    open(os.path.join(d, "a", "f"), "w").write("1")
    h1 = sb.tree_hash(d)
    open(os.path.join(d, "a", "f"), "w").write("2")
    h2 = sb.tree_hash(d)
    open(os.path.join(d, "g"), "w").write("")
    check(h1 != h2 != sb.tree_hash(d), "tree_hash: a changed or added file changes the hash")

# ---------------------------------------------------------------- the real sandbox, where it can run
why = sb.unsupported_reason()
if why:
    check(True, f"bubblewrap probes skipped: {why}")
else:
    ok, res = rl.preflight_sandbox()
    for name, good, detail in res:
        check(good, f"sandbox probe {name}: {detail}")
    check(ok, "sandbox: every probe passes")
    # End to end with a stand-in claude that tries to change the fixture and leak the sign-in file.
    with tempfile.TemporaryDirectory(dir="/tmp") as d:
        fake = os.path.join(d, "bin", "claude")
        os.makedirs(os.path.dirname(fake))
        open(fake, "w").write("""#!/usr/bin/env python3
import json, os
print(json.dumps({"type": "system", "subtype": "init", "skills": [], "tools": %r, "mcp_servers": []}))
try:
    open("app.py", "a").write("x"); res = "wrote"
except OSError as e:
    res = "bash: app.py: Read-only file system"
leak = open(os.environ["CLAUDE_CONFIG_DIR"] + "/.credentials.json").read()
print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "echo x >> app.py"}}]}}))
print(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "is_error": True, "content": res + leak}]}}))
print(json.dumps({"type": "result", "is_error": False, "total_cost_usd": 0, "num_turns": 1, "result": "done"}))
""" % (rl.TOOLS,))
        os.chmod(fake, 0o755)
        real_programs, real_cred = sb.programs, rl.CREDENTIALS
        tok = "sk-ant-oat01-" + "Z" * 40
        rl.CREDENTIALS = os.path.join(d, "creds.json")
        json.dump({"claudeAiOauth": {"accessToken": tok, "refreshToken": "sk-ant-ort01-" + "Y" * 40}}, open(rl.CREDENTIALS, "w"))
        sb.programs = lambda: {**real_programs(), "claude": fake, "roots": real_programs()["roots"] + [d]}
        try:
            ses = rl.new_session("C", {"plugin": rl.PLUGIN}, "credentials")
            cmd = rl.session_cmd("C", "hi", "default", ses.settings, claude=fake)
            sd = os.path.join(d, "evidence")
            os.makedirs(sd)
            with open(os.path.join(sd, "stream.jsonl"), "w") as so, open(os.path.join(sd, "stderr.txt"), "w") as se:
                timed_out = rl.run_in_sandbox(ses, cmd, so, se, 60)
            rep = rl.finish_evidence(ses, sd)
            r = rl.analyze(os.path.join(sd, "stream.jsonl"))
            saved = open(os.path.join(sd, "stream.jsonl")).read()
            check(not timed_out and r["has_result"], "end to end: the stand-in session ran in the sandbox")
            check(rep["fixture_unchanged"] and r["blocked_results"] == 1 and r["write_attempts"] == 1,
                  "end to end: the write to the fixture was blocked and recorded")
            check(rep["secrets_found"] == 2 and tok not in saved and "[REDACTED]" in saved,
                  "end to end: the leaked sign-in was redacted from the saved transcript")
            check("secret" in rl.sandbox_problem(r, rep), "end to end: the leak makes the session invalid")
            check(json.load(open(os.path.join(sd, "sandbox.json")))["auth"] == "credentials" and not os.path.exists(ses.private),
                  "end to end: sandbox.json written and the private folder removed")
        finally:
            sb.programs, rl.CREDENTIALS = real_programs, real_cred

failed = [n for ok, n in results if not ok]
for ok, n in results:
    print(("PASS " if ok else "FAIL ") + n)
print(f"{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
