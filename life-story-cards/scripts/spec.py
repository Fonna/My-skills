"""人生轨迹图文卡片：数据加载、校验与派生字段。

这个模块不依赖 Playwright，可以单独导入做单元测试。
"""
from __future__ import annotations

import copy
import json
import math
import os
import re

THEMES = ("ink", "night", "rose", "forest")
THEME_DEFAULT = "ink"

PHASE_PALETTES = {
    "ink": ["#B83B2E", "#2E6B5C", "#A97924", "#3D5D8A", "#774B7E", "#4F6A3A"],
    "night": ["#D9A441", "#5FA2C0", "#D96C5F", "#86B58A", "#AD86C4", "#D8CFB8"],
    "rose": ["#AC3A52", "#3E5873", "#8B6A3E", "#4C7464", "#735374", "#BD6740"],
    "forest": ["#B4512A", "#2E5A44", "#3D6683", "#88752C", "#674B76", "#A03C49"],
}

PAGE_TYPES = ("cover", "chapter", "event", "quote", "ending")
BLOCK_TYPES = (
    "stat", "timeline", "text", "bullets", "chips", "quote",
    "life_grid", "calendar", "bars", "compare", "scale", "curve",
    "people", "icons", "image", "spacer",
)
TEXT_ONLY_BLOCKS = {"text", "bullets", "chips", "timeline"}
VISUAL_BLOCKS = set(BLOCK_TYPES) - TEXT_ONLY_BLOCKS - {"spacer"}

MAX_PAGES = 18
MIN_PAGES = 4
MIN_FONT = 24
MAX_HANZI_WARN = 100
MAX_HANZI_ERROR = 115


def hanzi_count(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text or ""))


