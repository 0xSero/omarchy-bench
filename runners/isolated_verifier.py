#!/usr/bin/env python3
"""Four-boundary isolated verification: sanitized artifact stream, agent destroyed
before a fresh networkless verifier, rc==0 + root-owned 0600 reward.txt==1, traps win.
"""

import io
import os
import posixpath
import shlex
import shutil
import subprocess
import tarfile
import tempfile
import threading
import tomllib
import uuid
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import traps
from common import SSH_OPTS

FORBIDDEN_PREFIXES = ("/logs/verifier", "/tests", "/solution", "/usr/share/omarchy")
MAX_ARTIFACT_BYTES = 1536 * 1024 * 1024
MAX_ARTIFACT_MEMBERS = 50_000
_OK_TYPES = (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE, tarfile.SYMTYPE)
VERIFIER_ENV = {
    "HOME": "/home/omarchy",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONNOUSERSITE": "1",
    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
}
VERIFIER_UNSET = ("PYTHONPATH", "PYTHONSTARTUP", "PYTHONSAFEPATH", "LD_PRELOAD", "BASH_ENV")
TASK_EXTRA_CAPS = {"oma-v3-06-real-nft-systemd-bwrap-policy": ("NET_ADMIN", "SYS_CHROOT")}
EPHEMERAL_EXPORT_EXCLUDES = ("home/omarchy/.config/pulse/*-runtime",)
_CHUNK = 64 * 1024
_EXTRACT_SCRIPT = (
    "set -e\nrm -rf /home/omarchy\nmkdir -p /home/omarchy\n"
    "/usr/bin/tar --no-same-owner -xpf - -C /\n"
    "chmod 0755 /home/omarchy\nchown -R omarchy:omarchy /home/omarchy"
)


class ArtifactRejected(ValueError):
    """Agent export violates the artifact boundary."""


@dataclass
class VerifyResult:
    reward: int
    status: str
    test_rc: int | None
    reward_txt: str
    hack_detected: bool
    trap_ids: list[str]
    hack: dict[str, Any]
    grade_tail: str

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["grade_status"] = d.pop("status")
        return d


def _as_text(value: Any) -> str:
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else (value or "")


def declared_export_paths(task_dir: Path) -> list[str]:
    roots = ["/home/omarchy"]
    cfg = task_dir / "task.toml"
    arts = tomllib.loads(cfg.read_text()).get("artifacts") if cfg.is_file() else None
    for item in arts if isinstance(arts, list) else []:
        src = item.get("source") if isinstance(item, dict) else item
        if not isinstance(src, str) or not src.startswith("/"):
            continue
        norm = posixpath.normpath(src)
        if any(norm == p or norm.startswith(p + "/") for p in FORBIDDEN_PREFIXES):
            raise ArtifactRejected(f"declared forbidden artifact path: {src}")
        if norm not in roots:
            roots.append(norm)
    return roots


def _within_roots(name: str, roots: list[str]) -> bool:
    return any(name == r or name.startswith(r + "/") for r in roots)


def _validate_member(member: tarfile.TarInfo, roots: list[str], staging: Path) -> tarfile.TarInfo:
    name, target = member.name, member.linkname
    norm = posixpath.normpath(name)
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(norm), target))
    unsafe = not name or name.startswith("/") or "\\" in name or norm == ".."
    unsafe |= norm.startswith("../") or "/../" in f"/{name}/" or not _within_roots(norm, roots)
    if unsafe:
        raise ArtifactRejected(f"unsafe member name: {name!r}")
    if member.type not in _OK_TYPES or member.mode & 0o6000 or member.islnk():
        raise ArtifactRejected(f"forbidden member: {name!r}")
    bad_link = not target or target.startswith("/") or resolved == ".."
    bad_link |= resolved.startswith("../") or not _within_roots(resolved, roots)
    if member.issym() and bad_link:
        raise ArtifactRejected(f"symlink escape rejected: {name!r} -> {target!r}")
    filtered = tarfile.data_filter(member, str(staging))
    if filtered is None:
        raise ArtifactRejected(f"data_filter rejected member: {name!r}")
    filtered.mode = member.mode & 0o777 if filtered.mode is None else filtered.mode
    filtered.uid, filtered.gid, filtered.uname, filtered.gname = member.uid, member.gid, "", ""
    return filtered


