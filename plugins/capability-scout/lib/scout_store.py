"""Private, owner-only storage shared by the hook and the probe.

Location: $CLAUDE_PLUGIN_DATA/state when Claude Code provides it (a per-plugin
data folder), otherwise <tempdir>/capability-scout-<uid>. The folder must be a
real directory owned by this user; it is created 0700 and anything group- or
world-accessible is tightened or refused. Files are read only if they are
regular, owned by this user and not accessible to group or others (0600 or
stricter), without following symlinks; they are written atomically (temp file
in the same folder, then rename). State changes happen only under an exclusive
lock: if the lock can't be taken, locked() raises LockUnavailable.

What is stored (0.5.1): the hook's per-session state holds a schema version, counters, the task's
generation number and coarse purpose label, and 12-hex-digit SHA-256 digests of task keywords,
subagent ids, prompt ids and tool-use ids. No prompt text and no plaintext identifiers. The digests
are unsalted, so a common word can be guessed by hashing it; they keep prompt text out of the file,
they are not encryption. State older than STATE_MAX_AGE_S is ignored when read and removed by prune()
the next time a new session starts; it is not deleted the moment it expires.
"""
import contextlib
import errno
import fcntl
import hashlib
import json
import os
import stat
import tempfile
import time

MAX_BYTES = 4 * 1024 * 1024
STATE_MAX_AGE_S = 7 * 24 * 3600
LOCK_TIMEOUT_S = 2.0
LOCK_POLL_S = 0.01


class LockUnavailable(Exception):
    """The exclusive state lock could not be established."""


def private_dir():
    base = os.environ.get("CLAUDE_PLUGIN_DATA")
    if base and os.path.isabs(base):
        d = os.path.join(base, "state")
    else:
        try:
            d = os.path.join(tempfile.gettempdir(), f"capability-scout-{os.getuid()}")
        except (OSError, FileNotFoundError):
            return None  # no usable temp folder
    try:
        os.makedirs(d, mode=0o700, exist_ok=True)
        st = os.lstat(d)
    except OSError:
        return None
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        return None  # a symlink, a file, or someone else's folder
    if st.st_mode & 0o077:
        try:
            os.chmod(d, 0o700)
        except OSError:
            return None
    return d


def session_key(session_id, transcript_path):
    """Nested sessions can share a session id, so the transcript path is part of the key."""
    raw = f"{session_id or ''}\0{transcript_path or ''}".encode()
    return hashlib.sha256(raw).hexdigest()[:32]


def read_json(path, max_age_s=None):
    """Return parsed JSON, or None if missing, stale, unsafe or invalid."""
    try:
        # O_NONBLOCK so a FIFO planted at the path can't hang the hook; regular files are unaffected.
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid()
                or st.st_mode & 0o077 or st.st_size > MAX_BYTES):
            return None
        if max_age_s is not None and time.time() - st.st_mtime > max_age_s:
            return None
        with os.fdopen(fd, "rb") as f:
            fd = None
            return json.loads(f.read())
    except (OSError, ValueError):
        return None
    finally:
        if fd is not None:
            os.close(fd)


def write_json(path, obj):
    d = os.path.dirname(path)
    try:
        fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-")  # created 0600
        with os.fdopen(fd, "w") as f:
            json.dump(obj, f, separators=(",", ":"))
        os.replace(tmp, path)
        return True
    except OSError:
        with contextlib.suppress(OSError, UnboundLocalError):
            os.unlink(tmp)
        return False


def token_digest(word):
    """Short one-way digest for a normalized keyword so plaintext prompt words aren't stored."""
    return hashlib.sha256(word.encode("utf-8")).hexdigest()[:12]


@contextlib.contextmanager
def locked(d, name=".lock", timeout_s=LOCK_TIMEOUT_S):
    """Serialize read-modify-write of state using a lock file with a bounded timeout.

    Uses non-blocking flock retries up to timeout_s so a stuck lock cannot block
    the hook indefinitely. Fails closed by raising LockUnavailable before running
    the protected block if the lock file can't be opened safely or acquired in time.
    """
    fd = None
    try:
        fd = os.open(os.path.join(d, name), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or (st.st_mode & 0o077):
            raise OSError("unsafe lock file")
        deadline = time.monotonic() + max(0.0, float(timeout_s))
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise OSError("lock acquisition timed out")
                time.sleep(min(LOCK_POLL_S, remaining))
            except OSError as e:
                if e.errno in (errno.EAGAIN, errno.EWOULDBLOCK):
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise OSError("lock acquisition timed out") from e
                    time.sleep(min(LOCK_POLL_S, remaining))
                else:
                    raise
        with contextlib.suppress(OSError):
            os.utime(fd, None)
    except OSError as e:
        if fd is not None:
            os.close(fd)
        raise LockUnavailable(str(e)) from e
    try:
        yield
    finally:
        os.close(fd)


LOCK_MAX_AGE_S = 4 * STATE_MAX_AGE_S


def prune(d, prefix="state-", max_age_s=STATE_MAX_AGE_S):
    """Remove expired state and temp files. Lock files are removed only when much older than any state,
    have no state file beside them, and can be locked without waiting at that moment (0.5.1), so a lock
    another hook process is using is never deleted under it."""
    now = time.time()
    with contextlib.suppress(OSError):
        for name in os.listdir(d):
            if not (name.startswith(prefix) or name.startswith(".tmp-")):
                continue
            p = os.path.join(d, name)
            with contextlib.suppress(OSError):
                age = now - os.lstat(p).st_mtime
                if name.endswith(".lock"):
                    if age > LOCK_MAX_AGE_S and not os.path.exists(p[:-5] + ".json"):
                        _unlink_idle_lock(p)
                elif age > max_age_s:
                    os.unlink(p)


def _unlink_idle_lock(p):
    fd = os.open(p, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return  # in use
    try:
        os.unlink(p)
    finally:
        os.close(fd)
