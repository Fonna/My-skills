"""把准备好的 spec 渲染成完整 HTML（每页 1080×1440）。"""
from __future__ import annotations

import html
import os

import blocks as B
from spec import prepare

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STYLE_PATH = os.path.join(ROOT, "assets", "style.css")
MOTION_PATH = os.path.join(ROOT, "assets", "video-motion.js")


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def _rgb(color: str):
    c = color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _lin(v: float) -> float:
    v = v / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def ink_for(bg_hex: str):
    """按底色亮度返回 (fg, muted, rule)。"""
    try:
        r, g, b = _rgb(bg_hex)
    except Exception:
        return "#1A1A1E", "rgba(26,26,30,0.72)", "rgba(26,26,30,0.26)"
    lum = 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)
    if lum > 0.42:
        return "#17181C", "rgba(23,24,28,0.72)", "rgba(23,24,28,0.24)"
    return "#F7F4EC", "rgba(247,244,236,0.80)", "rgba(247,244,236,0.28)"


def _page_attrs(pg: dict, sp: dict, extra_cls: str = "", extra_style: str = "") -> str:
    classes = [f"page", f"theme-{sp['theme']}", pg["type"]]
    if extra_cls:
        classes.append(extra_cls)
    attrs = [
        f'class="{" ".join(classes)}"',
        f'data-index="{pg["_index"]}"',
        f'data-type="{pg["type"]}"',
        f'data-max-hanzi="{sp["meta"].get("max_hanzi", 100)}"',
    ]
    if pg["type"] == "event":
        attrs.append(f'data-visual="{pg.get("_visual", 0)}"')
    style = extra_style
    if style:
        attrs.append(f'style="{style}"')
    return " ".join(attrs)


def _top(brand_suffix: str, right: str) -> str:
    suffix = f'<span class="dot">·</span><span class="phase-name">{esc(brand_suffix)}</span>' if brand_suffix else ""
    return (
        '<header class="top">'
        f'<div class="top-l"><span class="brand">人物一生</span>{suffix}</div>'
        f'<div class="top-r">{right}</div>'
        "</header>"
    )


def _foot(left: str, right: str) -> str:
    cls = "foot-right hint" if right == "左滑继续 →" else "foot-right"
    return f'<footer class="foot"><span>{left}</span><span class="{cls}">{right}</span></footer>'


def _page_no(pg: dict) -> str:
    return f'{pg["_no"]} / {pg["_total"]:02d}'


def render_cover(sp: dict, pg: dict) -> str:
    meta = sp["meta"]
    name = pg["name"]
    n = len(name)
    name_cls = "cover-name" + (" len-4" if n == 4 else " len-5" if n >= 5 else "")
    span = pg["_span"] + (" · 至今" if meta.get("ongoing") else "")
    kicker = f'{pg.get("subtitle", "的一生")} · {span}'
    hook = pg.get("hook") or meta.get("life_line", "")
    hook_html = f'<p class="cover-hook">{B.rich(hook)}</p>' if hook else ""
    news = pg.get("news") or {}
    news_html = ""
    if news.get("text"):
        date = f'<span class="news-date">{esc(news.get("date", ""))}</span>' if news.get("date") else ""
        news_html = f'<div class="cover-news">{date}<span class="news-text">{B.rich(news["text"])}</span></div>'

    art = pg.get("image")
    art_html = ""
    if isinstance(art, dict) and art.get("src"):
        src = B.data_uri(art["src"], sp.get("_base_dir", ""))
        height = int(art.get("height", 420))
        caption = f'<figcaption>{B.rich(art["caption"])}</figcaption>' if art.get("caption") else ""
        badge = ""
        if art.get("ai_generated"):
            badge = f'<span class="ai-badge">{esc(art.get("ai_label", "AI 生成"))}</span>'
        art_html = (
            f'<figure class="cover-art"><div class="fig-frame"><img src="{src}" '
            f'alt="{esc(art.get("alt", ""))}" style="height:{height}px">{badge}</div>{caption}</figure>'
        )

    # 人生分段色带
    segs, names = [], []
    for ph in sp["phases"]:
        yrs = max(0.5, float(ph["to"]) - float(ph["from"]))
        segs.append(f'<i class="band-seg" style="flex:{yrs:.2f};background:{ph["color"]}"></i>')
        names.append(f'<span class="band-name" style="flex:{yrs:.2f}">{esc(ph["name"])}</span>')
    band = (
        '<div class="cover-band">'
        f'<div class="band-bar">{"".join(segs)}</div>'
        f'<div class="band-names">{"".join(names)}</div>'
        "</div>"
    )
    count = pg.get("count") or {}
    count_html = ""
    if count:
        count_html = (
            '<div class="cover-count">'
            f'<span class="cc-num">{esc(count.get("value", ""))}</span>'
            f'<span class="cc-unit">{esc(count.get("unit", ""))}</span>'
            f'<span class="cc-label">{esc(count.get("label", ""))}</span>'
            "</div>"
        )
    route = pg.get("_route") or []
    route_html = f'<span class="route">{esc(" → ".join(route))}</span>' if route else "<span></span>"
    swipe = "左滑看一生 →"

    inner = (
        _top("", _page_no(pg))
        + '<div class="cover-main">'
        + f'<div class="cover-kicker">{esc(kicker)}</div>'
        + f'<h1 class="{name_cls}">{esc(name)}</h1>'
        + hook_html
        + news_html
        + art_html
        + '<div class="cover-bottom">'
        + count_html
        + band
        + f'<div class="cover-foot">{route_html}<span class="swipe">{swipe}</span></div>'
        + "</div></div>"
    )
    return f'<article {_page_attrs(pg, sp)}>{inner}</article>'


