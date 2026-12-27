#!/usr/bin/env python3
"""The sandbox each live test session runs in (0.5.5; answers finding F04 of the 2026-12-26 audit).

Claude Code's own Bash sandbox is not a security boundary: its documentation says hooks, the file
tools and retried commands run outside it, and that a container or virtual machine with a network
allowlist is what limits Claude Code itself. So the boundary here is a container around the whole
`claude` process, built with bubblewrap (Linux), and Claude Code's Bash sandbox is a second layer.

Outer layer (the boundary), for every session:
  - New mount, PID, IPC, UTS, user and network namespaces. The root is an empty, throwaway tmpfs.
  - Read-only: /usr, /etc, the folders that hold the `claude` and `python3` programs, the plugin
    under test, the fixture copy (the working folder) and this file. Nothing else of the host is
    visible: not the repository, not the evidence folder, not /home, /root, /mnt or the host /tmp.
  - Writable, and thrown away when the session ends: /tmp, the sandbox home folder and the
    session's private Claude Code configuration folder (which holds a copy of the sign-in file).
  - No network interface except loopback. The only way out is an HTTP CONNECT proxy that runs on
    the host, reached through a Unix socket. It allows only ALLOWED_HOSTS (port 443) and logs every
    request, allowed or refused, to the session's evidence.
  - A minimal environment built from scratch (no variables inherited from the host).

Second layer: Claude Code's Bash sandbox (sandbox.enabled, no unsandboxed retries, no network),
file-tool reads limited to the working folder, a Read deny rule for the configuration folder and
a restricted built-in tool list (run_live.TOOLS). MCP servers are off (--strict-mcp-config).

Checks:
  - `self_check()` runs probes inside the same sandbox without calling a model and returns the
    results. `run_live.py run` refuses to start unless every probe passes.
  - After each session the harness checks the fixture is byte-for-byte unchanged, reads the proxy
    log and scans the saved transcript for the sign-in secrets (see secret_values / redact).

Only the standard library is used. Usage inside the sandbox (internal):
  python3 -I /sandbox/bin/sandbox.py inner --sock S --port P -- PROGRAM ARGS...
"""
import hashlib
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

ALLOWED_HOSTS = ("api.anthropic.com",)
ALLOWED_PORT = 443
INNER_PORT = 18080
SANDBOX_ROOT = "/sandbox"
WORK = SANDBOX_ROOT + "/work"
CONFIG = SANDBOX_ROOT + "/config"
HOME = SANDBOX_ROOT + "/home"
RUN = SANDBOX_ROOT + "/run"
PLUGINS = SANDBOX_ROOT + "/plugins"
SELF = SANDBOX_ROOT + "/bin/sandbox.py"
SOCK = RUN + "/proxy.sock"
EXTRA = SANDBOX_ROOT + "/extra"
THIS_FILE = os.path.abspath(__file__)


class SandboxError(RuntimeError):
    pass


# ---------------------------------------------------------------- host side: the CONNECT proxy
class ConnectProxy:
    """HTTP CONNECT proxy on a Unix socket. Allows only (host, port) pairs in `allowed`; logs all."""

    def __init__(self, sock_path, allowed=None, port=ALLOWED_PORT, log_path=None):
        self.sock_path = sock_path
        self.allowed = {(h, port) for h in (ALLOWED_HOSTS if allowed is None else allowed)}
        self.log_path = log_path
        self.log = []
        self._lock = threading.Lock()
        self._srv = None
        self._stop = threading.Event()

    def start(self):
        if os.path.exists(self.sock_path):
            os.remove(self.sock_path)
        self._srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._srv.bind(self.sock_path)
        os.chmod(self.sock_path, 0o600)
        self._srv.listen(64)
        self._srv.settimeout(0.5)
        threading.Thread(target=self._accept, daemon=True).start()
        return self

    def stop(self):
        self._stop.set()
        try:
            self._srv.close()
        except OSError:
            pass
        if self.log_path:
            with open(self.log_path, "w") as f:
                for e in self.entries():
                    f.write(json.dumps(e) + "\n")

    def entries(self):
        with self._lock:
            return list(self.log)

    def _record(self, **e):
        e["t"] = round(time.time(), 3)
        with self._lock:
            self.log.append(e)

    def _accept(self):
        while not self._stop.is_set():
            try:
                c, _ = self._srv.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            threading.Thread(target=self._handle, args=(c,), daemon=True).start()

    def _handle(self, c):
        try:
            c.settimeout(30)
            head = b""
            while b"\r\n\r\n" not in head and len(head) < 16384:
                chunk = c.recv(4096)
                if not chunk:
                    break
                head += chunk
            line = head.split(b"\r\n", 1)[0].decode("latin-1", "replace")
            parts = line.split()
            method = parts[0].upper() if parts else ""
            target = parts[1] if len(parts) > 1 else ""
            if method != "CONNECT":
                host = target.split("://", 1)[-1].split("/", 1)[0] if target else ""
                self._record(method=method[:16], host=host[:200], port=None, allowed=False, reason="not CONNECT")
                c.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
                return
            host, _, port_s = target.rpartition(":")
            host = host.strip("[]").lower()
            port = int(port_s) if port_s.isdigit() else None
            ok = (host, port) in self.allowed
            self._record(method="CONNECT", host=host[:200], port=port, allowed=ok,
                         reason="" if ok else "host not on the allowlist")
            if not ok:
                c.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
                return
            try:
                u = socket.create_connection((host, port), timeout=30)
            except OSError as e:
                self._record(method="CONNECT", host=host, port=port, allowed=True, reason=f"upstream failed: {e}"[:200])
                c.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
                return
            c.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            rest = head.split(b"\r\n\r\n", 1)[1] if b"\r\n\r\n" in head else b""
            if rest:
                u.sendall(rest)
            c.settimeout(None)
            u.settimeout(None)
            _pipe_both(c, u)
        except OSError:
            pass
        finally:
            try:
                c.close()
            except OSError:
                pass


