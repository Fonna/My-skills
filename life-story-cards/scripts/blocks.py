"""内容块渲染：把 spec 里的 block 变成 HTML 片段。"""
from __future__ import annotations

import base64
import html
import math
import mimetypes
import os
import re

from icons import svg as icon_svg


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def rich(value) -> str:
    """转义后再把 **强调** 变成 <strong>。"""
    s = esc(value)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)


def _blocks(lines, cls="para"):
    if not lines:
        return ""
    return "".join(f'<p class="{cls}">{rich(x)}</p>' for x in lines)


def r_stat(b, ctx):
    items = b.get("items", [])
    rows = []
    for it in items:
        unit = f'<span class="stat-unit">{esc(it.get("unit", ""))}</span>' if it.get("unit") else ""
        rows.append(
            '<div class="stat-item">'
            f'<div class="stat-num">{esc(it.get("num", ""))}{unit}</div>'
            f'<div class="stat-label">{rich(it.get("label", ""))}</div>'
            "</div>"
        )
    return f'<section class="block stat" data-block="stat"><div class="stat-row">{"".join(rows)}</div></section>'


def r_timeline(b, ctx):
    items = b.get("items", [])
    has_year = any(it.get("year") for it in items)
    rows = []
    for it in items:
        year = f'<div class="tl-year">{esc(it.get("year", ""))}</div>' if has_year else ""
        body = f'<div class="tl-title">{rich(it.get("title", ""))}</div>'
        if it.get("lines"):
            body += f'<div class="tl-lines">{_blocks(it.get("lines", []), "tl-line")}</div>'
        rows.append(f'<li class="tl-item">{year}<div class="tl-body">{body}</div></li>')
    cls = "timeline" + ("" if has_year else " no-year")
    return f'<section class="block {cls}" data-block="timeline"><ol class="tl-list">{"".join(rows)}</ol></section>'


def r_text(b, ctx):
    lines = b.get("lines") or ([b["text"]] if b.get("text") else [])
    return f'<section class="block text" data-block="text">{_blocks(lines)}</section>'


def r_bullets(b, ctx):
    items = "".join(f'<li><span class="bullet-dot"></span><span>{rich(x)}</span></li>' for x in b.get("items", []))
    return f'<section class="block bullets" data-block="bullets"><ul class="bullet-list">{items}</ul></section>'


def r_chips(b, ctx):
    items = "".join(f'<span class="chip">{rich(x)}</span>' for x in b.get("items", []))
    return f'<section class="block chips" data-block="chips"><div class="chip-row">{items}</div></section>'


def r_quote(b, ctx):
    by = f'<footer class="bq-by">— {esc(b["by"])}</footer>' if b.get("by") else ""
    return (
        '<section class="block bq" data-block="quote">'
        f'<p class="bq-text">{rich(b.get("text", ""))}</p>{by}</section>'
    )


def r_life_grid(b, ctx):
    meta = ctx["meta"]
    start = int(math.floor(b.get("start", meta.get("birth", 0))))
    end = int(math.floor(b.get("end", meta.get("end", start))))
    frm = int(math.floor(b.get("from", start)))
    to = int(math.floor(b.get("to", end)))
    cols = int(b.get("cols", 14))
    cells = []
    for y in range(start, end + 1):
        if y < frm:
            cls = "cell past"
        elif y <= to:
            cls = "cell on"
        else:
            cls = "cell future"
        cells.append(f'<i class="{cls}"></i>')
    n = max(0, to - frm)
    note = b.get("note", "一格一年 · 这段走了 {n} 年").replace("{n}", str(n))
    note = note.replace("{from}", str(frm)).replace("{to}", str(to))
    label = f'<div class="grid-label">{rich(b["label"])}</div>' if b.get("label") else ""
    return (
        '<section class="block life-grid" data-block="life_grid">'
        f'{label}<div class="lg-grid" style="grid-template-columns:repeat({cols},minmax(0,1fr))">{"".join(cells)}</div>'
        f'<div class="grid-note">{rich(note)}</div></section>'
    )


def r_calendar(b, ctx):
    total = int(b.get("total", 30))
    done = int(b.get("done", 0))
    hot = int(b.get("hot", 0))
    cols = int(b.get("cols", 10))
    cells = []
    for i in range(1, total + 1):
        cls = "day"
        if i <= done:
            cls += " done"
        if hot and i > total - hot:
            cls += " hot"
        cells.append(f'<i class="{cls}"></i>')
    label = f'<div class="grid-label">{rich(b["label"])}</div>' if b.get("label") else ""
    note = b.get("note", "")
    note_html = f'<div class="grid-note">{rich(note)}</div>' if note else ""
    return (
        '<section class="block calendar" data-block="calendar">'
        f'{label}<div class="cal-grid" style="grid-template-columns:repeat({cols},minmax(0,1fr))">{"".join(cells)}</div>'
        f'{note_html}</section>'
    )


