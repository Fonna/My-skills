#!/usr/bin/env python3
"""在真实浏览器里检查卡片 HTML：压字、出界、字号、字数、页数、内容密度。

    python check.py out/cards.html
    python check.py out/cards.html --strict
    python check.py out/cards.html --json

有错误返回 1，只有提醒返回 0（--strict 时提醒也返回 1）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import browser  # noqa: E402

JS = r"""
() => {
  const out = {pageCount: 0, pages: [], issues: [], fonts: {
    serif: document.fonts.check('16px "Noto Serif SC"'),
    sans: document.fonts.check('16px "Noto Sans SC"')
  }};
  const CJK = /[\u4e00-\u9fff]/g;
  const push = (p, kind, level, msg) => out.issues.push({page: p, kind, level, msg});
  const all = Array.from(document.querySelectorAll('.page'));
  out.pageCount = all.length;
  if (all.length > 18) push(0, '页数', 'error', `共 ${all.length} 页，超过小红书图文上限 18 页`);
  if (all.length < 4) push(0, '页数', 'error', `只有 ${all.length} 页，至少需要 4 页`);

  all.forEach((pg, idx) => {
    const pno = idx + 1;
    const pr = pg.getBoundingClientRect();
    const pw = Math.round(pr.width), ph = Math.round(pr.height);
    out.pages.push({index: pno, type: pg.dataset.type || '', visual: pg.dataset.visual === '1'});
    if (Math.abs(pw - 1080) > 0.6 || Math.abs(ph - 1440) > 0.6) {
      push(pno, '页面尺寸', 'error', `${pw}×${ph}，应为 1080×1440`);
    }
    const maxHz = parseInt(pg.dataset.maxHanzi || '100', 10);
    const ptype = pg.dataset.type || '';
    const hz = ((pg.innerText || '').match(CJK) || []).length;
    if (ptype !== 'cover' && ptype !== 'ending') {
      if (hz > maxHz + 15) push(pno, 'DENSE', 'error', `这一页 ${hz} 个汉字（建议 ≤${maxHz}）`);
      else if (hz > maxHz) push(pno, 'DENSE', 'warn', `这一页 ${hz} 个汉字（建议 ≤${maxHz}）`);
    }

    const items = [];
    const walker = document.createTreeWalker(pg, NodeFilter.SHOW_TEXT, {
      acceptNode(n) {
        if (!n.nodeValue || !n.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        const el = n.parentElement;
        if (!el || el.closest('[aria-hidden="true"]')) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    let node;
    while ((node = walker.nextNode())) {
      const el = node.parentElement;
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) continue;
      const fs = parseFloat(cs.fontSize);
      const range = document.createRange();
      range.selectNodeContents(node);
      const rawRects = Array.from(range.getClientRects()).filter(r => r.width > 0.5 && r.height > 0.5);
      if (!rawRects.length) continue;
      // Range 返回的是字体度量框（约为 1.44em），按字形墨迹收紧到 0.9em 再测
      const rects = rawRects.map(r => {
        const pad = Math.max(0, (r.height - fs * 0.9) / 2);
        return {left: r.left, right: r.right, top: r.top + pad, bottom: r.bottom - pad};
      });
      const txt = node.nodeValue.trim().replace(/\s+/g, ' ').slice(0, 36);
      items.push({text: txt, el, fs, rects});
      if (fs < 23.5) push(pno, '字太小', 'error', `「${txt}」实际 ${fs.toFixed(0)}px（下限 24px）`);
      for (const r of rects) {
        if (r.left < pr.left - 1 || r.right > pr.right + 1 || r.top < pr.top - 1 || r.bottom > pr.bottom + 1) {
          push(pno, '出界', 'error', `「${txt}」超出画布`);
        } else if (r.left < pr.left + 40 || r.right > pr.right - 40 || r.top < pr.top + 40 || r.bottom > pr.bottom - 40) {
          push(pno, '贴边', 'warn', `「${txt}」距边不足 40px`);
        }
      }
    }

    for (let a = 0; a < items.length; a++) {
      for (let b = a + 1; b < items.length; b++) {
        const A = items[a], B = items[b];
        if (A.el === B.el || A.el.contains(B.el) || B.el.contains(A.el)) continue;
        for (const ra of A.rects) for (const rb of B.rects) {
          const ox = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left);
          const oy = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
          if (ox > 2 && oy > 2) {
            push(pno, '压字', 'error', `「${A.text}」×「${B.text}」重叠 ${ox.toFixed(0)}×${oy.toFixed(0)}px`);
          } else if (oy > 10 && ox <= 0 && ox > -4) {
            push(pno, '太挤', 'warn', `「${A.text}」与「${B.text}」间距 ${(-ox).toFixed(0)}px`);
          }
        }
      }
    }

    if ((pg.dataset.type || '') === 'event') {
      const content = pg.querySelector('.content');
      const blocks = pg.querySelector('.blocks');
      if (content && blocks && blocks.children.length) {
        const cr = content.getBoundingClientRect();
        const cs = getComputedStyle(content);
        const topPad = parseFloat(cs.paddingTop) || 0;
        const titleEl = content.querySelector('.title');
        const leadEl = content.querySelector('.lead');
        const titleH = titleEl ? titleEl.getBoundingClientRect().height : 0;
        let leadH = 0;
        if (leadEl) {
          const lcs = getComputedStyle(leadEl);
          leadH = leadEl.getBoundingClientRect().height + (parseFloat(lcs.marginTop) || 0);
        }
        const bcs = getComputedStyle(blocks);
        const gap = parseFloat(bcs.rowGap) || 0;
        const marginTop = parseFloat(bcs.marginTop) || 0;
        const kids = Array.from(blocks.children);
        const used = kids.reduce((sum, k) => sum + k.getBoundingClientRect().height, 0) + gap * (kids.length - 1);
        const avail = Math.max(1, cr.height - topPad - titleH - leadH - marginTop);
        const ratio = used / avail;
        if (ratio > 1.002) push(pno, '溢出', 'error', `内容超出内容区 ${(ratio * 100 - 100).toFixed(0)}%`);
        if (ratio < 0.25) push(pno, 'SPARSE', 'warn', `内容只占可用高度 ${(ratio * 100).toFixed(0)}%（建议 ≥25%）`);
      }
    }

    pg.querySelectorAll('img').forEach(img => {
      if (!img.complete || img.naturalWidth === 0) {
        push(pno, '图片', 'error', `图片未加载：${img.getAttribute('alt') || ''}`);
      }
    });
  });
  return out;
}
"""


def _dedupe(issues):
    seen, out = set(), []
    for it in issues:
        key = (it["page"], it["kind"], it["msg"])
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    out.sort(key=lambda x: (x["page"], 0 if x["level"] == "error" else 1, x["kind"], x["msg"]))
    return out


def collect(html_path: str) -> dict:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = browser.launch(pw)
        pg = br.new_page(viewport={"width": 1080, "height": 1440}, device_scale_factor=1)
        pg.goto(Path(html_path).resolve().as_uri(), wait_until="load")
        pg.evaluate("document.fonts.ready.then(() => 1)")
        data = pg.evaluate(JS)
        br.close()

    issues = _dedupe(data["issues"])
    fonts = data.get("fonts") or {}
    if not (fonts.get("serif") and fonts.get("sans")):
        issues.append({
            "page": 0,
            "kind": "字体",
            "level": "warn",
            "msg": "未检测到 Noto Serif SC / Noto Sans SC，已回退到其他字体，字形可能与预期不同",
        })
    # 静态节奏检查：连续两页纯文字事件页
    run = 0
    for page in data["pages"]:
        if page["type"] == "event":
            if page["visual"]:
                run = 0
            else:
                run += 1
                if run >= 2:
                    issues.append({"page": page["index"], "kind": "MONOTONE", "level": "warn",
                                   "msg": "连着两页都是纯文字页，中间换一页带图或带数字的"})
        else:
            run = 0
    issues = _dedupe(issues)
    return {"pageCount": data["pageCount"], "pages": data["pages"], "issues": issues}


def check_html(html_path: str, strict: bool = False, quiet: bool = False) -> int:
    try:
        result = collect(html_path)
    except ImportError as e:
        raise SystemExit("需要 playwright：请用 `uv run --with playwright python check.py ...`，或 `pip install playwright`。") from e
    issues = result["issues"]
    errors = [i for i in issues if i["level"] == "error"]
    warnings = [i for i in issues if i["level"] != "error"]
    if not quiet:
        print(f"检查 {html_path}（{result['pageCount']} 页）")
        for it in issues:
            tag = "要改" if it["level"] == "error" else "提醒"
            where = f"页 {it['page']:02d}" if it["page"] else "全局"
            print(f"  [{where}] {tag}  {it['kind']}  {it['msg']}")
        print(f"{result['pageCount']} 页检查完成：{len(errors)} 处要改，{len(warnings)} 处提醒")
    return 1 if errors or (strict and warnings) else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html")
    ap.add_argument("--strict", action="store_true", help="有提醒也算失败")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    a = ap.parse_args()
    if a.json:
        try:
            result = collect(a.html)
        except ImportError as e:
            raise SystemExit("需要 playwright：请用 `uv run --with playwright python check.py ...`。") from e
        print(json.dumps(result, ensure_ascii=False, indent=2))
        errors = [i for i in result["issues"] if i["level"] == "error"]
        warnings = [i for i in result["issues"] if i["level"] != "error"]
        sys.exit(1 if errors or (a.strict and warnings) else 0)
    sys.exit(check_html(a.html, strict=a.strict))


if __name__ == "__main__":
    main()