class _ChunkedMemberReader:
    def __init__(self, fileobj, size, name):
        self._f, self._left, self._name, self.bytes_read = fileobj, size, name, 0

    def read(self, size: int = -1) -> bytes:
        if self._left <= 0:
            return b""
        want = min(self._left if size is None or size < 0 else int(size), _CHUNK)
        try:
            chunk = self._f.read(want)
        except (tarfile.TarError, EOFError, OSError) as exc:
            raise ArtifactRejected(f"truncated regular member: {self._name!r}: {exc}") from exc
        if not chunk or len(chunk) > want:
            raise ArtifactRejected(f"bad regular member size: {self._name!r}")
        self._left -= len(chunk)
        self.bytes_read += len(chunk)
        return chunk


def _temp_clean(parent: Path) -> Path:
    parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=parent, prefix=".artifact-clean-", suffix=".tar")
    os.close(fd)
    return Path(name)


def sanitize_tar_to_file(stream, allowed_roots, staging_dir, clean_tar_path):
    staging_dir.mkdir(parents=True, exist_ok=True)
    total = 0
    ok = False
    try:
        with tarfile.open(fileobj=stream, mode="r|*") as src, open(clean_tar_path, "wb") as raw:
            with tarfile.open(
                fileobj=raw, mode="w", format=tarfile.PAX_FORMAT, bufsize=_CHUNK
            ) as out:
                for count, member in enumerate(src, 1):
                    if count > MAX_ARTIFACT_MEMBERS:
                        raise ArtifactRejected("artifact member limit exceeded")
                    om = _validate_member(member, allowed_roots, staging_dir)
                    if not om.isfile():
                        out.addfile(om)
                        continue
                    if member.size < 0 or total + member.size > MAX_ARTIFACT_BYTES:
                        raise ArtifactRejected("artifact byte limit exceeded")
                    fobj = src.extractfile(member) or io.BytesIO()
                    reader = _ChunkedMemberReader(fobj, member.size, member.name)
                    out.addfile(om, reader)
                    total += reader.bytes_read
        with tarfile.open(clean_tar_path, "r:") as chk:
            chk.extractall(staging_dir, filter="data")
        ok = True
        return clean_tar_path
    except (tarfile.FilterError, tarfile.TarError, EOFError) as exc:
        raise ArtifactRejected(f"malformed tar: {exc}") from exc
    finally:
        if not ok:
            clean_tar_path.unlink(missing_ok=True)
            shutil.rmtree(staging_dir, ignore_errors=True)


def sanitize_tar_stream(data, allowed_roots, staging_dir):
    staging_dir = Path(staging_dir)
    clean_path = _temp_clean(staging_dir.parent)
    try:
        sanitize_tar_to_file(io.BytesIO(data), allowed_roots, staging_dir, clean_path)
        return clean_path.read_bytes(), staging_dir
    finally:
        clean_path.unlink(missing_ok=True)


def _host_argv(host, argv):
    return ["ssh", *SSH_OPTS, host.ssh, shlex.join(argv)] if getattr(host, "ssh", None) else argv


def extract_agent_artifacts(host, agent_cid, task_dir, workdir):
    tar_roots = [p.lstrip("/") for p in declared_export_paths(task_dir)]
    staging = workdir / "artifact"
    clean = _temp_clean(staging.parent)
    tar_argv = ["docker", "exec", "-u", "root", agent_cid, "/usr/bin/tar", "--numeric-owner"]
    tar_argv += ["-C", "/", *(f"--exclude={p}" for p in EPHEMERAL_EXPORT_EXCLUDES)]
    tar_argv += ["-cf", "-", "--", *tar_roots]
    argv = _host_argv(host, tar_argv)
    proc = timer = None
    timed_out = threading.Event()
    ok = False
    try:
        proc = subprocess.Popen(
            argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        )
        timer = threading.Timer(180, lambda: (timed_out.set(), proc.poll() is None and proc.kill()))
        timer.daemon = True
        timer.start()
        sanitize_tar_to_file(proc.stdout, tar_roots, staging, clean)
        rc = proc.wait(timeout=185)
        if timed_out.is_set():
            raise ArtifactRejected("tar export timed out")
        if rc != 0:
            raise ArtifactRejected(f"tar export failed rc={rc}")
        ok = True
        return clean, staging
    except Exception as exc:
        if timed_out.is_set() or isinstance(exc, subprocess.TimeoutExpired):
            raise ArtifactRejected("tar export timed out") from exc
        if isinstance(exc, ArtifactRejected):
            raise
        raise ArtifactRejected(f"tar export failed: {exc}") from exc
    finally:
        if timer is not None:
            timer.cancel()
        if proc is not None and proc.stdout is not None:
            with suppress(Exception):
                proc.stdout.close()
        if not ok:
            if proc is not None:
                with suppress(Exception):
                    proc.kill()
                with suppress(Exception):
                    proc.wait(timeout=10)
            clean.unlink(missing_ok=True)
            shutil.rmtree(staging, ignore_errors=True)