def _fmt_value(v):
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _title(title, sub=""):
    if not title and not sub:
        return ""
    out = '<div class="blk-head">'
    if title:
        out += f'<div class="blk-title">{rich(title)}</div>'
    if sub:
        out += f'<div class="blk-sub">{rich(sub)}</div>'
    return out + "</div>"


def r_bars(b, ctx):
    items = b.get("items", [])
    vals = [float(it.get("value", 0)) for it in items]
    maxv = float(b.get("max") or (max(vals) if vals else 1) or 1)
    height = int(b.get("height", 300))
    cols = []
    for k, it in enumerate(items):
        pct = max(5.0, round(float(it.get("value", 0)) / maxv * 100, 1))
        value = it.get("text") or _fmt_value(it.get("value", ""))
        focus = " focus" if b.get("focus") == k else ""
        cols.append(
            '<div class="bar-col">'
            f'<div class="bar-val">{esc(value)}</div>'
            f'<div class="bar-track"><i class="bar-fill{focus}" style="height:{pct}%"></i></div>'
            f'<div class="bar-label">{rich(it.get("label", ""))}</div>'
            "</div>"
        )
    return (
        '<section class="block bars" data-block="bars">'
        f'{_title(b.get("title"), b.get("sub"))}'
        f'<div class="bar-row" style="--bar-h:{height}px">{"".join(cols)}</div>'
        "</section>"
    )


def r_compare(b, ctx):
    items = b.get("items", [])
    vals = [float(it.get("value", 0)) for it in items]
    maxv = float(b.get("max") or (max(vals) if vals else 1) or 1)
    rows = []
    for k, it in enumerate(items):
        pct = max(3.0, round(float(it.get("value", 0)) / maxv * 100, 1))
        value = it.get("text") or _fmt_value(it.get("value", ""))
        focus = " focus" if b.get("focus") == k else ""
        rows.append(
            '<div class="cmp-row">'
            f'<span class="cmp-label">{rich(it.get("label", ""))}</span>'
            f'<span class="cmp-track"><i class="cmp-fill{focus}" style="width:{pct}%"></i></span>'
            f'<span class="cmp-val">{esc(value)}</span>'
            "</div>"
        )
    return (
        '<section class="block compare" data-block="compare">'
        f'{_title(b.get("title"), b.get("sub"))}<div class="cmp-list">{"".join(rows)}</div>'
        "</section>"
    )