def is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def load_spec(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _walk_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("id", "icon", "src", "color", "theme", "phase", "type", "kind", "fit", "alt"):
                continue
            yield from _walk_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_strings(v)


def page_hanzi(page: dict) -> int:
    return sum(hanzi_count(s) for s in _walk_strings(page))


def page_is_visual(page: dict) -> bool:
    return any(b.get("type") in VISUAL_BLOCKS for b in page.get("blocks", []))


def validate(spec: dict, base_dir: str = ".", icon_names=None):
    """返回 (errors, warnings)。所有信息都用中文写清楚。"""
    errors, warnings = [], []

    if not isinstance(spec, dict):
        return ["spec 必须是 JSON 对象"], []

    # ---- 顶层与 meta
    person = spec.get("person")
    if not isinstance(person, str) or not person.strip():
        errors.append("缺少 person（人物名）")
    theme = spec.get("theme", THEME_DEFAULT)
    if theme not in THEMES:
        errors.append(f"未知主题 theme={theme!r}，可选：{', '.join(THEMES)}")
        theme = THEME_DEFAULT

    meta = spec.get("meta")
    if not isinstance(meta, dict):
        errors.append("缺少 meta 对象")
        meta = {}
    birth, end = meta.get("birth"), meta.get("end")
    if not is_num(birth):
        errors.append("meta.birth 必须是数字年份（如 1930.68）")
        birth = 0.0
    if not is_num(end):
        errors.append("meta.end 必须是数字年份（如 2021.39）")
        end = 0.0
    if is_num(birth) and is_num(end) and end < birth:
        errors.append("meta.end 不能早于 meta.birth")

    max_hanzi = meta.get("max_hanzi", MAX_HANZI_WARN)
    if not isinstance(max_hanzi, int) or max_hanzi < 40:
        errors.append("meta.max_hanzi 必须是 >= 40 的整数")
        max_hanzi = MAX_HANZI_WARN
    if "ongoing" in meta and not isinstance(meta["ongoing"], bool):
        errors.append("meta.ongoing 必须是 true / false")
    for key in ("life_line", "sources"):
        if key in meta and not isinstance(meta[key], str):
            errors.append(f"meta.{key} 必须是字符串")
    if "route" in meta and (not isinstance(meta["route"], list) or not all(isinstance(x, str) for x in meta["route"])):
        errors.append("meta.route 必须是字符串数组")

    phases = spec.get("phases")
    if not isinstance(phases, list) or not phases:
        errors.append("缺少 phases（人生阶段列表）")
        phases = []
    phase_ids, last_to = set(), None
    for i, ph in enumerate(phases):
        if not isinstance(ph, dict):
            errors.append(f"phases[{i}] 必须是对象")
            continue
        pid = ph.get("id")
        if not isinstance(pid, str) or not pid:
            errors.append(f"phases[{i}] 缺少 id")
        elif pid in phase_ids:
            errors.append(f"phases[{i}] 的 id 重复：{pid}")
        else:
            phase_ids.add(pid)
        if not isinstance(ph.get("name"), str) or not ph["name"].strip():
            errors.append(f"phases[{i}] 缺少 name")
        if "color" in ph and not isinstance(ph["color"], str):
            errors.append(f"phases[{i}].color 必须是颜色字符串（如 #B83B2E）")
        if "code" in ph and not isinstance(ph["code"], str):
            errors.append(f"phases[{i}].code 必须是字符串")
        to = ph.get("to")
        if not is_num(to):
            errors.append(f"phases[{i}] 缺少数字字段 to")
        else:
            if last_to is not None and to <= last_to:
                errors.append(f"phases[{i}].to 必须严格递增")
            if end and to < end - 1e-6 and i == len(phases) - 1:
                errors.append("最后一个阶段的 to 必须 >= meta.end")
            last_to = to

    # ---- 页面
    pages = spec.get("pages")
    if not isinstance(pages, list) or not pages:
        errors.append("缺少 pages（页面列表）")
        pages = []
    n = len(pages)
    if n > MAX_PAGES:
        errors.append(f"共 {n} 页，超过小红书图文上限 {MAX_PAGES} 页")
    if n < MIN_PAGES:
        errors.append(f"至少需要 {MIN_PAGES} 页，当前 {n} 页")
    elif n < 8:
        warnings.append(f"只有 {n} 页，故事可能太赶；建议 12~18 页")
    if pages:
        if pages[0].get("type") != "cover":
            errors.append("第一页必须是 cover 封面")
        if pages[-1].get("type") != "ending":
            errors.append("最后一页必须是 ending 结尾页")

    valid_icons = set(icon_names or ())
    plain_run = 0
    for i, pg in enumerate(pages, 1):
        if not isinstance(pg, dict):
            errors.append(f"pages[{i}] 必须是对象")
            continue
        ptype = pg.get("type", "event")
        if ptype not in PAGE_TYPES:
            errors.append(f"第 {i} 页 type={ptype!r} 不认识，可选：{', '.join(PAGE_TYPES)}")
            continue
        if ptype == "cover":
            plain_run = 0
            for key in ("name", "subtitle", "hook"):
                if key in pg and not isinstance(pg[key], str):
                    errors.append(f"第 {i} 页 cover.{key} 必须是字符串")
            news = pg.get("news")
            if news is not None and not isinstance(news, dict):
                errors.append(f"第 {i} 页 cover.news 必须是对象 {{date, text}}")
            count = pg.get("count")
            if count is not None and not isinstance(count, dict):
                errors.append(f"第 {i} 页 cover.count 必须是对象 {{value, unit, label}}")
            route = pg.get("route")
            if route is not None and (not isinstance(route, list) or not all(isinstance(x, str) for x in route)):
                errors.append(f"第 {i} 页 cover.route 必须是字符串数组")
            art = pg.get("image")
            if art is not None:
                if not isinstance(art, dict):
                    errors.append(f"第 {i} 页 cover.image 必须是对象 {{src, alt?, height?, caption?}}")
                else:
                    src = art.get("src")
                    if not isinstance(src, str) or not src.strip():
                        errors.append(f"第 {i} 页 cover.image 缺少 src")
                    elif not src.startswith("data:"):
                        full = src if os.path.isabs(src) else os.path.join(base_dir, src)
                        if not os.path.exists(full):
                            errors.append(f"第 {i} 页 cover.image 找不到文件：{src}")
                    if "ai_generated" in art and not isinstance(art["ai_generated"], bool):
                        errors.append(f"第 {i} 页 cover.image.ai_generated 必须是 true / false")
                    if "ai_label" in art and not isinstance(art["ai_label"], str):
                        errors.append(f"第 {i} 页 cover.image.ai_label 必须是字符串")
            continue
        if ptype == "chapter":
            plain_run = 0
            if pg.get("phase") not in phase_ids:
                errors.append(f"第 {i} 页 chapter 的 phase={pg.get('phase')!r} 不存在")
            lines = pg.get("lines", [])
            if not isinstance(lines, list) or not all(isinstance(x, str) for x in lines):
                errors.append(f"第 {i} 页 chapter.lines 必须是字符串数组")
                lines = []
            for ln in lines:
                if isinstance(ln, str) and hanzi_count(ln) > 22:
                    warnings.append(f"第 {i} 页章节文案偏长（{hanzi_count(ln)} 字），建议 22 字以内")
            if "title" in pg and not isinstance(pg["title"], str):
                errors.append(f"第 {i} 页 chapter.title 必须是字符串")
            continue
        if ptype == "quote":
            plain_run = 0
            if not isinstance(pg.get("text"), str) or not pg["text"].strip():
                errors.append(f"第 {i} 页 quote 缺少 text")
            for key in ("by", "note"):
                if key in pg and not isinstance(pg[key], str):
                    errors.append(f"第 {i} 页 quote.{key} 必须是字符串")
            continue
        if ptype == "ending":
            plain_run = 0
            closing = pg.get("closing")
            if closing is not None and not (
                isinstance(closing, str) or (isinstance(closing, list) and all(isinstance(x, str) for x in closing))
            ):
                errors.append(f"第 {i} 页 ending.closing 必须是字符串或字符串数组")
            for key in ("stats", "facts"):
                if key in pg and (not isinstance(pg[key], list) or not all(isinstance(x, dict) for x in pg[key])):
                    errors.append(f"第 {i} 页 ending.{key} 必须是对象数组")
            for key in ("title", "sources"):
                if key in pg and not isinstance(pg[key], str):
                    errors.append(f"第 {i} 页 ending.{key} 必须是字符串")
            continue

        # event
        at = pg.get("at")
        if not is_num(at):
            errors.append(f"第 {i} 页 event 缺少数字字段 at")
        elif is_num(birth) and is_num(end) and not (birth - 0.01 <= at <= end + 0.01):
            warnings.append(f"第 {i} 页 at={at} 超出人物生卒范围")
        if not isinstance(pg.get("title"), str) or not pg["title"].strip():
            errors.append(f"第 {i} 页 event 缺少 title")
        elif hanzi_count(pg["title"]) > 12:
            warnings.append(f"第 {i} 页标题偏长（{hanzi_count(pg['title'])} 字），建议 10 字左右")
        for key in ("lead", "era"):
            if key in pg and not isinstance(pg[key], str):
                errors.append(f"第 {i} 页 event.{key} 必须是字符串")
        blocks = pg.get("blocks")
        if not isinstance(blocks, list) or not blocks:
            errors.append(f"第 {i} 页 event 缺少 blocks")
            blocks = []
        else:
            for j, b in enumerate(blocks, 1):
                if not isinstance(b, dict):
                    errors.append(f"第 {i} 页第 {j} 个块必须是对象")
                    continue
                btype = b.get("type")
                if btype not in BLOCK_TYPES:
                    errors.append(f"第 {i} 页第 {j} 个块 type={btype!r} 不认识，可选：{', '.join(BLOCK_TYPES)}")
                    continue
                _validate_block(b, i, j, ptype, base_dir, valid_icons, errors, warnings)
        hz = page_hanzi(pg)
        if hz > max_hanzi + (MAX_HANZI_ERROR - MAX_HANZI_WARN):
            errors.append(f"第 {i} 页约 {hz} 个汉字，超过上限 {max_hanzi} 太多，请删到 {max_hanzi} 以内或拆页")
        elif hz > max_hanzi:
            warnings.append(f"第 {i} 页约 {hz} 个汉字，超过建议上限 {max_hanzi}")
        if blocks and not page_is_visual(pg):
            plain_run += 1
            if plain_run >= 2:
                warnings.append(f"第 {i} 页连着上一页都是纯文字页（MONOTONE），中间换一页带图或带数字的")
        else:
            plain_run = 0

    # ---- 发布文案
    pub = spec.get("publish")
    if pub is not None:
        if not isinstance(pub, dict):
            errors.append("publish 必须是对象")
        else:
            title = pub.get("title", "")
            if not isinstance(title, str) or not title.strip():
                errors.append("publish.title 不能为空")
            elif len(title) > 20:
                errors.append(f"publish.title 共 {len(title)} 字，小红书标题上限 20 字")
            body = pub.get("body", "")
            if not isinstance(body, str):
                errors.append("publish.body 必须是字符串")
            elif len(body) > 1000:
                errors.append(f"publish.body 共 {len(body)} 字，小红书正文上限 1000 字")
            tags = pub.get("tags", [])
            if not isinstance(tags, list):
                errors.append("publish.tags 必须是字符串数组")
            elif len(tags) > 8:
                warnings.append(f"话题标签 {len(tags)} 个，建议 4~6 个")

    forbid = spec.get("forbid")
    if forbid is not None and (not isinstance(forbid, list) or not all(isinstance(x, str) for x in forbid)):
        errors.append("forbid 必须是字符串数组")

    ai = spec.get("ai")
    if ai is not None and not isinstance(ai, dict):
        errors.append("ai 必须是对象（model / generated_at / note 等）")

    return errors, warnings


def _validate_block(b, page_no, block_no, ptype, base_dir, valid_icons, errors, warnings):
    where = f"第 {page_no} 页第 {block_no} 个块"
    t = b.get("type")
    if t == "stat":
        items = b.get("items")
        if not isinstance(items, list) or not items:
            errors.append(f"{where} stat 缺少 items")
            return
        if len(items) > 3:
            warnings.append(f"{where} stat 超过 3 项，建议 1~3 项")
        for it in items:
            if not isinstance(it, dict) or "num" not in it or "label" not in it:
                errors.append(f"{where} stat 的每一项需要 num 和 label")
    elif t == "timeline":
        items = b.get("items")
        if not isinstance(items, list) or not items:
            errors.append(f"{where} timeline 缺少 items")
            return
        if len(items) > 4:
            warnings.append(f"{where} timeline 超过 4 条，建议拆页")
        for it in items:
            if not isinstance(it, dict) or not it.get("title"):
                errors.append(f"{where} timeline 的每一项需要 title")
    elif t == "text":
        if not b.get("lines") and not b.get("text"):
            errors.append(f"{where} text 需要 lines 或 text")
    elif t in ("bullets", "chips"):
        items = b.get("items")
        if not isinstance(items, list) or not items:
            errors.append(f"{where} {t} 缺少 items")
        elif not all(isinstance(x, str) for x in items):
            errors.append(f"{where} {t} 的 items 必须是字符串数组")
    elif t == "quote":
        if not str(b.get("text", "")).strip():
            errors.append(f"{where} quote 缺少 text")
    elif t == "life_grid":
        if not is_num(b.get("from")) or not is_num(b.get("to")):
            errors.append(f"{where} life_grid 需要数字 from / to")
        elif b["from"] > b["to"]:
            errors.append(f"{where} life_grid.from 不能大于 to")
    elif t == "calendar":
        total = b.get("total")
        if not isinstance(total, int) or total <= 0 or total > 120:
            errors.append(f"{where} calendar.total 必须是 1~120 的整数")
    elif t in ("bars", "compare", "scale"):
        items = b.get("items")
        if not isinstance(items, list) or not items:
            errors.append(f"{where} {t} 缺少 items")
            return
        for it in items:
            if not isinstance(it, dict) or "label" not in it or not is_num(it.get("value")):
                errors.append(f"{where} {t} 每一项需要 label 和数字 value")
    elif t == "curve":
        pts = b.get("points")
        if not isinstance(pts, list) or len(pts) < 2 or not all(isinstance(p, list) and len(p) == 2 and is_num(p[0]) and is_num(p[1]) for p in pts):
            errors.append(f"{where} curve.points 至少 2 个 [x, y] 数字对")
    elif t == "people":
        items = b.get("items")
        if not isinstance(items, list) or not items:
            errors.append(f"{where} people 缺少 items")
        else:
            for it in items:
                if not isinstance(it, dict) or not it.get("name"):
                    errors.append(f"{where} people 每一项需要 name")
    elif t == "icons":
        items = b.get("items")
        if not isinstance(items, list) or not items:
            errors.append(f"{where} icons 缺少 items")
        else:
            for it in items:
                if not isinstance(it, dict) or not it.get("icon") or not it.get("label"):
                    errors.append(f"{where} icons 每一项需要 icon 和 label")
                elif valid_icons and it.get("icon") not in valid_icons:
                    errors.append(f"{where} icon={it.get('icon')!r} 不存在，可选：{', '.join(sorted(valid_icons))}")
    elif t == "image":
        src = b.get("src")
        if not isinstance(src, str) or not src.strip():
            errors.append(f"{where} image 缺少 src")
        elif not src.startswith("data:"):
            full = src if os.path.isabs(src) else os.path.join(base_dir, src)
            if not os.path.exists(full):
                errors.append(f"{where} image 找不到文件：{src}")
        if "ai_generated" in b and not isinstance(b["ai_generated"], bool):
            errors.append(f"{where} image.ai_generated 必须是 true / false")
        if "ai_label" in b and not isinstance(b["ai_label"], str):
            errors.append(f"{where} image.ai_label 必须是字符串")
    elif t == "spacer":
        h = b.get("h", 24)
        if not is_num(h) or h <= 0 or h > 600:
            errors.append(f"{where} spacer.h 必须是 1~600 的数字")


def phase_at(phases, at):
    for ph in phases:
        if at <= ph["to"]:
            return ph
    return phases[-1]


def prepare(spec: dict) -> dict:
    """补齐阶段起止、颜色、页码、年龄、当前阶段等派生字段。"""
    sp = copy.deepcopy(spec)
    theme = sp.get("theme", THEME_DEFAULT)
    if theme not in THEMES:
        theme = THEME_DEFAULT
    sp["theme"] = theme
    palette = PHASE_PALETTES[theme]
    meta = sp.setdefault("meta", {})
    meta.setdefault("ongoing", False)
    meta.setdefault("max_hanzi", MAX_HANZI_WARN)
    meta.setdefault("route", [])
    meta.setdefault("life_line", "")
    meta.setdefault("sources", "")

    phases = sp.get("phases", [])
    prev = None
    for i, ph in enumerate(phases):
        ph.setdefault("id", f"p{i + 1}")
        ph.setdefault("name", f"阶段 {i + 1}")
        ph.setdefault("code", ph["name"][0])
        ph["from"] = meta["birth"] if i == 0 else prev
        prev = ph["to"]
        if not ph.get("color"):
            ph["color"] = palette[i % len(palette)]
        ph["_index"] = i + 1

    pages = sp.get("pages", [])
    total = len(pages)
    for i, pg in enumerate(pages, 1):
        pg["_index"] = i
        pg["_total"] = total
        pg["_no"] = f"{i:02d}"
        pg.setdefault("type", "event")
        if pg["type"] == "cover":
            pg["name"] = pg.get("name") or sp.get("person", "")
            pg.setdefault("subtitle", "的一生")
            pg.setdefault("hook", meta.get("life_line", ""))
            pg["_birth_year"] = int(math.floor(meta["birth"]))
            pg["_end_year"] = int(math.floor(meta["end"]))
            pg["_span"] = f"{pg['_birth_year']}—{pg['_end_year']}"
            pg.setdefault("count", {
                "value": pg["_end_year"] - pg["_birth_year"],
                "unit": "年",
                "label": "走过一生",
            })
            pg["_route"] = pg.get("route") or meta.get("route", [])
        elif pg["type"] == "chapter":
            ph = next((p for p in phases if p["id"] == pg.get("phase")), phases[0] if phases else {})
            pg["_phase"] = ph
            pg["_from_year"] = int(math.floor(ph.get("from", meta["birth"])))
            pg["_to_year"] = int(math.floor(ph.get("to", meta["end"])))
            pg["_age_from"] = max(0, int(math.floor(ph.get("from", meta["birth"]) - meta["birth"])))
            pg["_age_to"] = max(0, int(math.floor(ph.get("to", meta["end"]) - meta["birth"])))
            pg.setdefault("title", ph.get("name", ""))
        elif pg["type"] == "event":
            at = pg.get("at", meta["end"])
            pg["_at"] = at
            pg["_phase"] = phase_at(phases, at) if phases else {}
            pg["_age"] = pg.get("age", max(0, int(math.floor(at - meta["birth"]))))
            pg["_era"] = pg.get("era", str(int(math.floor(at))))
            pg["_visual"] = 1 if page_is_visual(pg) else 0
        elif pg["type"] == "quote":
            if "at" in pg and phases:
                pg["_phase"] = phase_at(phases, pg["at"])
            else:
                pg["_phase"] = phases[-1] if phases else {}
        elif pg["type"] == "ending":
            pg["_phase"] = phases[-1] if phases else {}
    return sp


def format_age(age) -> str:
    return f"{int(age)} 岁"