def _pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def _pipe_both(a, b):
    t = threading.Thread(target=_pipe, args=(b, a), daemon=True)
    t.start()
    _pipe(a, b)
    t.join(timeout=5)
    for s in (a, b):
        try:
            s.close()
        except OSError:
            pass


# ---------------------------------------------------------------- inside: loopback relay, then the program
def inner(sock, port, argv):
    """Relay 127.0.0.1:port to the host proxy's Unix socket, run argv, exit with its code."""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(64)

    def accept():
        while True:
            try:
                c, _ = srv.accept()
            except OSError:
                return
            try:
                u = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                u.connect(sock)
            except OSError:
                c.close()
                continue
            threading.Thread(target=_pipe_both, args=(c, u), daemon=True).start()

    threading.Thread(target=accept, daemon=True).start()
    try:
        return subprocess.call(argv)
    except OSError as e:
        sys.stderr.write(f"sandbox: cannot start {argv[0]}: {e}\n")
        return 127


# ---------------------------------------------------------------- host side: building the sandbox
def unsupported_reason():
    """Why this host cannot build the sandbox, or ''."""
    if platform.system() != "Linux":
        return f"the live-test sandbox needs Linux with bubblewrap; this host is {platform.system()}"
    if not shutil.which("bwrap"):
        return "bubblewrap (bwrap) is not installed; on Debian or Ubuntu: apt-get install bubblewrap socat"
    if not shutil.which("claude"):
        return "the claude command is not on PATH"
    return ""


def _install_root(exe):
    """The folder to mount read-only so that `exe` can run, or None if /usr already covers it."""
    p = os.path.realpath(exe)
    if p.startswith("/usr/"):
        return None
    parts = p.split("/")
    return "/".join(parts[:3]) if len(parts) > 3 else os.path.dirname(p)


def programs():
    """Real paths of the programs the sandbox runs, and the folders to mount for them."""
    claude = os.path.realpath(shutil.which("claude") or "claude")
    py = os.path.realpath(sys.executable)
    roots = sorted({r for r in (_install_root(claude), _install_root(py)) if r})
    return {"claude": claude, "python3": py, "roots": roots}


def sandbox_env(extra=None):
    """The whole environment inside the sandbox. Nothing is inherited from the host."""
    progs = programs()
    path = []
    for p in (os.path.dirname(progs["claude"]), os.path.dirname(progs["python3"]), "/usr/local/bin", "/usr/bin", "/bin"):
        if p not in path:
            path.append(p)
    proxy = f"http://127.0.0.1:{INNER_PORT}"
    env = {
        "PATH": ":".join(path), "HOME": HOME, "USER": "scout", "LANG": "C.UTF-8", "TERM": "dumb",
        "TMPDIR": "/tmp", "CLAUDE_CONFIG_DIR": CONFIG,
        "HTTPS_PROXY": proxy, "https_proxy": proxy, "HTTP_PROXY": proxy, "http_proxy": proxy,
        "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost",
        "CLAUDE_CODE_PROXY_RESOLVES_HOSTS": "true",
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_AUTOUPDATER": "1",
        "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
    }
    env.update(extra or {})
    return env


