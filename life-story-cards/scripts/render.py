#!/usr/bin/env python3
"""把人物一生 spec 渲染成小红书 3:4 图文卡片（PNG）与总览图。

    uv run --with playwright python scripts/render.py person.json -o out
    uv run --with playwright python scripts/render.py person.json -o out --strict
    python scripts/render.py person.json -o out --html-only

输出：out/cards.html、out/01.png…、out/sheet.jpg、out/publish.md、out/manifest.md。
"""
from __future__ import annotations

import argparse
import base64
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import browser  # noqa: E402
import scenes  # noqa: E402
from icons import ICON_NAMES  # noqa: E402
from spec import load_spec, page_hanzi, prepare, validate  # noqa: E402

PAGE_W, PAGE_H = 1080, 1440


def _print_issues(errors, warnings, prefix=""):
    for e in errors:
        print(f"{prefix}错误：{e}")
    for w in warnings:
        print(f"{prefix}提醒：{w}")


def _render_pages(html_path: Path, out_dir: Path):
    from playwright.sync_api import sync_playwright

    for old in out_dir.glob("[0-9][0-9].png"):
        old.unlink()
    pngs = []
    with sync_playwright() as pw:
        br = browser.launch(pw)
        pg = br.new_page(viewport={"width": PAGE_W, "height": PAGE_H}, device_scale_factor=1)
        pg.goto(html_path.resolve().as_uri(), wait_until="load")
        pg.evaluate("document.fonts.ready.then(() => 1)")
        count = pg.locator(".page").count()
        for i in range(count):
            target = out_dir / f"{i + 1:02d}.png"
            pg.locator(".page").nth(i).screenshot(path=str(target), type="png")
            pngs.append(target)
        br.close()
    return pngs


def _render_sheet(pngs, out_path: Path, cols: int = 5, thumb_w: int = 300, gap: int = 16):
    from playwright.sync_api import sync_playwright

    thumb_h = int(round(thumb_w * PAGE_H / PAGE_W))
    rows = (len(pngs) + cols - 1) // cols
    width = cols * thumb_w + (cols + 1) * gap
    height = rows * thumb_h + (rows + 1) * gap
    tiles = "".join(
        f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode("ascii")}" '
        f'style="width:{thumb_w}px;height:{thumb_h}px">'
        for p in pngs
    )
    html = (
        '<!doctype html><meta charset="utf-8">'
        "<style>html,body{margin:0;background:#17171b}"
        f"#g{{display:grid;grid-template-columns:repeat({cols},{thumb_w}px);gap:{gap}px;padding:{gap}px}}"
        "img{display:block;border-radius:6px}</style>"
        f'<div id="g">{tiles}</div>'
    )
    with sync_playwright() as pw:
        br = browser.launch(pw)
        pg = br.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        pg.set_content(html, wait_until="load")
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(out_path), type="jpeg", quality=88, full_page=True)
        br.close()


def _write_publish(spec: dict, out_dir: Path):
    pub = spec.get("publish")
    if not isinstance(pub, dict):
        return None
    lines = [f"# {pub.get('title', '').strip()}", ""]
    body = (pub.get("body") or "").strip()
    if body:
        lines += [body, ""]
    tags = pub.get("tags") or []
    if tags:
        lines.append(" ".join(tags))
    assets = _ai_assets(spec)
    if assets:
        pages = sorted({p for p, _, _ in assets})
        page_str = "、".join(f"{p:02d}" for p in pages)
        lines += ["", f"> 插画说明：本组卡片第 {page_str} 页含 AI 生成场景插画，已在图中标注「AI 生成」。"]
    path = out_dir / "publish.md"
    path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    return path


def _ai_assets(spec: dict):
    """返回 [(页码, 页面标识, 图片块), ...]，只收集 ai_generated=true 的图片。"""
    found = []
    for i, pg in enumerate(spec.get("pages", []), 1):
        if not isinstance(pg, dict):
            continue
        if pg.get("type") == "cover":
            art = pg.get("image")
            if isinstance(art, dict) and art.get("ai_generated"):
                found.append((i, "cover", art))
        for b in pg.get("blocks", []) or []:
            if isinstance(b, dict) and b.get("type") == "image" and b.get("ai_generated"):
                found.append((i, pg.get("title") or pg.get("type", "event"), b))
    return found