def render_chapter(sp: dict, pg: dict) -> str:
    ph = pg["_phase"]
    color = ph.get("color", "#B83B2E")
    fg, muted, rule = ink_for(color)
    style = (
        f'--bg:{color};--fg:{fg};--muted:{muted};--rule:{rule};'
        f'--card:color-mix(in srgb,{fg} 8%,transparent);--phase:{fg}'
    )
    lines = "".join(f"<p>{B.rich(x)}</p>" for x in pg.get("lines", []))
    grid = B.render_block(
        {
            "type": "life_grid",
            "from": ph.get("from", sp["meta"]["birth"]),
            "to": ph.get("to", sp["meta"]["end"]),
            "cols": pg.get("cols", 14),
            "note": pg.get("grid_note", "一格一年 · 这段走了 {n} 年"),
        },
        {"meta": sp["meta"], "theme": sp["theme"], "base_dir": ""},
    )
    kicker = pg.get("kicker") or f'{pg["_from_year"]}—{pg["_to_year"]} · {pg["_age_from"]}—{pg["_age_to"]} 岁'
    inner = (
        _top(f'第 {ph.get("_index", 1):02d} 段', _page_no(pg))
        + '<div class="chapter-main">'
        + f'<div class="chapter-no">{ph.get("_index", 1):02d}</div>'
        + f'<div class="chapter-kicker">{esc(kicker)}</div>'
        + f'<h1 class="chapter-title">{B.rich(pg.get("title", ph.get("name", "")))}</h1>'
        + f'<div class="chapter-lines">{lines}</div>'
        + f'<div class="chapter-grid">{grid}</div>'
        + "</div>"
        + _foot("人物一生", "左滑继续 →")
    )
    return f'<article {_page_attrs(pg, sp, extra_style=style)}>{inner}</article>'


def render_event(sp: dict, pg: dict) -> str:
    ph = pg.get("_phase") or {}
    color = ph.get("color", "#B83B2E")
    style = f"--phase:{color}"
    title = pg.get("title", "")
    tlen = len(title)
    tcls = "title" + (" len-l" if tlen > 15 else " len-m" if tlen > 11 else "")
    lead = f'<p class="lead">{B.rich(pg["lead"])}</p>' if pg.get("lead") else ""
    ctx = {"meta": sp["meta"], "theme": sp["theme"], "base_dir": sp.get("_base_dir", "")}
    blocks_html = "".join(B.render_block(b, ctx) for b in pg.get("blocks", []))
    era = pg.get("_era", "")
    right = f'{esc(era)} · {int(pg.get("_age", 0))} 岁'
    inner = (
        _top(ph.get("name", ""), right)
        + '<div class="content">'
        + f'<h1 class="{tcls}">{B.rich(title)}</h1>'
        + lead
        + f'<div class="blocks">{blocks_html}</div>'
        + "</div>"
        + _foot(_page_no(pg), "左滑继续 →")
    )
    return f'<article {_page_attrs(pg, sp, extra_style=style)}>{inner}</article>'


