"""Fresh installed MCP sessions for the round two registration."""

from datetime import datetime, timezone
import os
import platform
import subprocess
import tempfile
from pathlib import Path
from time import monotonic

from benchmarks.construction import __main__ as prior
from benchmarks.construction.adapter import SERVERS, PROTOCOL, check_session
from benchmarks.ob2 import score
from benchmarks.score import canonical, fields, read_json, require
from . import adapter, registration


def environment():
    return {"python": platform.python_version(), "platform": platform.platform(),
            "uv": subprocess.check_output(["uv", "--version"], text=True).strip(),
            "sandbox": prior.SANDBOX, "server_env": {}}


def start(command, manifest):
    require(not prior.git("status", "--porcelain"), "clean checkout required")
    return {"candidate": prior.git("rev-parse", "HEAD"), "peer": "construction",
            "round": registration.ROUND, "registration": score.REGISTRATION,
            "limits": manifest["limits"], "environment": environment(),
            "clock": datetime.now(timezone.utc).isoformat(),
            "command": "python -m benchmarks.construction.v2 " + command}


def probe(side, env, x, version, limit):
    requests = adapter.messages(side, x)
    payload = "".join(canonical(m) + "\n" for m in requests).encode()
    name, *args = prior.COMMAND[side]
    before = monotonic()
    result = subprocess.run([*prior.SANDBOX, env / "bin" / name, *args], env={}, cwd=env,
                            input=payload, capture_output=True, timeout=limit)
    elapsed = monotonic() - before
    score.duration(elapsed, limit)
    require(result.returncode == 0, "abnormal process exit")
    audit = f'construction-reference: call {requests[-1]["params"]["name"]}\n'
    require(result.stderr == (audit.encode() if side == "baseline" else b""), "unexpected stderr")
    reply, session = check_session(side, requests, result.stdout)
    status, details, values = adapter.observe(side, x, reply)
    return {"seconds": elapsed, "request": requests, "session": session, "values": values,
            "isError": reply["isError"], "observation": {
                "version": version, "inputs": x, "status": status, "details": details}}


def collect(folder, run, manifest, requests, previous=None):
    peer = manifest["peers"]["construction"]
    source = Path(os.environ["CONSTRUCTION_DIR"]).resolve()
    prior.pin(source, peer)
    prior.save(folder / "start.json", run)
    limits = manifest["limits"]
    evidence = {"run": run, "setup": {}, "events": {}}
    with tempfile.TemporaryDirectory() as tmp, (folder / "calls.jsonl").open("x") as log:
        def record(entry):
            print(canonical(entry), file=log, flush=True)

        environments = {}
        for side in score.SIDES:
            record({"install": side})
            env, setup = prior.install(side, Path(tmp), source, peer, limits["setup_seconds"])
            environments[side] = env
            evidence["setup"][side] = setup
            record({side: setup})
            if previous:
                for key in ("packages", "backend", "command"):
                    require(setup[key] == previous[side][key], "changed installation")
        for key, x in requests.items():
            pair = evidence["events"][key] = {}
            for side in score.SIDES:
                record({"id": key, "side": side, "inputs": x})
                version = peer["version"] if side == "baseline" else run["candidate"]
                event = probe(side, environments[side], x, version, limits["case_seconds"])
                record(event)
                pair[side] = event
    require(prior.git("rev-parse", "HEAD") == run["candidate"]
            and not prior.git("status", "--porcelain"), "changed checkout")
    return evidence