def r_scale(b, ctx):
    items = b.get("items", [])
    vals = [max(1e-9, float(it.get("value", 1))) for it in items]
    lo = float(b.get("min") or (min(vals) if vals else 1))
    hi = float(b.get("max") or (max(vals) if vals else 10))
    lo = max(lo, 1e-9)
    hi = max(hi, lo * 1.0001)
    rows = []
    for k, it in enumerate(items):
        v = max(1e-9, float(it.get("value", 1)))
        t = (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
        pct = round(12 + 88 * max(0.0, min(1.0, t)), 1)
        value = it.get("text") or _fmt_value(it.get("value", ""))
        rows.append(
            '<div class="sc-row">'
            f'<span class="sc-label">{rich(it.get("label", ""))}</span>'
            f'<span class="sc-track"><i class="sc-fill" style="width:{pct}%"></i></span>'
            f'<span class="sc-val">{esc(value)}</span>'
            "</div>"
        )
    note = f'<div class="grid-note">{rich(b["note"])}</div>' if b.get("note") else ""
    return (
        '<section class="block scale" data-block="scale">'
        f'{_title(b.get("title"), b.get("sub"))}<div class="sc-list">{"".join(rows)}</div>'
        f"{note}</section>"
    )


def r_curve(b, ctx):
    pts = b.get("points", [])
    W, H = 936, int(b.get("height", 320))
    xs = [float(p[0]) for p in pts]
    ys = [float(p[1]) for p in pts]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    if xmax == xmin:
        xmax = xmin + 1
    if ymax == ymin:
        ymax = ymin + 1
    pad_l, pad_r, pad_t, pad_b = 24, 24, 44, 40

    def sx(x):
        return pad_l + (float(x) - xmin) / (xmax - xmin) * (W - pad_l - pad_r)

    def sy(y):
        return pad_t + (1 - (float(y) - ymin) / (ymax - ymin)) * (H - pad_t - pad_b)

    coords = [(sx(x), sy(y)) for x, y in zip(xs, ys)]
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    area = f"{coords[0][0]:.1f},{H - pad_b:.1f} {poly} {coords[-1][0]:.1f},{H - pad_b:.1f}"
    base_y = H - pad_b
    marks = []
    for m in b.get("marks", []):
        try:
            idx = int(m["i"])
            x, y = coords[idx]
        except Exception:
            continue
        text = str(m.get("text", ""))
        dy = float(m.get("dy", -16))
        anchor = "end" if x > W - 120 else ("start" if x < 120 else "middle")
        marks.append(f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="6"/>')
        if text:
            marks.append(f'<text x="{x:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}">{esc(text)}</text>')
    svg = (
        f'<svg class="curve-svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(b.get("title", ""))}">'
        f'<line class="axis" x1="{pad_l}" y1="{base_y}" x2="{W - pad_r}" y2="{base_y}"/>'
        f'<polygon class="area" points="{area}"/>'
        f'<polyline class="line" points="{poly}"/>'
        + "".join(marks)
        + "</svg>"
    )
    note = f'<div class="grid-note">{rich(b["note"])}</div>' if b.get("note") else ""
    return (
        '<section class="block curve" data-block="curve">'
        f'{_title(b.get("title"), b.get("sub"))}{svg}{note}</section>'
    )


def r_people(b, ctx):
    items = b.get("items", [])
    rows = []
    for it in items:
        note = f'<div class="p-note">{rich(it["note"])}</div>' if it.get("note") else ""
        rows.append(
            '<div class="person">'
            '<svg class="bust" viewBox="0 0 64 76" fill="none" stroke="currentColor" stroke-width="3.2" '
            'stroke-linecap="round" stroke-linejoin="round">'
            '<circle cx="32" cy="23" r="13"/><path d="M11 71c1-16 10-25 21-25s20 9 21 25"/></svg>'
            f'<div class="p-name">{rich(it.get("name", ""))}</div>{note}</div>'
        )
    return f'<section class="block people" data-block="people"><div class="people-row">{"".join(rows)}</div></section>'


def r_icons(b, ctx):
    rows = []
    for it in b.get("items", []):
        rows.append(
            '<div class="icon-item">'
            f'{icon_svg(it.get("icon", "star"))}'
            f'<span>{rich(it.get("label", ""))}</span></div>'
        )
    return f'<section class="block icons" data-block="icons"><div class="icon-row">{"".join(rows)}</div></section>'


def r_image(b, ctx):
    src = data_uri(b.get("src", ""), ctx.get("base_dir", "."))
    height = int(b.get("height", 380))
    caption = f'<figcaption>{rich(b["caption"])}</figcaption>' if b.get("caption") else ""
    badge = ""
    if b.get("ai_generated"):
        badge = f'<span class="ai-badge">{esc(b.get("ai_label", "AI 生成"))}</span>'
    return (
        '<section class="block figure-block" data-block="image">'
        f'<figure class="figure"><div class="fig-frame"><img src="{src}" alt="{esc(b.get("alt", ""))}" '
        f'style="height:{height}px">{badge}</div>{caption}</figure>'
        "</section>"
    )


def data_uri(src: str, base_dir: str = ".") -> str:
    """把本地图片读成 data URI；已经是 data: 的原样返回。"""
    if not src or src.startswith("data:"):
        return src
    path = src if os.path.isabs(src) else os.path.join(base_dir, src)
    mime = mimetypes.guess_type(path)[0] or "image/png"
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode("ascii")


def r_spacer(b, ctx):
    return f'<div class="block spacer" data-block="spacer" style="height:{int(b.get("h", 24))}px"></div>'


RENDERERS = {
    "stat": r_stat,
    "timeline": r_timeline,
    "text": r_text,
    "bullets": r_bullets,
    "chips": r_chips,
    "quote": r_quote,
    "life_grid": r_life_grid,
    "calendar": r_calendar,
    "bars": r_bars,
    "compare": r_compare,
    "scale": r_scale,
    "curve": r_curve,
    "people": r_people,
    "icons": r_icons,
    "image": r_image,
    "spacer": r_spacer,
}


def render_block(b, ctx) -> str:
    fn = RENDERERS.get(b.get("type"))
    if not fn:
        raise ValueError(f"未知内容块：{b.get('type')!r}")
    return fn(b, ctx)