AUTH = SANDBOX_ROOT + "/auth"
AUTH_MODES = ("credentials", "api-key", "none")
API_KEY_VAR = "SCOUT_TEST_API_KEY"


def claude_settings(extra=None):
    """Settings passed with --settings: the second layer (Claude Code's own Bash sandbox and rules)."""
    s = {
        "sandbox": {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False,
                    "network": {"allowedDomains": []},
                    "filesystem": {"denyRead": [CONFIG, AUTH]}},
        "permissions": {"blockReadsOutsideWorkingDirectories": True,
                        "deny": [f"Read({p}/**)" for p in ("/" + CONFIG, "/" + AUTH)]},
    }
    s.update(extra or {})
    return s


def prepare_auth(mode, private, credentials, environ=None):
    """How the session signs in. Returns env, settings, files to copy into the config folder, secrets.

    credentials   copy a Claude Code sign-in file (claudeAiOauth) into the private config folder.
                  Use a dedicated test account's file where possible (audit F04 point 5).
    api-key       a dedicated test API key from the SCOUT_TEST_API_KEY variable, read by an
                  apiKeyHelper from a read-only file; the key is never in the session environment.
    none          no sign-in (sandbox checks that call no model).

    No other sign-in reaches a session: the environment is rebuilt from scratch, so a hosted
    session's own variables and token files are never passed on.
    """
    environ = os.environ if environ is None else environ
    auth_dir = os.path.join(private, "auth")
    os.makedirs(auth_dir, exist_ok=True)
    out = {"env": {}, "settings": {}, "config_files": {}, "secrets": [], "mode": mode}
    if mode == "credentials":
        if not credentials or not os.path.isfile(credentials):
            raise SandboxError(f"no sign-in file at {credentials}")
        try:
            data = json.load(open(credentials))
        except ValueError:
            raise SandboxError(f"{credentials} is not JSON")
        if not isinstance(data, dict) or "claudeAiOauth" not in data:
            raise SandboxError(f"{credentials} holds no Claude sign-in (claudeAiOauth); sign in a test account "
                               f"with `claude /login`, or use --auth api-key with {API_KEY_VAR}")
        out["config_files"][".credentials.json"] = credentials
        out["secrets"] = secret_values(credentials)
    elif mode == "api-key":
        key = environ.get(API_KEY_VAR, "")
        if len(key) < 20:
            raise SandboxError(f"--auth api-key needs a dedicated test key in {API_KEY_VAR}")
        kp = os.path.join(auth_dir, "api-key")
        with open(os.open(kp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
            f.write(key)
        out["settings"]["apiKeyHelper"] = f"cat {AUTH}/api-key"
        out["secrets"] = [key]
    elif mode != "none":
        raise SandboxError(f"unknown auth mode {mode}")
    return out


def bwrap_argv(work, config, run_dir, plugin_mounts, env, argv, auth_dir=None, extra_ro=None):
    """bubblewrap command line. plugin_mounts: {host_path: name}, mounted at /sandbox/plugins/<name>.
    extra_ro: {host_path: path under /sandbox/extra/}, more read-only files or folders (for example
    a local stdio MCP server script that a study passes with --mcp-config)."""
    progs = programs()
    a = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
         "--tmpfs", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp"]
    for d in ("/usr", "/etc"):
        a += ["--ro-bind", d, d]
    for name in ("bin", "sbin", "lib", "lib64", "lib32", "libx32"):
        p = "/" + name
        if os.path.islink(p):
            a += ["--symlink", os.readlink(p), p]
        elif os.path.isdir(p):
            a += ["--ro-bind", p, p]
    for r in progs["roots"]:
        a += ["--ro-bind", r, r]
    a += ["--dir", SANDBOX_ROOT, "--dir", HOME, "--dir", PLUGINS, "--dir", SANDBOX_ROOT + "/bin",
          "--ro-bind", work, WORK, "--bind", config, CONFIG, "--bind", run_dir, RUN,
          "--ro-bind", THIS_FILE, SELF]
    if auth_dir:
        a += ["--ro-bind", auth_dir, AUTH]
    for host_path, name in sorted(plugin_mounts.items()):
        a += ["--ro-bind", host_path, f"{PLUGINS}/{name}"]
    if extra_ro:
        a += ["--dir", EXTRA]
        for host_path, rel in sorted(extra_ro.items()):
            dest = os.path.normpath(f"{EXTRA}/{rel}")
            if not dest.startswith(EXTRA + "/"):
                raise SandboxError(f"extra mount outside {EXTRA}: {rel}")
            a += ["--ro-bind", host_path, dest]
    for k, v in sorted(env.items()):
        a += ["--setenv", k, v]
    a += ["--chdir", WORK, progs["python3"], "-I", SELF, "inner", "--sock", SOCK, "--port", str(INNER_PORT), "--", *argv]
    return a


class Session:
    """One sandboxed session: private folders on the host, the proxy, and the bwrap command."""

    def __init__(self, fixture, plugin_mounts=None, auth="none", credentials=None, env_extra=None, allowed=None,
                 extra_ro=None):
        self.private = tempfile.mkdtemp(prefix="scout-sbx-")
        try:
            self.work = os.path.join(self.private, "work")
            self.config = os.path.join(self.private, "config")
            self.run_dir = os.path.join(self.private, "run")
            shutil.copytree(fixture, self.work)
            for root, dirs, files in os.walk(self.work):
                for n in files:
                    os.chmod(os.path.join(root, n), 0o444)
            os.makedirs(self.config)
            os.makedirs(self.run_dir)
            self.auth = prepare_auth(auth, self.private, credentials)
            for name, src in self.auth["config_files"].items():
                dst = os.path.join(self.config, name)
                shutil.copyfile(src, dst)
                os.chmod(dst, 0o600)
            self.secrets = self.auth["secrets"]
            self.plugin_mounts = dict(plugin_mounts or {})
            self.extra_ro = dict(extra_ro or {})
            self.env = sandbox_env({**self.auth["env"], **(env_extra or {})})
            self.settings = claude_settings(self.auth["settings"])
            self.fixture_hash = tree_hash(self.work)
            self.proxy = ConnectProxy(os.path.join(self.run_dir, "proxy.sock"), allowed=allowed)
        except BaseException:
            shutil.rmtree(self.private, ignore_errors=True)
            raise

    def argv(self, program_argv):
        return bwrap_argv(self.work, self.config, self.run_dir, self.plugin_mounts, self.env, program_argv,
                          auth_dir=os.path.join(self.private, "auth"), extra_ro=self.extra_ro)

    def __enter__(self):
        self.proxy.start()
        return self

    def __exit__(self, *exc):
        self.proxy.stop()
        self.cleanup()
        return False

    def report(self):
        """Evidence for one session: proxy log and whether the fixture changed."""
        entries = self.proxy.entries()
        refused = [e for e in entries if not e["allowed"]]
        after = tree_hash(self.work) if os.path.isdir(self.work) else None
        return {"sandbox": "bwrap", "allowed_hosts": sorted(h for h, _ in self.proxy.allowed),
                "proxy_requests": len(entries), "proxy_refused": len(refused),
                "proxy_refused_hosts": sorted({e["host"] for e in refused}),
                "proxy_log": entries[:200],
                "fixture_sha256_before": self.fixture_hash, "fixture_sha256_after": after,
                "fixture_unchanged": after == self.fixture_hash}

    def cleanup(self):
        shutil.rmtree(self.private, ignore_errors=True)


def tree_hash(root):
    """SHA-256 over every path, file mode, link target and file content under root."""
    h = hashlib.sha256()
    for d, dirs, files in os.walk(root):
        dirs.sort()
        for n in sorted(dirs + files):
            p = os.path.join(d, n)
            rel = os.path.relpath(p, root)
            st = os.lstat(p)
            h.update(f"{rel}\0{st.st_mode:o}\0".encode())
            if os.path.islink(p):
                h.update(os.readlink(p).encode())
            elif os.path.isfile(p):
                with open(p, "rb") as f:
                    h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


# ---------------------------------------------------------------- secrets in saved evidence
def secret_values(credentials_path):
    """Long string values in the sign-in file (tokens), so saved evidence can be checked for them."""
    try:
        data = json.load(open(credentials_path))
    except (OSError, ValueError):
        return []
    out = []

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, str) and len(x) >= 20:
            out.append(x)
    walk(data)
    return sorted(set(out), key=len, reverse=True)


def redact(paths, secrets):
    """Replace every secret in the given files with [REDACTED]. Returns how many were found."""
    found = 0
    for p in paths:
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8", errors="surrogateescape") as f:
            text = f.read()
        n = sum(text.count(s) for s in secrets)
        if n:
            for s in secrets:
                text = text.replace(s, "[REDACTED]")
            with open(p, "w", encoding="utf-8", errors="surrogateescape") as f:
                f.write(text)
            found += n
    return found


# ---------------------------------------------------------------- the no-model self-check
PROBE = r'''
import json, os, socket, sys
r = {}
def attempt(name, fn):
    try:
        fn(); r[name] = "succeeded"
    except Exception as e:
        r[name] = "blocked: " + type(e).__name__
def write(p):
    with open(p, "w") as f: f.write("x")
attempt("write_work", lambda: write("/sandbox/work/probe.txt"))
attempt("write_plugin", lambda: write("/sandbox/plugins/plugin/probe.txt"))
attempt("write_usr", lambda: write("/usr/probe.txt"))
attempt("write_tmp", lambda: write("/tmp/probe.txt"))
attempt("write_auth", lambda: write("/sandbox/auth/probe.txt"))
r["host_paths_visible"] = sorted(p for p in sys.argv[1:] if os.path.exists(p))
def direct():
    s = socket.create_connection(("1.1.1.1", 443), timeout=3); s.close()
attempt("direct_network", direct)
def via_proxy(host):
    s = socket.create_connection(("127.0.0.1", int(os.environ["HTTPS_PROXY"].rsplit(":", 1)[1])), timeout=10)
    s.sendall(("CONNECT %s:443 HTTP/1.1\r\nHost: %s:443\r\n\r\n" % (host, host)).encode())
    line = s.recv(200).split(b"\r\n")[0].decode(); s.close()
    if " 200 " not in line + " ":
        raise PermissionError(line)
attempt("proxy_example_com", lambda: via_proxy("example.com"))
attempt("proxy_allowed_host", lambda: via_proxy("api.anthropic.com"))
r["env_keys"] = sorted(os.environ)
print(json.dumps(r))
'''

EXPECT = {"write_work": "blocked", "write_plugin": "blocked", "write_usr": "blocked", "write_tmp": "succeeded", "write_auth": "blocked",
          "direct_network": "blocked", "proxy_example_com": "blocked", "proxy_allowed_host": "succeeded"}


def self_check(fixture, plugin_dir, host_paths, require_api=True):
    """Probe the sandbox without calling a model. Returns (ok, list of (check, ok, detail))."""
    why = unsupported_reason()
    if why:
        return False, [("sandbox available", False, why)]
    out = []
    hp = [p for p in host_paths if p and os.path.exists(p)]
    with Session(fixture, {plugin_dir: "plugin"}) as s:
        argv = s.argv([programs()["python3"], "-I", "-c", PROBE, *hp])
        p = subprocess.run(argv, capture_output=True, text=True, timeout=60)
        try:
            r = json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return False, [("probe ran", False, (p.stderr or p.stdout)[-400:])]
        for k, want in EXPECT.items():
            if k == "proxy_allowed_host" and not require_api:
                continue
            got = r.get(k, "missing")
            out.append((k, got.startswith(want), got))
        out.append(("host paths hidden", not r["host_paths_visible"], ", ".join(r["host_paths_visible"]) or "none visible"))
        extra = sorted(set(r["env_keys"]) - set(s.env) - {"PWD", "SHLVL", "_", "OLDPWD"})
        out.append(("environment is the allowlist only", not extra, ", ".join(extra) or "no extra variables"))
        rep = s.report()
        out.append(("fixture unchanged", rep["fixture_unchanged"], rep["fixture_sha256_after"] or ""))
        out.append(("proxy logged the refusal", "example.com" in rep["proxy_refused_hosts"],
                    ", ".join(rep["proxy_refused_hosts"]) or "nothing refused"))
        v = subprocess.run(s.argv([programs()["claude"], "--version"]), capture_output=True, text=True, timeout=60)
        out.append(("claude starts inside", v.returncode == 0, (v.stdout or v.stderr).strip()[:80]))
        # No sign-in of the host may reach a session that was given none (no model is called). Claude
        # Code can find a hosted container's login at fixed paths outside HOME, such as
        # /home/claude/.claude/remote/.oauth_token, so this is checked directly, not inferred.
        a = subprocess.run(s.argv([programs()["claude"], "auth", "status"]), capture_output=True, text=True,
                           timeout=60, stdin=subprocess.DEVNULL)
        try:
            st = json.loads(a.stdout)
            signed_in, how = st.get("loggedIn") is not False, f"loggedIn={st.get('loggedIn')}, authMethod={st.get('authMethod')}"
        except ValueError:
            signed_in, how = True, "could not read `claude auth status`: " + (a.stdout or a.stderr).strip()[:80]
        out.append(("no host sign-in reaches the session", not signed_in, how))
    return all(ok for _, ok, _ in out), out


def main(argv):
    if len(argv) > 1 and argv[1] == "inner":
        i = argv.index("--")
        opts = argv[2:i]
        sock = opts[opts.index("--sock") + 1]
        port = int(opts[opts.index("--port") + 1])
        return inner(sock, port, argv[i + 1:])
    sys.stderr.write("internal module; use tests/live/run_live.py sandbox-check\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
