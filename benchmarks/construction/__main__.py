"""Run the five development pairs or evaluate both splits after a reviewed freeze."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from time import monotonic

from benchmarks import score as original
from benchmarks.ob2 import score
from benchmarks.score import canonical, read_json, require
from . import adapter


SANDBOX = ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"]
COMMAND = {"candidate": ["openbuild-mcp"], "baseline": ["construction-mcp", "--edition", "offline"]}


def git(*args, cwd=None):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()


def save(path, data):
    payload = (canonical(data) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(payload)
    return sha256(payload).hexdigest()


def pin(source, peer):
    require(source.is_dir() and Path(git("rev-parse", "--show-toplevel", cwd=source)).resolve()
            == source.resolve(), "missing Construction checkout")
    require(git("rev-parse", "HEAD", cwd=source) == peer["source"].split("/")[-1]
            and "git-tree:" + git("rev-parse", "HEAD^{tree}", cwd=source) == peer["digest"]
            and not git("status", "--porcelain", cwd=source), "wrong Construction checkout")


def install(side, root, source, peer, limit):
    start = monotonic()
    env = root / side
    python = env / "bin/python"

    def run(command, **options):
        return subprocess.run(command, check=True, capture_output=True,
                              timeout=limit - (monotonic() - start), **options).stdout

    def uv(*args):
        return run([*SANDBOX, shutil.which("uv"), "--offline", "--no-config", *args],
                   env={"PATH": "/usr/bin:/bin", "HOME": str(Path.home())})

    # Build from the verified tree, outside either working directory.
    project = Path.cwd()
    if side == "baseline":
        project = root / "source"
        project.mkdir()
        archive = run(["git", "archive", peer["source"].split("/")[-1]], cwd=source)
        run(["tar", "-x", "-C", project], input=archive)
    uv("venv", "--python", sys.executable, env)
    constraint = env / "build.txt"
    backend = "setuptools==84.2.1" if side == "baseline" else "uv_build==0.14.0"
    constraint.write_text(backend + "\n")
    uv("build", "--python", sys.executable, "--build-constraints", constraint,
       "--wheel", "--out-dir", root, project)
    prefix = "construction_mcp" if side == "baseline" else "openbuild_ontario"
    wheel, = root.glob(prefix + "-*.whl")
    if side == "candidate":
        deps = root / "requirements.txt"
        uv("export", "--locked", "--extra", "mcp", "--no-dev", "--no-emit-project",
           "--output-file", deps)
        uv("pip", "install", "--python", python, "--require-hashes", "-r", deps)
    uv("pip", "install", "--python", python, "--no-deps", wheel)
    packages = json.loads(uv("pip", "list", "--python", python, "--format", "json"))
    versions = {p["name"]: p["version"] for p in packages}
    if side == "baseline":
        require(versions == {"construction-mcp": peer["version"]}, "unexpected baseline install")
    else:
        require(versions["mcp"] == "1.30.0" and "jsonschema" in versions, "missing extra")
    digest = "sha256:" + sha256(wheel.read_bytes()).hexdigest()
    elapsed = monotonic() - start
    score.duration(elapsed, limit)
    return env, {"setup_seconds": elapsed, "packages": versions, "wheel": digest,
                 "artifact": peer["digest"] if side == "baseline" else digest,
                 "command": COMMAND[side], "backend": backend}


def probe(side, env, inputs, version, limit):
    requests = adapter.messages(side, inputs)
    payload = "".join(canonical(m) + "\n" for m in requests).encode()
    name, *args = COMMAND[side]
    start = monotonic()
    result = subprocess.run([*SANDBOX, env / "bin" / name, *args], env={}, cwd=env,
                            input=payload, capture_output=True, timeout=limit)
    elapsed = monotonic() - start
    score.duration(elapsed, limit)
    require(result.returncode == 0, f"server exit {result.returncode}")
    audit = f'construction-reference: call {requests[-1]["params"]["name"]}\n'
    require(result.stderr == (audit.encode() if side == "baseline" else b""), "unexpected stderr")
    reply, session = adapter.check_session(side, requests, result.stdout)
    status, details, values = adapter.observe(side, inputs, reply)
    return {"seconds": elapsed, "request": requests, "session": session, "values": values,
            "isError": reply["isError"], "observation": {
                "version": version, "inputs": inputs, "status": status, "details": details}}


def cases(peer, split):
    return [json.loads(line) for line in original.generate(peer, split)]


def check_event(side, event, case, run, manifest):
    peer = manifest["peers"]["construction"]
    version = peer["version"] if side == "baseline" else run["candidate"]
    require(event["request"] == adapter.messages(side, case["inputs"]), "request mismatch")
    name, release, count, required = adapter.SERVERS[side]
    session = event["session"]
    require(session["server"] == name and session["version"] == release
            and session["protocol"] == adapter.PROTOCOL and session["tools"] == count
            and session["matched"] == sorted(required) and len(session["wire_sha256"]) == 3,
            "missing session evidence")
    return score.cells(event["observation"], event, version, case, manifest, side)


def admission(path, run, manifest):
    require(path is not None, "missing freeze")
    freeze = read_json(path)
    for key in ("candidate", "registration", "environment", "limits", "peer"):
        require(freeze[key] == run[key], f"changed {key}")
    require(canonical(freeze["gates"]) == canonical(dict.fromkeys(original.GATES, True)),
            "unmet gate")
    for key in ("review", "permissions", "checks"):
        require(isinstance(freeze[key], str) and freeze[key].strip(), "missing review evidence")
    digest = freeze["development_sha256"]
    require(isinstance(digest, str) and len(digest) == 64, "missing development digest")
    dev = read_json(path.with_name("development.json"), digest)
    for key in ("candidate", "registration", "environment", "limits", "peer"):
        require(dev["run"][key] == run[key], "different development run")
    peer = manifest["peers"]["construction"]
    development = cases(peer, "development")
    original.fields(dev["events"], [c["id"] for c in development], "development split")
    for side in score.SIDES:
        setup = dev["setup"][side]
        score.duration(setup["setup_seconds"], run["limits"]["setup_seconds"])
        require(setup["command"] == COMMAND[side], "changed command")
        if side == "baseline":
            require(setup["artifact"] == peer["digest"], "changed baseline")
        for case in development:
            check_event(side, dev["events"][case["id"]][side], case, run, manifest)
    run.update({k: freeze[k] for k in ("review", "permissions", "checks", "gates", "development_sha256")})
    return dev["setup"]


def execute(folder, source, freeze, evaluate, manifest):
    require(not git("status", "--porcelain"), "clean checkout required")
    version = git("rev-parse", "HEAD")
    peer = manifest["peers"]["construction"]
    limits = manifest["limits"]
    environment = {"python": platform.python_version(), "platform": platform.platform(),
                   "uv": subprocess.check_output(["uv", "--version"], text=True).strip(),
                   "sandbox": SANDBOX, "server_env": {}}
    run = {"candidate": version, "registration": score.REGISTRATION, "environment": environment,
           "peer": "construction", "limits": limits, "clock": datetime.now(timezone.utc).isoformat(),
           "command": "python -m benchmarks.construction " + ("--report" if evaluate else "--development")}
    pin(source, peer)
    prior = admission(freeze, run, manifest) if evaluate else None
    save(folder / "start.json", run)
    evidence = {"run": run, "setup": {}, "events": {}}
    with tempfile.TemporaryDirectory() as tmp, (folder / "calls.jsonl").open("x") as log:
        def log_step(step):
            print(canonical(step), file=log, flush=True)

        environments = {}
        for side in score.SIDES:
            log_step({"install": side})
            env, setup = install(side, Path(tmp), source, peer, limits["setup_seconds"])
            environments[side] = env
            evidence["setup"][side] = setup
            log_step({side: setup})
            if prior:
                require(setup["packages"] == prior[side]["packages"], "changed dependencies")
        records = cases(peer, "development")
        if evaluate:
            records.extend(cases(peer, "reserved"))
        for case in records:
            key = case["id"]
            pair = evidence["events"][key] = {}
            for side in score.SIDES:
                log_step({"id": key, "side": side, "inputs": case["inputs"]})
                revision = peer["version"] if side == "baseline" else version
                event = probe(side, environments[side], case["inputs"], revision, limits["case_seconds"])
                pair[side] = event
                log_step(event)
                cells = check_event(side, event, case, run, manifest)
                if not evaluate:
                    print(key, side, cells)
    require(git("rev-parse", "HEAD") == version and not git("status", "--porcelain"),
            "changed checkout")
    if not evaluate:
        return "development", save(folder / "development.json", evidence)
    digest = save(folder / "report.json.evidence", evidence)
    rows = [{"id": key, "shared": True, **{s: pair[s]["observation"] for s in score.SIDES}}
            for key, pair in evidence["events"].items()]
    report = {"revision": "ob-2", "peer": "construction", "mode": "paired", "rows": rows,
              "candidate": version, "gates": run["gates"], "registration": score.REGISTRATION,
              "digest": peer["digest"], "evidence_sha256": digest}
    score.replay(manifest, report, evidence)
    return "report", save(folder / "report.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--development", action="store_true")
    mode.add_argument("--report", action="store_true")
    parser.add_argument("--freeze", type=Path, default=os.getenv("CONSTRUCTION_FREEZE"))
    parser.add_argument("--output", type=Path, default=os.getenv("CONSTRUCTION_OUTPUT"))
    args = parser.parse_args()
    manifest = score.corpus()
    folder = args.output or Path(tempfile.mkdtemp(prefix="construction-"))
    if args.output:
        folder.mkdir()
    print("output", folder, flush=True)
    try:
        source = Path(os.environ["CONSTRUCTION_DIR"]).resolve()
        print(*execute(folder, source, args.freeze, args.report, manifest))
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, IndexError,
            OverflowError, AttributeError, ImportError) as exc:
        reason = type(exc).__name__
        if type(exc) is ValueError and str(exc).startswith(("missing ", "wrong ", "RPC error")):
            reason = str(exc)
        if isinstance(exc, KeyError) and exc.args == ("CONSTRUCTION_DIR",):
            reason = "missing CONSTRUCTION_DIR"
        report = {"revision": "ob-2", "peer": "construction", "mode": "blocked",
                  "reason": f"All seven Construction pairs blocked. {reason}",
                  "retry": "Verify CONSTRUCTION_DIR at the frozen pin, inspect the last logged step, "
                           "restore prerequisites and review development before --report with "
                           "CONSTRUCTION_FREEZE and a fresh CONSTRUCTION_OUTPUT."}
        print("blocked", save(folder / "report.json", report), file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
