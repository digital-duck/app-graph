"""A Python component's tests in an image of its own, when it pins dependencies the shared image does not have.

The shared `appgraph-verify:py3.12` carries what the example apps need, unpinned. fief pins 38 packages (fastapi 0.115,
pydantic 2.9, jwcrypto, dramatiq, ...); installing them into the shared image would move the other apps' versions. So a
component graph may name a requirements file in its output folder, `test_requirements: requirements-test.txt`, and its
tests run in `appgraph-verify-py:<hash of that file>`, built once on top of the shared image (the network is used for
the build and only there). The run is node_image's: no network, read-only root, /tmp a tmpfs, no capabilities, caps on
memory, CPU and processes; the project arrives on stdin and the shared image's run_tests.py runs it.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import uuid
from pathlib import Path

from . import verify

BASE = "appgraph-verify:py3.12"
PREFIX = "appgraph-verify-py"


def base_id() -> str:
    """The shared image's id: a rebuilt base (a new run_tests.py, say) gives every derived image a new tag."""
    done = subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", BASE], capture_output=True, text=True, timeout=60)
    return done.stdout.strip() or BASE


def image_tag(requirements: str) -> str:
    return f"{PREFIX}:{hashlib.sha256((base_id() + chr(0) + requirements).encode('utf-8')).hexdigest()[:12]}"


def ensure_image(requirements: str, timeout: float = 1800) -> str:
    """The image for these requirements, built if missing. Raises RuntimeError with docker's output on failure."""
    tag = image_tag(requirements)
    if subprocess.run(["docker", "image", "inspect", tag], capture_output=True, timeout=60).returncode == 0:
        return tag
    with tempfile.TemporaryDirectory(prefix="appgraph-py-") as ctx:
        Path(ctx, "requirements.txt").write_text(requirements)
        Path(ctx, "Dockerfile").write_text(f"FROM {BASE}\nCOPY requirements.txt /deps/requirements.txt\n"
                                           "RUN pip install --no-cache-dir -r /deps/requirements.txt\n")
        done = subprocess.run(["docker", "build", "-q", "-t", tag, ctx], capture_output=True, text=True, timeout=timeout)
    if done.returncode != 0:
        raise RuntimeError(f"building {tag} failed: {(done.stdout + done.stderr)[-2000:]}")
    return tag


def run_in_image(tag: str, payload: dict, *, memory_mb: int = 4096, cpus: int = 2, pids: int = 512, timeout: float = 1200) -> dict:
    name = f"appgraph-test-{uuid.uuid4().hex[:10]}"
    argv = ["docker", "run", "--rm", "-i", "--name", name, "--network", "none", "--read-only", "--tmpfs", "/tmp:exec",
            "-e", "TMPDIR=/tmp", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--pids-limit", str(pids),
            "--memory", f"{memory_mb}m", "--cpus", str(cpus), tag, "python", "/usr/local/bin/appgraph-run-tests"]
    try:
        done = subprocess.run(argv, input=json.dumps(payload), capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=60, check=False)
        return {"passed": 0, "failed": 0, "returncode": -1, "collected": 0, "no_tests": False, "output": f"tests timed out after {timeout}s"}
    lines = [ln for ln in done.stdout.splitlines() if ln.strip().startswith("{")]
    if not lines:
        return {"passed": 0, "failed": 0, "returncode": done.returncode, "collected": 0, "no_tests": False,
                "output": f"test container gave no result: {(done.stdout + done.stderr)[-2000:]}"}
    return json.loads(lines[0])


def run_component_tests(output_dir: str | Path, requirements_file: str, files: dict[str, str], tech_profile: str,
                        tests: list[str]) -> dict:
    req = Path(output_dir) / requirements_file
    if not req.is_file():
        return verify.no_tests(f"No {requirements_file} under {output_dir}: the graph's test_requirements names it.", 4)
    return run_in_image(ensure_image(req.read_text()), {"files": files, "tech_profile": tech_profile, "tests": tests})
