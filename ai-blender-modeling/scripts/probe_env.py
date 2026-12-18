#!/usr/bin/env python3
"""Probe Blender availability and machine budgets. Stdlib only.

Usage:
    uv run python probe_env.py --project <dir> --out <report.json>
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def _run(cmd: list[str], timeout: int = 15) -> tuple[str, str, int]:
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return cp.stdout.strip(), cp.stderr.strip(), cp.returncode
    except Exception as exc:  # noqa: BLE001
        return "", str(exc), 1


def find_blender(explicit: str | None = None) -> str | None:
    candidates: list[str] = []
    for item in (explicit, os.environ.get("BLENDER_PATH"), shutil.which("blender"), shutil.which("blender.exe")):
        if item:
            candidates.append(item)
    if sys.platform == "win32":
        for base in (os.environ.get("ProgramFiles"), "C:/Program Files", os.environ.get("ProgramFiles(x86)")):
            if not base:
                continue
            root = Path(base) / "Blender Foundation"
            if root.exists():
                candidates.extend(str(p) for p in root.glob("Blender*/blender.exe"))
    elif sys.platform == "darwin":
        candidates.append("/Applications/Blender.app/Contents/MacOS/Blender")
    else:
        candidates.extend(["/usr/bin/blender", "/usr/local/bin/blender", "/snap/bin/blender"])

    seen: set[str] = set()
    for candidate in candidates:
        path = Path(candidate)
        key = str(path).lower()
        if key in seen:
            continue
        seen.add(key)
        if path.is_file():
            return str(path)
    return None


def blender_version(path: str | None) -> str | None:
    if not path:
        return None
    out, _err, rc = _run([path, "--version"], timeout=30)
    if rc == 0 and out:
        return out.splitlines()[0]
    return None


def _memory_gb() -> tuple[float | None, float | None]:
    total = free = None
    if sys.platform == "win32":
        ps = shutil.which("powershell") or shutil.which("powershell.exe") or "powershell.exe"
        out, _err, rc = _run([ps, "-NoProfile", "-Command", "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"])
        if rc == 0 and out:
            try:
                total = round(float(out.splitlines()[0]) / 1024**3, 1)
            except ValueError:
                pass
        out, _err, rc = _run([ps, "-NoProfile", "-Command", "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"])
        if rc == 0 and out:
            try:
                free = round(float(out.splitlines()[0]) / 1024 / 1024, 1)
            except ValueError:
                pass
    elif sys.platform == "darwin":
        out, _err, rc = _run(["sysctl", "-n", "hw.memsize"])
        if rc == 0 and out:
            try:
                total = round(float(out) / 1024**3, 1)
            except ValueError:
                pass
    else:
        try:
            text = Path("/proc/meminfo").read_text(encoding="utf-8")
            m_total = re.search(r"MemTotal:\s+(\d+)\s+kB", text)
            m_free = re.search(r"MemAvailable:\s+(\d+)\s+kB", text)
            if m_total:
                total = round(int(m_total.group(1)) / 1024 / 1024, 1)
            if m_free:
                free = round(int(m_free.group(1)) / 1024 / 1024, 1)
        except OSError:
            pass
    return total, free


def _gpus() -> list[dict]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    out, _err, rc = _run(
        [exe, "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader,nounits"], timeout=20
    )
    if rc != 0 or not out:
        return []
    gpus = []
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3:
            continue
        try:
            total = round(float(parts[1]) / 1024, 1)
            free = round(float(parts[2]) / 1024, 1)
        except ValueError:
            continue
        gpus.append({"name": parts[0], "vram_total_gb": total, "vram_free_gb": free})
    return gpus


def build_report(project: str, explicit_blender: str | None) -> dict:
    path = Path(project).expanduser().resolve()
    disk = shutil.disk_usage(path)
    blender = find_blender(explicit_blender)
    ram_total, ram_free = _memory_gb()
    gpus = _gpus()
    cpu = os.cpu_count() or 4
    warnings: list[str] = []

    if not blender:
        warnings.append("未找到 Blender：请先安装，或用 --blender 指定 blender.exe 路径；预算按无 Blender 保守估计。")
    if ram_total is None:
        warnings.append("无法读取物理内存：并发预算取保守值。")
    disk_free_gb = round(disk.free / 1024**3, 1)
    if disk_free_gb < 100:
        warnings.append(f"项目盘空闲仅 {disk_free_gb}GB，大规模渲染/缓存可能不足。")

    usable = 8.0
    if ram_total:
        usable = min(max(4.0, ram_total * 0.7), max(4.0, ram_total - 4))
    light = max(1, min(4, int(usable // 8), max(1, cpu // 2)))
    heavy = max(1, min(2, int(usable // 16)))
    if gpus:
        vram_free = sum(g["vram_free_gb"] for g in gpus)
        light = max(1, min(light, int(vram_free // 4) or 1))
        heavy = max(1, min(heavy, int(vram_free // 8) or 1))
    allow_4k = bool(
        ram_total and ram_total >= 32 and disk_free_gb >= 200 and (cpu >= 16 or any(g["vram_total_gb"] >= 8 for g in gpus))
    )
    if not allow_4k:
        warnings.append("未满足 4K 条件（内存≥32GB、磁盘空闲≥200GB、显存≥8GB 或 CPU≥16 核）：请先做 1080P 试片。")

    return {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "project": str(path),
        "os": f"{platform.system()} {platform.release()}",
        "blender": {"path": blender, "version": blender_version(blender)},
        "machine": {
            "cpu_count": cpu,
            "ram_total_gb": ram_total,
            "ram_free_gb": ram_free,
            "gpus": gpus,
            "disk": {"path": str(path), "total_gb": round(disk.total / 1024**3, 1), "free_gb": disk_free_gb},
        },
        "budget": {
            "usable_ram_gb": round(usable, 1),
            "light_concurrency": light,
            "heavy_concurrency": heavy,
            "preview_resolution": [960, 540],
            "max_preview_samples": 64,
            "allow_4k": allow_4k,
        },
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=".", help="项目目录，用于检查磁盘空间")
    parser.add_argument("--blender", default=None, help="显式指定 blender 可执行文件路径")
    parser.add_argument("--out", default=None, help="可选：把 JSON 写到该文件")
    args = parser.parse_args()

    report = build_report(args.project, args.blender)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out = Path(args.out).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    print(text)
    b = report["blender"]
    print(
        f"[probe] blender={b['version'] or 'NOT FOUND'} | RAM={report['machine']['ram_total_gb']}GB | "
        f"light={report['budget']['light_concurrency']} heavy={report['budget']['heavy_concurrency']} "
        f"4k={report['budget']['allow_4k']}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
