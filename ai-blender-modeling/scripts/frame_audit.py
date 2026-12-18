#!/usr/bin/env python3
"""Check rendered frame sequences: missing/duplicate frames, resolution, manifest.

  uv run python frame_audit.py --dir renders --start 1 --end 240 \
      --manifest render_manifest.json --out reports/frames.json
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from collections import defaultdict
from pathlib import Path


def png_size(path: Path) -> tuple[int, int] | None:
    with path.open("rb") as fh:
        head = fh.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    if head[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", head[16:24])


def exr_size(path: Path) -> tuple[int, int] | None:
    """Minimal EXR header parser for the dataWindow attribute."""
    with path.open("rb") as fh:
        magic = fh.read(4)
        if len(magic) < 4 or struct.unpack("<I", magic)[0] != 20000630:
            return None
        fh.read(4)  # version flags
        while True:
            name = bytearray()
            while True:
                ch = fh.read(1)
                if not ch or ch == b"\x00":
                    break
                name.extend(ch)
            if not name:
                return None
            attr_type = bytearray()
            while True:
                ch = fh.read(1)
                if not ch or ch == b"\x00":
                    break
                attr_type.extend(ch)
            size_bytes = fh.read(4)
            if len(size_bytes) < 4:
                return None
            size = struct.unpack("<I", size_bytes)[0]
            data = fh.read(size)
            if name == b"dataWindow" and len(data) >= 16:
                x0, y0, x1, y1 = struct.unpack("<4i", data[:16])
                return (x1 - x0 + 1, y1 - y0 + 1)
            if size > 1_000_000:
                return None


def frame_number(path: Path) -> tuple[str, int] | None:
    match = re.search(r"(\d+)$", path.stem)
    if not match:
        return None
    prefix = path.stem[: match.start()].rstrip("._- ")
    return prefix or "frames", int(match.group(1))


def analyze(directory: Path, exts: list[str], start: int | None, end: int | None, manifest: dict | None) -> dict:
    files = []
    for ext in exts:
        files.extend(directory.rglob(f"*.{ext.lstrip('.')}"))
    groups: dict[str, list[dict]] = defaultdict(list)
    unparsed = []
    for path in sorted(files):
        parsed = frame_number(path)
        if not parsed:
            unparsed.append(str(path))
            continue
        prefix, number = parsed
        groups[prefix].append({"path": str(path), "number": number, "size": path.stat().st_size})

    report_groups = []
    findings = []
    for prefix, items in sorted(groups.items()):
        numbers = [item["number"] for item in items]
        seen = set(numbers)
        duplicates = sorted({n for n in numbers if numbers.count(n) > 1})
        expected_start = start
        expected_end = end
        if manifest:
            expected_start = manifest.get("frame_start", expected_start)
            expected_end = manifest.get("frame_end", expected_end)
        missing = []
        if expected_start is not None and expected_end is not None:
            missing = [n for n in range(int(expected_start), int(expected_end) + 1) if n not in seen]

        resolutions = {}
        for item in items:
            path = Path(item["path"])
            size = png_size(path) if path.suffix.lower() == ".png" else (exr_size(path) if path.suffix.lower() == ".exr" else None)
            if size:
                resolutions[f"{size[0]}x{size[1]}"] = resolutions.get(f"{size[0]}x{size[1]}", 0) + 1
        if len(resolutions) > 1:
            findings.append({
                "level": "ERROR",
                "code": "RESOLUTION_MISMATCH",
                "detail": f"{prefix}: {resolutions}",
                "fix": "统一渲染设置后重渲不一致的帧；检查随机种子与色彩管理。",
            })
        if missing:
            findings.append({
                "level": "ERROR",
                "code": "MISSING_FRAMES",
                "detail": f"{prefix}: 缺 {len(missing)} 帧，前 20 帧={missing[:20]}",
                "fix": "用断点续渲/补帧任务只渲染缺失帧。",
            })
        if duplicates:
            findings.append({
                "level": "WARN",
                "code": "DUPLICATE_FRAMES",
                "detail": f"{prefix}: 重复帧号 {duplicates[:20]}",
                "fix": "确认是否不同扩展名或重复下载。",
            })
        report_groups.append({
            "prefix": prefix,
            "count": len(items),
            "range": [min(numbers), max(numbers)],
            "missing_frames": missing[:200],
            "duplicate_frame_numbers": duplicates[:50],
            "resolutions": resolutions,
        })

    manifest_check = None
    if manifest:
        required = ["frame_start", "frame_end", "resolution", "fps", "engine", "view_transform", "seed", "blender_version"]
        missing_keys = [key for key in required if key not in manifest]
        manifest_check = {"present": [k for k in required if k in manifest], "missing": missing_keys}
        if missing_keys:
            findings.append({
                "level": "WARN",
                "code": "MANIFEST_INCOMPLETE",
                "detail": f"manifest 缺少: {missing_keys}",
                "fix": "补齐版本/引擎/采样/色彩/随机种子，保证并行渲染一致。",
            })

    if unparsed:
        findings.append({
            "level": "WARN",
            "code": "UNPARSED_FILENAMES",
            "detail": f"{len(unparsed)} 个文件名不含帧号，前 10 个: {unparsed[:10]}",
            "fix": "按 shot_####.exr 规范重命名。",
        })

    return {
        "directory": str(directory),
        "groups": report_groups,
        "manifest_check": manifest_check,
        "findings": findings,
        "status": "ERROR" if any(f["level"] == "ERROR" for f in findings) else ("WARN" if findings else "PASS"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True)
    parser.add_argument("--ext", nargs="+", default=["exr", "png", "jpg", "jpeg"])
    parser.add_argument("--start", type=int, default=None)
    parser.add_argument("--end", type=int, default=None)
    parser.add_argument("--manifest", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    directory = Path(args.dir).expanduser()
    if not directory.is_dir():
        print(f"[frame_audit] 目录不存在: {directory}", file=sys.stderr)
        return 2
    manifest = None
    if args.manifest:
        with Path(args.manifest).open(encoding="utf-8") as fh:
            manifest = json.load(fh)
    report = analyze(directory, args.ext, args.start, args.end, manifest)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"[frame_audit] {report['status']} groups={len(report['groups'])} findings={len(report['findings'])}", file=sys.stderr)
    if report["status"] == "ERROR":
        return 2
    return 1 if report["status"] == "WARN" else 0


if __name__ == "__main__":
    raise SystemExit(main())
