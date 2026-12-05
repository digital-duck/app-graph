"""A TypeScript (Vue or Expo) component's tests and build in a container (decision 5): one image per lockfile, then a run with no network.

GraphLang's `container:` takes a fixed image, but a Vue component's dependencies are its scaffold's package-lock.json, and
graph-code's apps use two generations of it (Vite 5 + Vitest 1, Vite 8 + Vitest 4). So this step runs docker itself:

1. `appgraph-verify-node:<lock hash>` is built once: node:22, `npm ci` from the scaffold's package.json and lockfile only
   (no generated code is in the build; the network is used here and only here).
2. The tests run in it with GraphLang's own isolation (no network, read-only root, /tmp a tmpfs, no capabilities,
   memory/CPU/process caps); the project arrives on stdin as JSON and is written to /tmp/project, whose node_modules links
   each installed package (Vitest writes its cache inside node_modules, so the folder itself must be writable).

Under Docker Desktop nothing is mounted (a mount outside the home folder hangs), so this works from any folder.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import uuid
from pathlib import Path

from . import verify

BASE = "node:22-bookworm-slim"
PREFIX = "appgraph-verify-node"
DOCKERFILE = f"""FROM {BASE}
WORKDIR /deps
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund && npm cache clean --force
"""
# Runs in the container: write the project from stdin, link the dependencies, run the suite.
RUN_SCRIPT = r"""set -e
mkdir -p /tmp/project && cd /tmp/project
node -e 'const fs=require("fs"),p=require("path"); const f=JSON.parse(fs.readFileSync(0,"utf8"));
for (const [k,v] of Object.entries(f)) { const r=p.normalize(k); if (r.startsWith("..")||p.isAbsolute(r)) throw new Error("unsafe path "+k);
fs.mkdirSync(p.dirname(r),{recursive:true}); fs.writeFileSync(r,v); }'
mkdir -p node_modules && for d in /deps/node_modules/* /deps/node_modules/.bin; do [ -e "node_modules/$(basename "$d")" ] || ln -s "$d" node_modules/; done
set +e
HOME=/tmp npm test 2>&1
code=$?
if [ $code -eq 0 ]; then echo "__build"; HOME=/tmp npm run build --if-present 2>&1; code=$?; fi
echo "__exit=$code"
"""


def image_tag(package_json: str, lock: str) -> str:
    digest = hashlib.sha256((package_json + "\0" + lock).encode("utf-8")).hexdigest()[:12]
    return f"{PREFIX}:{digest}"


def image_exists(tag: str) -> bool:
    return subprocess.run(["docker", "image", "inspect", tag], capture_output=True, timeout=60).returncode == 0


def ensure_image(package_json: str, lock: str, timeout: float = 900) -> str:
    """The image for this lockfile, built if missing. The build context is a temporary folder (sent to the daemon, not
    mounted). Raises RuntimeError with docker's output when the build fails."""
    tag = image_tag(package_json, lock)
    if image_exists(tag):
        return tag
    with tempfile.TemporaryDirectory(prefix="appgraph-node-") as ctx:
        Path(ctx, "Dockerfile").write_text(DOCKERFILE)
        Path(ctx, "package.json").write_text(package_json)
        Path(ctx, "package-lock.json").write_text(lock)
        done = subprocess.run(["docker", "build", "-q", "-t", tag, ctx], capture_output=True, text=True, timeout=timeout)
    if done.returncode != 0:
        raise RuntimeError(f"building {tag} failed: {(done.stdout + done.stderr)[-2000:]}")
    return tag


def run_in_image(tag: str, files: dict[str, str], *, memory_mb: int = 2048, cpus: int = 2, pids: int = 512, timeout: float = 600) -> dict:
    """Run `npm test`, then `npm run build` if the suite passed, on the project in the image; the result has test_status's keys."""
    name = f"appgraph-test-{uuid.uuid4().hex[:10]}"
    argv = ["docker", "run", "--rm", "-i", "--name", name, "--network", "none", "--read-only", "--tmpfs", "/tmp:exec",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--pids-limit", str(pids),
            "--memory", f"{memory_mb}m", "--cpus", str(cpus), tag, "sh", "-c", RUN_SCRIPT]
    try:
        done = subprocess.run(argv, input=json.dumps(files), capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=60, check=False)
        return {"passed": 0, "failed": 0, "returncode": -1, "collected": 0, "no_tests": False, "output": f"tests timed out after {timeout}s"}
    out = done.stdout + done.stderr
    code = done.returncode
    if (marker := out.rfind("__exit=")) != -1:
        try:
            code = int(out[marker + 7:].split()[0])
        except (ValueError, IndexError):
            pass
        out = out[:marker]
    return parse_run_output(out, code)


def parse_run_output(out: str, code: int) -> dict:
    """The counts come from the suite; when it passed and `npm run build` (the type check) then failed, the output is the
    build's alone, so that a passing spec's name in the test log does not pick the node to repair."""
    tests, _, build = out.partition("__build\n")
    result = verify.parse_test_output(tests, code)
    if build and code != 0:
        result["output"] = "npm run build failed (the tests passed):\n" + _build_excerpt(build)
    return result


def _build_excerpt(build: str, limit: int = 2900) -> str:
    """vue-tsc lists src/ errors first and explains each in long indented lines: keep the error lines, from the start.
    Any other build failure (vite's) ends with its cause."""
    errors = [line for line in build.splitlines() if ": error TS" in line]
    return "\n".join(line[:400] for line in errors)[:limit] if errors else build[-limit:]


def run_component_tests(output_dir: str | Path, files: dict[str, str]) -> dict:
    """The whole step: no package.json or lockfile is "no tests"; otherwise build (once) and run."""
    root = Path(output_dir)
    pkg, lock = root / "package.json", root / "package-lock.json"
    if not pkg.is_file():
        return verify.no_tests(f"No package.json under {root} — nothing to verify.", 254)
    if not lock.is_file():
        return verify.no_tests(f"No package-lock.json under {root}: run `npm install` there once so the test image can be built.", 254)
    tag = ensure_image(pkg.read_text(), lock.read_text())
    return run_in_image(tag, files)
