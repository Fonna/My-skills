#!/usr/bin/env python3
"""Budget-aware render queue with a safe dry-run planner.

jobs.json:
  {"jobs": [{"name":"shot01","command":["blender","-b","a.blend","-f","1"],
             "ram_gb":8,"vram_gb":0,"priority":1}]}

  uv run python render_queue.py --jobs jobs.json --budget reports/env.json --dry-run
  uv run python render_queue.py --jobs jobs.json --budget reports/env.json --log-dir logs/render
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


def capacity(budget: dict) -> tuple[int, float, float]:
    b = budget.get("budget", {})
    parallel = int(b.get("light_concurrency", 1) or 1)
    usable = float(b.get("usable_ram_gb", 8) or 8)
    gpus = budget.get("machine", {}).get("gpus", []) or []
    vram = sum(float(g.get("vram_free_gb", 0) or 0) for g in gpus)
    return max(1, parallel), usable, vram


def load_jobs(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    jobs = data.get("jobs", []) if isinstance(data, dict) else data
    if not jobs:
        raise ValueError("jobs 为空")
    for job in jobs:
        if not job.get("name") or not job.get("command"):
            raise ValueError("每个 job 必须有 name 和 command（列表）")
        job.setdefault("ram_gb", 8.0)
        job.setdefault("vram_gb", 0.0)
        job.setdefault("priority", 0)
    return jobs


def dry_run(jobs: list[dict], parallel: int, usable: float, vram: float) -> dict:
    ordered = sorted(jobs, key=lambda j: (-float(j["priority"]), j["name"]))
    slots = [{"ram": 0.0, "vram": 0.0} for _ in range(parallel)]
    wave = 1
    plan = []
    for job in ordered:
        ram, need_vram = float(job["ram_gb"]), float(job["vram_gb"])
        fits = [i for i, s in enumerate(slots) if s["ram"] + ram <= usable and s["vram"] + need_vram <= vram]
        if not fits and any(s["ram"] > 0 for s in slots):
            wave += 1
            slots = [{"ram": 0.0, "vram": 0.0} for _ in range(parallel)]
            fits = [i for i, s in enumerate(slots) if s["ram"] + ram <= usable and s["vram"] + need_vram <= vram]
        if not fits:
            plan.append({"name": job["name"], "wave": wave, "slot": None, "status": "BLOCKED", "reason": "单任务资源超过预算"})
            continue
        idx = min(fits, key=lambda i: slots[i]["ram"])
        slots[idx]["ram"] += ram
        slots[idx]["vram"] += need_vram
        plan.append({"name": job["name"], "wave": wave, "slot": idx, "status": "PLANNED", "ram_gb": ram, "vram_gb": need_vram})
    return {"mode": "dry-run", "parallel": parallel, "usable_ram_gb": usable, "vram_free_gb": vram, "waves": wave, "plan": plan}


def execute(jobs: list[dict], parallel: int, usable: float, vram: float, log_dir: Path) -> dict:
    log_dir.mkdir(parents=True, exist_ok=True)
    ordered = sorted(jobs, key=lambda j: (-float(j["priority"]), j["name"]))
    pending = list(ordered)
    running: list[dict] = []
    results: list[dict] = []
    poll = 1.0

    while pending or running:
        started = False
        while pending and len(running) < parallel:
            job = pending[0]
            used_ram = sum(float(r["job"]["ram_gb"]) for r in running)
            used_vram = sum(float(r["job"]["vram_gb"]) for r in running)
            if used_ram + float(job["ram_gb"]) > usable or used_vram + float(job["vram_gb"]) > vram:
                break
            pending.pop(0)
            log_path = log_dir / f"{job['name']}.log"
            handle = log_path.open("w", encoding="utf-8")
            proc = subprocess.Popen(job["command"], stdout=handle, stderr=subprocess.STDOUT)
            running.append({"job": job, "proc": proc, "handle": handle, "log": str(log_path), "ram": float(job["ram_gb"])})
            started = True
        if not running:
            if pending:
                results.append({"name": pending[0]["name"], "status": "BLOCKED", "reason": "单任务资源超过预算"})
                pending.pop(0)
                continue
            break
        time.sleep(0 if started else poll)
        for entry in list(running):
            if entry["proc"].poll() is not None:
                entry["handle"].close()
                results.append({
                    "name": entry["job"]["name"],
                    "status": "DONE" if entry["proc"].returncode == 0 else "FAILED",
                    "returncode": entry["proc"].returncode,
                    "log": entry["log"],
                })
                running.remove(entry)
    return {"mode": "execute", "parallel": parallel, "results": results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", required=True)
    parser.add_argument("--budget", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--log-dir", default="logs/render")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    with Path(args.budget).open(encoding="utf-8") as fh:
        budget = json.load(fh)
    jobs = load_jobs(Path(args.jobs))
    parallel, usable, vram = capacity(budget)
    report = dry_run(jobs, parallel, usable, vram) if args.dry_run else execute(jobs, parallel, usable, vram, Path(args.log_dir))
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"[render_queue] {report['mode']} jobs={len(jobs)} parallel={parallel}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
