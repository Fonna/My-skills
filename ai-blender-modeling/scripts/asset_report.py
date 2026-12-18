#!/usr/bin/env python3
"""Merge per-scene asset scans and report cross-shot duplicates / size growth.

  uv run python asset_report.py --inputs reports/assets_*.json --out reports/assets_report.json
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from collections import defaultdict
from pathlib import Path


def _load(paths: list[str]) -> list[dict]:
    docs = []
    for raw in paths:
        matched = sorted(glob.glob(raw)) if any(ch in raw for ch in "*?[") else [raw]
        for name in matched:
            path = Path(name)
            with path.open(encoding="utf-8") as fh:
                doc = json.load(fh)
            if doc.get("mode") != "assets":
                print(f"[asset_report] 跳过非 assets 报告: {path}", file=sys.stderr)
                continue
            doc["_source"] = str(path)
            docs.append(doc)
    return docs


def analyze(docs: list[dict], history: dict | None = None) -> dict:
    mesh_groups: dict[str, list[dict]] = defaultdict(list)
    image_groups: dict[str, list[dict]] = defaultdict(list)
    files = []

    for doc in docs:
        name = doc.get("blend_path") or doc["_source"]
        files.append({"file": name, "size_mb": doc.get("file_size_mb", 0)})
        for mesh in doc.get("meshes", []):
            if mesh.get("hash"):
                mesh_groups[mesh["hash"]].append({"file": name, "name": mesh.get("name", "")})
        for image in doc.get("images", []):
            if image.get("hash"):
                image_groups[image["hash"]].append(
                    {"file": name, "name": image.get("name", ""), "size_mb": image.get("size_mb") or 0}
                )

    def cross_shot(groups: dict[str, list[dict]]) -> list[dict]:
        result = []
        for key, items in groups.items():
            distinct = {item["file"] for item in items}
            if len(distinct) > 1:
                result.append({"hash": key, "shots": len(distinct), "items": items[:30]})
        result.sort(key=lambda item: item["shots"], reverse=True)
        return result

    dup_meshes = cross_shot(mesh_groups)
    dup_images = cross_shot(image_groups)
    duplicate_mb = 0.0
    for group in dup_images:
        sizes = sorted((item.get("size_mb") or 0) for item in group["items"])
        if len(sizes) > 1:
            duplicate_mb += sum(sizes[:-1])

    total_mb = round(sum(item["size_mb"] for item in files), 2)
    findings = []
    if dup_meshes:
        findings.append({
            "level": "WARN",
            "code": "CROSS_SHOT_DUPLICATE_MESH",
            "detail": f"{len(dup_meshes)} 个网格在多个镜头重复",
            "fix": "移到 assets/library.blend 并改为链接/实例，禁止逐镜头复制。",
        })
    if dup_images:
        findings.append({
            "level": "WARN",
            "code": "CROSS_SHOT_DUPLICATE_IMAGE",
            "detail": f"{len(dup_images)} 张贴图跨镜头重复，估计冗余 {round(duplicate_mb, 1)}MB",
            "fix": "共享贴图路径或打包到统一资产库。",
        })

    trend = None
    if history:
        old = history.get("total_size_mb") if isinstance(history, dict) else None
        if old and total_mb > old * 1.5:
            findings.append({
                "level": "WARN",
                "code": "SIZE_GROWTH",
                "detail": f"工程体积从 {old}MB 增至 {total_mb}MB",
                "fix": "检查是否新增重复资产或未清理缓存。",
            })
        trend = {"previous_total_mb": old, "current_total_mb": total_mb}

    return {
        "files": files,
        "total_size_mb": total_mb,
        "cross_shot_duplicate_meshes": dup_meshes[:50],
        "cross_shot_duplicate_images": dup_images[:50],
        "estimated_duplicate_image_mb": round(duplicate_mb, 2),
        "size_trend": trend,
        "findings": findings,
        "status": "WARN" if findings else "PASS",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", nargs="+", required=True, help="一个或多个 assets 模式审计 JSON（支持通配符）")
    parser.add_argument("--out", default=None)
    parser.add_argument("--history", default=None, help="可选：历史体积 JSON，含 total_size_mb")
    args = parser.parse_args()

    docs = _load(args.inputs)
    if not docs:
        print("[asset_report] 没有可合并的报告", file=sys.stderr)
        return 2
    history = None
    if args.history:
        with Path(args.history).open(encoding="utf-8") as fh:
            history = json.load(fh)
    report = analyze(docs, history)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"[asset_report] {report['status']} files={len(docs)} total={report['total_size_mb']}MB", file=sys.stderr)
    return 1 if report["status"] == "WARN" else 0


if __name__ == "__main__":
    raise SystemExit(main())