def validate(evidence, manifest, *, development):
    run, setup, events = (evidence[k] for k in ("run", "setup", "events"))
    peer = manifest["peers"]["construction"]
    require(run["round"] == registration.ROUND and run["registration"] == score.REGISTRATION
            and run["limits"] == manifest["limits"] and run["peer"] == "construction",
            "wrong registration")
    fields(setup, score.SIDES, "setup")
    for side in score.SIDES:
        score.duration(setup[side]["setup_seconds"], manifest["limits"]["setup_seconds"])
        require(setup[side]["command"] == prior.COMMAND[side], "wrong command")
    require(setup["baseline"]["artifact"] == peer["digest"], "wrong pin")
    cases = {c["id"]: c for c in peer["cases"] if not development or c["split"] == "development"}
    requests = registration.probes(peer) if development else {k: c["inputs"] for k, c in cases.items()}
    fields(events, requests, "events")
    for key, x in requests.items():
        fields(events[key], score.SIDES, "pair")
        for side, event in events[key].items():
            version = peer["version"] if side == "baseline" else run["candidate"]
            require(canonical(event["request"]) == canonical(adapter.messages(side, x)),
                    "request mismatch")
            session = event["session"]
            name, release, count, matched = SERVERS[side]
            require(session["server"] == name and session["version"] == release
                    and session["protocol"] == PROTOCOL and session["tools"] == count
                    and session["matched"] == sorted(matched)
                    and len(session["wire_sha256"]) == len(session["bytes"]) == 3,
                    "incomplete session")
            obs = event["observation"]
            require(obs["version"] == version and canonical(obs["inputs"]) == canonical(x)
                    and event["values"] and obs["status"] in {"ok", "reject", "clarify"}
                    and event["isError"] is (obs["status"] == "reject"), "invalid observation")
            score.duration(event["seconds"], manifest["limits"]["case_seconds"])
            if key in cases:
                score.cells(obs, event, version, cases[key], manifest, side)


def check_log(folder, evidence, keys):
    require(read_json(folder / "start.json") == evidence["run"], "start mismatch")
    entries = []
    for side in score.SIDES:
        entries.extend([{"install": side}, {side: evidence["setup"][side]}])
    for key in keys:
        for side in score.SIDES:
            event = evidence["events"][key][side]
            entries.extend([{"id": key, "side": side, "inputs": event["observation"]["inputs"]}, event])
    payload = "".join(canonical(entry) + "\n" for entry in entries).encode()
    require((folder / "calls.jsonl").read_bytes() == payload, "log mismatch")


def develop(folder, manifest):
    run = start("--development", manifest)
    requests = registration.probes(manifest["peers"]["construction"])
    evidence = collect(folder, run, manifest, requests)
    validate(evidence, manifest, development=True)
    check_log(folder, evidence, requests)
    return prior.save(folder / "development.json", evidence)


def admit(path, run, manifest):
    from benchmarks.score import GATES

    freeze = read_json(path)
    for key in ("candidate", "round", "registration", "limits", "environment", "peer"):
        require(freeze[key] == run[key], "stale freeze")
    require(canonical(freeze["gates"]) == canonical(dict.fromkeys(GATES, True)), "unmet gate")
    for key in ("review", "checks", "permissions"):
        require(isinstance(freeze[key], str) and freeze[key].strip(), "missing gate evidence")
    digest = freeze["development_sha256"]
    require(isinstance(digest, str) and len(digest) == 64, "missing development digest")
    dev = read_json(path.with_name("development.json"), digest)
    for key in ("candidate", "round", "registration", "limits", "environment", "peer"):
        require(dev["run"][key] == run[key], "different development run")
    validate(dev, manifest, development=True)
    check_log(path.parent, dev, registration.probes(manifest["peers"]["construction"]))
    run.update({k: freeze[k] for k in ("review", "checks", "permissions", "gates", "development_sha256")})
    return dev["setup"]


def evaluate(folder, freeze, manifest):
    run = start("--evaluate", manifest)
    previous = admit(freeze, run, manifest)
    peer = manifest["peers"]["construction"]
    requests = {c["id"]: c["inputs"] for c in peer["cases"]}
    evidence = collect(folder, run, manifest, requests, previous)
    validate(evidence, manifest, development=False)
    check_log(folder, evidence, requests)
    digest = prior.save(folder / "report.json.evidence", evidence)
    rows = [{"id": key, "shared": True, **{s: events[s]["observation"] for s in score.SIDES}}
            for key, events in evidence["events"].items()]
    report = {"revision": "ob-2", "peer": "construction", "mode": "paired", "rows": rows,
              "candidate": run["candidate"], "gates": run["gates"], "registration": score.REGISTRATION,
              "digest": peer["digest"], "evidence_sha256": digest}
    score.replay(manifest, report, evidence)
    return prior.save(folder / "report.json", dict(report, round=registration.ROUND))