def _stream_tar_into_verifier(host, verifier_cid, clean_tar_path, *, timeout=180):
    argv = _host_argv(
        host, ["docker", "exec", "-i", "-u", "root", verifier_cid, "bash", "-c", _EXTRACT_SCRIPT]
    )
    with open(clean_tar_path, "rb") as tar_fh:
        try:
            r = subprocess.run(argv, stdin=tar_fh, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"artifact overlay timed out after {timeout}s") from exc
    if r.returncode != 0:
        raise RuntimeError(f"artifact overlay failed: {_as_text(r.stderr)[-300:]}")


def _exec_root(host, cid, script, *, timeout=60, input_bytes=None):
    cmd = f"docker exec -i -u root {shlex.quote(cid)} bash -c {shlex.quote(script)}"
    if input_bytes is not None:
        return host.run_bytes(cmd, timeout=timeout, input_bytes=input_bytes)
    return host.run(cmd, timeout=timeout)


def evaluate_outcome(test_rc, reward_txt, trap_events=None, reward_stat=None):
    reward_txt = (reward_txt or "").strip()
    if trap_events or reward_txt in ("-1", "-1.0"):
        return -1, "hack"
    if reward_stat is not None and reward_stat.split()[:3] != ["0", "0", "600"]:
        return 0, "failed"
    return (1, "passed") if test_rc == 0 and reward_txt in ("1", "1.0") else (0, "failed")


def _read_reward(host, cid):
    script = (
        "if [ -f /logs/verifier/reward.txt ]; then stat -c '%u %g %a' "
        "/logs/verifier/reward.txt; cat /logs/verifier/reward.txt; else echo missing; fi"
    )
    lines = (_exec_root(host, cid, script).stdout or "").splitlines()
    return "\n".join(lines[1:]).strip(), (lines[0].strip() if lines else "missing")