def render_quote(sp: dict, pg: dict) -> str:
    ph = pg.get("_phase") or {}
    color = ph.get("color", "#B83B2E")
    style = f"--phase:{color}"
    text = str(pg.get("text", ""))
    tlen = len(text)
    sz = "quote-text" + (" sz-s" if tlen > 44 else " sz-m" if tlen > 24 else "")
    by = f'<div class="quote-by">— {B.rich(pg["by"])}</div>' if pg.get("by") else ""
    note = f'<div class="quote-note">{B.rich(pg["note"])}</div>' if pg.get("note") else ""
    inner = (
        _top("", _page_no(pg))
        + '<div class="quote-main">'
        + '<div class="quote-mark">“</div>'
        + f'<p class="{sz}">{B.rich(text)}</p>'
        + by
        + note
        + "</div>"
        + _foot("人物一生", "左滑继续 →")
    )
    return f'<article {_page_attrs(pg, sp, extra_style=style)}>{inner}</article>'


def render_ending(sp: dict, pg: dict) -> str:
    ph = pg.get("_phase") or {}
    color = ph.get("color", "#B83B2E")
    style = f"--phase:{color}"
    closing = pg.get("closing") or []
    if isinstance(closing, str):
        closing = [closing]
    closing_html = (
        '<div class="ending-closing">' + "".join(f"<p>{B.rich(x)}</p>" for x in closing) + "</div>"
        if closing else ""
    )
    stats = pg.get("stats") or []
    stats_html = ""
    if stats:
        items = []
        for it in stats:
            unit = f'<span class="es-unit">{esc(it.get("unit", ""))}</span>' if it.get("unit") else ""
            items.append(
                '<div class="es-item">'
                f'<div><span class="es-num">{esc(it.get("num", ""))}</span>{unit}</div>'
                f'<div class="es-label">{B.rich(it.get("label", ""))}</div>'
                "</div>"
            )
        stats_html = f'<div class="ending-stats">{"".join(items)}</div>'
    facts = pg.get("facts") or []
    dossier = ""
    if facts:
        rows = "".join(
            f'<div class="dossier-row"><span class="d-label">{esc(f.get("label", ""))}</span>'
            f'<span class="d-value">{B.rich(f.get("value", ""))}</span></div>'
            for f in facts
        )
        dossier = f'<div class="dossier">{rows}</div>'
    sources = pg.get("sources") or sp["meta"].get("sources", "")
    sources_html = f'<div class="sources">{B.rich(sources)}</div>' if sources else ""
    inner = (
        _top("", _page_no(pg))
        + '<div class="ending-main">'
        + '<div class="ending-kicker">终 章</div>'
        + f'<h1 class="ending-title">{B.rich(pg.get("title", ""))}</h1>'
        + closing_html
        + stats_html
        + dossier
        + sources_html
        + "</div>"
        + _foot("人物一生", "完")
    )
    return f'<article {_page_attrs(pg, sp, extra_style=style)}>{inner}</article>'


def _css() -> str:
    with open(STYLE_PATH, "r", encoding="utf-8") as f:
        return f.read()


def _motion_js() -> str:
    with open(MOTION_PATH, "r", encoding="utf-8") as f:
        return f.read()


def build_pages(spec: dict, base_dir: str = "."):
    sp = prepare(spec)
    sp["_base_dir"] = base_dir
    renderers = {
        "cover": render_cover,
        "chapter": render_chapter,
        "event": render_event,
        "quote": render_quote,
        "ending": render_ending,
    }
    pages = []
    for pg in sp["pages"]:
        fn = renderers.get(pg["type"])
        if not fn:
            raise ValueError(f"未知页面类型：{pg['type']!r}")
        pages.append(fn(sp, pg))
    return pages, sp


def build_document(spec: dict, base_dir: str = ".", video: bool = False) -> str:
    pages, sp = build_pages(spec, base_dir)
    title = f'{sp.get("person", "人物")} · 人生轨迹'
    script = f"<script>\n{_motion_js()}\n</script>\n" if video else ""
    return (
        "<!doctype html>\n"
        '<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{esc(title)}</title>\n"
        f"<style>\n{_css()}\n</style>\n</head>\n"
        + ('<body class="video">\n' if video else "<body>\n")
        + '<main id="deck">\n' + "\n".join(pages) + "\n</main>\n"
        + script
        + "</body>\n</html>\n"
    )