def _write_manifest(spec: dict, out_dir: Path):
    sp = prepare(spec)
    assets = _ai_assets(spec)
    ai = spec.get("ai") if isinstance(spec.get("ai"), dict) else {}
    if not assets and not ai:
        return None
    by_page = {}
    for pno, _, asset in assets:
        by_page.setdefault(pno, []).append(asset)
    lines = ["# 产出清单与 AI 生成标识", ""]
    lines.append(f"- 人物：{spec.get('person', '')}")
    lines.append(f"- 页数：{len(sp['pages'])} 页（1080×1440 PNG）")
    if ai.get("model"):
        lines.append(f"- AI 生图模型：{ai['model']}")
    if ai.get("generated_at"):
        lines.append(f"- 生成日期：{ai['generated_at']}")
    if ai.get("prompt_dir"):
        lines.append(f"- 提示词目录：{ai['prompt_dir']}")
    if ai.get("note"):
        lines.append(f"- 说明：{ai['note']}")
    lines += ["", "| 页 | 类型 | 标题 | AI 生成内容 | 其他元素 |", "| --- | --- | --- | --- | --- |"]
    for pg in sp["pages"]:
        pno = pg["_index"]
        title = pg.get("title") or pg.get("name")
        if not title and pg["type"] == "quote":
            text = str(pg.get("text", ""))
            title = "引语：" + (text[:14] + ("…" if len(text) > 14 else ""))
        if not title:
            title = (pg.get("_phase") or {}).get("name") or "—"
        arts = by_page.get(pno, [])
        if arts:
            ai_desc = "；".join(
                f"`{os.path.basename(a.get('src', ''))}`" + (f"（{a.get('alt')}）" if a.get("alt") else "")
                for a in arts
            )
            lines.append(f"| {pno:02d} | {pg['type']} | {title} | {ai_desc} | HTML/CSS 排版与原创矢量组件 |")
        else:
            lines.append(f"| {pno:02d} | {pg['type']} | {title} | — | HTML/CSS 排版与原创矢量组件 |")
    lines += [
        "",
        "## 标识说明",
        "",
        "- 表中标出的图片为 AI 生成的场景示意插画，卡片内右上角已加「AI 生成」角标（在总览图和对应单页 PNG 上可见）。",
        "- 未列出的图形、图标、图表、格子、色带与所有文字排版均为本项目 HTML/CSS/SVG 原创组件，非 AI 生成。",
        "- 文字内容与数字来自公开报道，详见 spec 的 `meta.sources`。",
    ]
    path = out_dir / "manifest.md"
    path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    return path


def render(spec_path: str, out_dir: str, html_only: bool = False, sheet: bool = True,
           cols: int = 5, no_check: bool = False, strict: bool = False, verbose: bool = False) -> int:
    spec_path = os.path.abspath(spec_path)
    base_dir = os.path.dirname(spec_path)
    try:
        spec = load_spec(spec_path)
    except Exception as e:  # noqa: BLE001
        print(f"读取 spec 失败：{e}", file=sys.stderr)
        return 1

    errors, warnings = validate(spec, base_dir, icon_names=ICON_NAMES)
    if errors:
        print(f"spec 校验没通过（{len(errors)} 处错误）：")
        _print_issues(errors, warnings, prefix="  ")
        return 1

    html = scenes.build_document(spec, base_dir)
    forbid = spec.get("forbid") or []
    for word in forbid:
        if isinstance(word, str) and word and word in html:
            errors.append(f"出现禁用词「{word}」")
    if errors:
        _print_issues(errors, warnings, prefix="  ")
        return 1

    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    html_path = out / "cards.html"
    html_path.write_text(html, encoding="utf-8")
    print(f"已生成 {html_path}（{len(spec['pages'])} 页，{len(html.encode('utf-8')) / 1024:.0f}KB）")
    if verbose:
        sp = prepare(spec)
        for pg in sp["pages"]:
            title = pg.get("title") or pg.get("name") or pg.get("text") or ""
            print(f"  {pg['_no']} {pg['type']:<7} {page_hanzi(pg):>3} 字  {title}")
    if warnings:
        _print_issues([], warnings, prefix="  ")

    if html_only:
        if strict and warnings:
            return 1
        return 0

    try:
        import playwright  # noqa: F401
    except ImportError:
        print(
            "需要 playwright 才能截图：请用 `uv run --with playwright python scripts/render.py ...`，"
            "或先 `pip install playwright`。",
            file=sys.stderr,
        )
        return 2

    try:
        pngs = _render_pages(html_path, out)
        print(f"已导出 {len(pngs)} 张 PNG（1080×1440）→ {out}")
        if sheet:
            sheet_path = out / "sheet.jpg"
            _render_sheet(pngs, sheet_path, cols=cols)
            print(f"已生成总览图 → {sheet_path}")
    except Exception as e:  # noqa: BLE001
        print(f"渲染失败：{e}", file=sys.stderr)
        return 1

    pub_path = _write_publish(spec, out)
    if pub_path:
        print(f"已生成发布文案 → {pub_path}")
    manifest_path = _write_manifest(spec, out)
    if manifest_path:
        print(f"已生成产出清单（AI 标识） → {manifest_path}")

    rc = 1 if (strict and warnings) else 0
    if not no_check:
        import check as checker
        dom_rc = checker.check_html(str(html_path), strict=strict)
        rc = max(rc, dom_rc)
    return rc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default="out", help="输出目录（默认 out）")
    ap.add_argument("--html-only", action="store_true", help="只生成 HTML 并校验，不截图")
    ap.add_argument("--no-sheet", action="store_true", help="不生成总览图")
    ap.add_argument("--no-check", action="store_true", help="渲染后不做浏览器检查")
    ap.add_argument("--strict", action="store_true", help="有提醒也算失败")
    ap.add_argument("--cols", type=int, default=5, help="总览图列数（默认 5）")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args()
    sys.exit(render(a.spec, a.out, a.html_only, not a.no_sheet, a.cols, a.no_check, a.strict, a.verbose))


if __name__ == "__main__":
    main()