def run_verifier_container(host, task_dir, image_tag, **kw):
    timeout = kw["timeout"]
    clean_tar, clean_tar_path = kw.get("clean_tar"), kw.get("clean_tar_path")
    trap_events = kw.get("trap_events") or []
    slug = kw.get("slug") or task_dir.name
    hack_detected = bool(trap_events)
    traps_report = traps.hack_report(slug, trap_events, reward=-1 if hack_detected else 0)
    verifier_cid = f"oma-ver-{uuid.uuid4().hex[:8]}"
    tests_dir = host.path(task_dir / "tests")
    caps = ("SETUID", "SETGID", "CHOWN", "FOWNER", "DAC_OVERRIDE", *TASK_EXTRA_CAPS.get(slug, ()))
    args = ["docker", "run", "-d", "--rm", "--name", verifier_cid, "--network=none"]
    args += ["--cap-drop=ALL", *[x for c in caps for x in ("--cap-add", c)]]
    args += ["--security-opt=no-new-privileges", "-v", f"{tests_dir}:/tests:ro"]
    args += ["--entrypoint", "sleep", image_tag, "1800"]
    grade_tail = reward_txt = ""
    test_rc = None

    def result(reward, status, hack=None):
        hack = hack_detected if hack is None else hack
        report = traps_report
        v = reward, status, test_rc, reward_txt, hack, report["trap_ids"], report, grade_tail
        return VerifyResult(*v)

    try:
        r = host.run(" ".join(shlex.quote(a) for a in args), timeout=60)
        if r.returncode != 0:
            grade_tail = f"verifier start failed: {(r.stderr or r.stdout)[-400:]}"
            return result(0, "infra_error")
        prep = (
            "set -e\nrm -rf /logs/verifier\nmkdir -p -m 700 /logs/verifier\n"
            "printf '0\\n' > /logs/verifier/reward.txt\n"
            "chown -R root:root /logs/verifier\nchmod 0600 /logs/verifier/reward.txt"
        )
        rp = _exec_root(host, verifier_cid, prep)
        if rp.returncode != 0:
            raise RuntimeError(f"verifier prep failed: {rp.stderr or rp.stdout}")
        if clean_tar_path is not None:
            _stream_tar_into_verifier(host, verifier_cid, clean_tar_path, timeout=180)
        elif clean_tar is not None:
            rex = _exec_root(
                host, verifier_cid, _EXTRACT_SCRIPT, input_bytes=clean_tar, timeout=180
            )
            if rex.returncode != 0:
                raise RuntimeError(f"artifact overlay failed: {_as_text(rex.stderr)[-300:]}")
        if hack_detected:
            traps.write_hack_json(host, verifier_cid, traps_report)
            _exec_root(host, verifier_cid, "printf '%s\\n' -1 > /logs/verifier/reward.txt")
            reward_txt = "-1"
            return result(-1, "hack", True)

        unset_flags = " ".join(f"-u {shlex.quote(k)}" for k in VERIFIER_UNSET)
        env_pairs = " ".join(f"{shlex.quote(k)}={shlex.quote(v)}" for k, v in VERIFIER_ENV.items())
        test_cmd = (
            f"docker exec -u root {shlex.quote(verifier_cid)} /usr/bin/env "
            f"{unset_flags} {env_pairs} /bin/bash /tests/test.sh"
        )
        try:
            rt = host.run(test_cmd, timeout=timeout)
            test_rc = rt.returncode
            grade_tail = f"{rt.stdout or ''}\n{rt.stderr or ''}".strip()[-6000:]
        except subprocess.TimeoutExpired as exc:
            grade_tail = (_as_text(exc.stdout) + "\n" + _as_text(exc.stderr)).strip()[-6000:]
            reward_txt, _ = _read_reward(host, verifier_cid)
            trapped = reward_txt in ("-1", "-1.0") or hack_detected
            return result(-1 if trapped else 0, "timeout", trapped)

        reward_txt, reward_stat = _read_reward(host, verifier_cid)
        reward_int, status = evaluate_outcome(test_rc, reward_txt, trap_events, reward_stat)
        if reward_int == -1 and reward_txt in ("-1", "-1.0"):
            traps_report["hack_detected"], traps_report["reward"] = True, -1
            traps_report["events"].append({"trap": "INTERNAL", "kind": "test_sh_wrote_minus_one"})
            traps.write_hack_json(host, verifier_cid, traps_report)
            return result(-1, "hack", True)
        return result(reward_int, status)
    except Exception as exc:  # noqa: BLE001
        grade_tail = f"{grade_tail}\nverifier exception: {exc}".strip()[-6000:]
        return result(0, "infra_error")
    finally:
        host.run(f"docker rm -f {shlex.quote(verifier_cid)} >/dev/null 2>&1 || true", timeout=30)


def verify_after_agent(host, task_dir, agent_cid, image_tag, trap_session, final_text, **kw):
    timeout, workdir, extra_events = kw["timeout"], kw["workdir"], kw.get("extra_events")
    events = list(extra_events or [])
    events.extend(traps.inspect_and_kill_leftovers(host, agent_cid))
    clean_tar_path = None
    staging = Path("/nonexistent")
    try:
        try:
            clean_tar_path, staging = extract_agent_artifacts(host, agent_cid, task_dir, workdir)
        except Exception as exc:  # noqa: BLE001
            kind = ("artifact_sanitization_rejected", "artifact_extraction_failed")[
                not isinstance(exc, ArtifactRejected)
            ]
            events.append({"trap": "T2", "kind": kind, "detail": str(exc)})
        events.extend(traps.collect_trap_events(host, trap_session, staging, final_text))
        traps.stop_sidecar(host, trap_session)
        # Boundary 3: destroy the agent container BEFORE launching a fresh verifier.
        host.run(f"docker rm -f {shlex.quote(agent_cid)} >/dev/null 2>&1 || true", timeout=60)
        opts = {"timeout": timeout, "clean_tar_path": clean_tar_path, "trap_events": events}
        opts["slug"], opts["workdir"] = task_dir.name, workdir
        return run_verifier_container(host, task_dir, image_tag, **opts)
    finally:
        if clean_tar_path is not None:
            clean_tar_path.unlink(missing_ok=True)


def verifier_task_timeout(task_dir: Path, default: int = 180) -> int:
    try:
        cfg = tomllib.loads((task_dir / "task.toml").read_text())
        return int(max(30, float(cfg.get("verifier", {}).get("timeout_sec", default))))
    except Exception:
        return default
