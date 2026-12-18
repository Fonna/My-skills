#!/usr/bin/env python3
"""Blender-side auditor. Run inside Blender, not with system Python.

  blender -b scene.blend -P blender_audit.py -- --mode scene  --out report.json
  blender -b scene.blend -P blender_audit.py -- --mode assets --out assets.json

Exit codes: 0 = clean, 1 = warnings found, 2 = errors found (report still written).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict

try:
    import bpy
except ImportError as exc:  # pragma: no cover
    raise SystemExit("ERROR: 必须用 Blender 运行：blender -b file.blend -P blender_audit.py -- ...") from exc


def _args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["scene", "assets"], default="scene")
    parser.add_argument("--out", default=None)
    return parser.parse_args(argv)


def _file_size_mb() -> float:
    path = bpy.data.filepath
    if not path or not os.path.exists(path):
        return 0.0
    return round(os.path.getsize(path) / 1024**2, 2)


def _fingerprint(mesh) -> str:
    verts = mesh.vertices
    samples = []
    if len(verts):
        indices = list(range(min(8, len(verts)))) + list(range(max(0, len(verts) - 8), len(verts)))
        for i in indices:
            co = verts[i].co
            samples.append((round(co.x, 3), round(co.y, 3), round(co.z, 3)))
    raw = repr((len(verts), len(mesh.polygons), samples)).encode("utf-8")
    return hashlib.sha1(raw).hexdigest()[:12]


def _image_info(img) -> dict:
    info = {"name": img.name, "source": img.source, "path": "", "size_mb": None, "hash": None, "packed": bool(img.packed_file)}
    if img.source != "FILE" or not img.filepath:
        return info
    resolved = bpy.path.abspath(img.filepath)
    info["path"] = resolved
    if os.path.isfile(resolved):
        size = os.path.getsize(resolved)
        info["size_mb"] = round(size / 1024**2, 3)
        h = hashlib.sha1()
        with open(resolved, "rb") as fh:
            h.update(fh.read(1024 * 1024))
        info["hash"] = h.hexdigest()[:12] + f":{size}"
    return info


def audit_scene() -> dict:
    objects = list(bpy.data.objects)
    by_type = Counter(obj.type for obj in objects)
    polygons = sum(len(mesh.polygons) for mesh in bpy.data.meshes)
    shared_meshes = sum(1 for mesh in bpy.data.meshes if mesh.users > 1)
    shared_materials = sum(1 for mat in bpy.data.materials if mat.users > 1)
    instance_objects = sum(1 for obj in objects if obj.instance_type != "NONE")
    shared_data_objects = sum(
        1 for obj in objects if obj.type == "MESH" and obj.data is not None and obj.data.users > 1
    )

    groups: dict[str, list[str]] = defaultdict(list)
    for mesh in bpy.data.meshes:
        groups[_fingerprint(mesh)].append(mesh.name)
    dup_groups = [
        {"hash": key, "meshes": names[:20], "count": len(names)}
        for key, names in groups.items()
        if len(names) > 1
    ]
    dup_groups.sort(key=lambda item: item["count"], reverse=True)

    images = [_image_info(img) for img in bpy.data.images]
    missing_images = [
        item["path"] or item["name"]
        for item in images
        if item["source"] == "FILE" and not item["packed"] and not item["path"]
    ]
    missing_images += [
        item["path"]
        for item in images
        if item["source"] == "FILE" and item["path"] and not os.path.isfile(item["path"])
    ]

    unresolved_libraries = []
    for lib in bpy.data.libraries:
        resolved = bpy.path.abspath(lib.filepath)
        if not os.path.exists(resolved):
            unresolved_libraries.append(resolved or lib.filepath)

    heavy_modifiers = []
    unbaked_cache = []
    for obj in objects:
        for mod in obj.modifiers:
            if mod.type == "SUBSURF" and getattr(mod, "levels", 0) > 3:
                heavy_modifiers.append({"object": obj.name, "type": mod.type, "levels": mod.levels})
            if mod.type in {"CLOTH", "FLUID", "SOFT_BODY"}:
                cache = getattr(mod, "point_cache", None)
                if cache is not None and not cache.is_baked:
                    unbaked_cache.append({"object": obj.name, "modifier": mod.name, "type": mod.type})

    mesh_count = len(bpy.data.meshes)
    obj_count = len(objects)
    shared_ratio = round(shared_data_objects / obj_count, 3) if obj_count else 0.0
    size_mb = _file_size_mb()

    findings = []
    if missing_images:
        findings.append({"level": "ERROR", "code": "MISSING_TEXTURE", "count": len(missing_images), "detail": missing_images[:20], "fix": "重新指定贴图路径或打包贴图（File > External Data > Pack Resources）。"})
    if unresolved_libraries:
        findings.append({"level": "ERROR", "code": "UNRESOLVED_LIBRARY", "count": len(unresolved_libraries), "detail": unresolved_libraries[:20], "fix": "恢复链接库文件或改为本地资产。"})
    if dup_groups:
        findings.append({"level": "WARN", "code": "DUPLICATE_MESH", "count": len(dup_groups), "detail": dup_groups[:10], "fix": "把相同网格改为共享数据或集合实例。"})
    if unbaked_cache:
        findings.append({"level": "WARN", "code": "UNBAKED_CACHE", "count": len(unbaked_cache), "detail": unbaked_cache[:20], "fix": "提前烘焙物理模拟，避免逐帧重算。"})
    if heavy_modifiers:
        findings.append({"level": "WARN", "code": "HEAVY_MODIFIER", "count": len(heavy_modifiers), "detail": heavy_modifiers[:20], "fix": "降低细分级别或改为多分辨率/实例。"})
    if obj_count > 50 and shared_ratio < 0.3:
        findings.append({"level": "WARN", "code": "LOW_SHARING", "detail": f"共享数据对象占比 {shared_ratio:.1%}", "fix": "重复对象改为实例/共享网格与材质。"})
    if size_mb > 2048:
        findings.append({"level": "WARN", "code": "LARGE_BLEND", "detail": f"{size_mb} MB", "fix": "拆分镜头、清理未用数据块、资产改链接库。"})
    if polygons > 5_000_000:
        findings.append({"level": "WARN", "code": "HIGH_POLY", "detail": f"{polygons} 面", "fix": "检查是否可实例化或用 LOD/修饰器替代。"})

    return {
        "mode": "scene",
        "blend_path": bpy.data.filepath,
        "file_size_mb": size_mb,
        "objects": obj_count,
        "objects_by_type": dict(by_type),
        "mesh_datablocks": mesh_count,
        "shared_mesh_datablocks": shared_meshes,
        "shared_materials": shared_materials,
        "instance_objects": instance_objects,
        "shared_data_objects": shared_data_objects,
        "shared_data_ratio": shared_ratio,
        "polygons": polygons,
        "images": images,
        "libraries": [bpy.path.abspath(lib.filepath) for lib in bpy.data.libraries],
        "findings": findings,
        "status": "ERROR" if any(f["level"] == "ERROR" for f in findings) else ("WARN" if findings else "PASS"),
    }


def audit_assets() -> dict:
    return {
        "mode": "assets",
        "blend_path": bpy.data.filepath,
        "file_size_mb": _file_size_mb(),
        "meshes": [
            {"name": mesh.name, "hash": _fingerprint(mesh), "users": mesh.users, "polygons": len(mesh.polygons)}
            for mesh in bpy.data.meshes
        ],
        "materials": [{"name": mat.name, "users": mat.users} for mat in bpy.data.materials],
        "images": [_image_info(img) for img in bpy.data.images],
        "libraries": [bpy.path.abspath(lib.filepath) for lib in bpy.data.libraries],
    }


def main() -> int:
    args = _args()
    report = audit_scene() if args.mode == "scene" else audit_assets()
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out = os.path.abspath(args.out)
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    status = report.get("status", "PASS")
    print(f"[audit:{args.mode}] {status} findings={len(report.get('findings', []))}", file=sys.stderr)
    if status == "ERROR":
        return 2
    if status == "WARN":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
