/* 竖版视频动效：WAAPI 入场动画 + 连续滚动相机 + 确定性时间轴 __seek(t)。
 * 只在 video 模式由 record.py 调用 window.__initMotion(schedule)，普通打开 HTML 时保持静态最终态。 */
(() => {
  const EASE = 'cubic-bezier(0.22, 1, 0.36, 1)';
  const EASE_SOFT = 'cubic-bezier(0.4, 0, 0.2, 1)';
  const anims = [];
  const counters = [];
  let schedule = null;

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const finalOpacity = (el) => {
    const v = parseFloat(getComputedStyle(el).opacity);
    return Number.isFinite(v) ? v : 1;
  };

  function animate(el, frames, start, dur, easing) {
    if (!el) return;
    const ms = Math.max(1, Math.round(dur * 1000));
    const a = el.animate(frames, { duration: ms, easing: easing || EASE, fill: 'both' });
    a.pause();
    a.currentTime = 0;
    anims.push({ a, start, dur });
  }

  function fadeUp(el, start, dur = 0.42, dy = 16) {
    if (!el) return;
    const op = finalOpacity(el);
    animate(el, [
      { opacity: 0, transform: `translateY(${dy}px)` },
      { opacity: op, transform: 'translateY(0px)' },
    ], start, dur, EASE);
  }

  function fadeIn(el, start, dur = 0.36) {
    if (!el) return;
    const op = finalOpacity(el);
    animate(el, [{ opacity: 0 }, { opacity: op }], start, dur, EASE_SOFT);
  }

  function pop(el, start, dur = 0.32) {
    if (!el) return;
    const op = finalOpacity(el);
    animate(el, [
      { opacity: 0, transform: 'scale(0.86)' },
      { opacity: op, transform: 'scale(1)' },
    ], start, dur, EASE);
  }

  function growX(el, start, dur = 0.52) {
    if (!el) return;
    el.style.transformOrigin = 'left center';
    animate(el, [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], start, dur, EASE);
  }

  function each(root, sel, fn) {
    if (!root) return;
    root.querySelectorAll(sel).forEach((el, i) => fn(el, i));
  }

  function parseCounter(el) {
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = w.nextNode())) {
      const m = (n.nodeValue || '').match(/^([\d][\d,]*(?:\.\d+)?)/);
      if (m) {
        const to = parseFloat(m[1].replace(/,/g, ''));
        if (Number.isFinite(to)) return { node: n, to, raw: m[1] };
      }
    }
    return null;
  }

  function fmtCount(v, raw) {
    const dec = (raw.split('.')[1] || '').length;
    let s = dec ? v.toFixed(dec) : String(Math.round(v));
    if (raw.includes(',')) {
      s = Number(s).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec });
    }
    return s;
  }

  function addCounter(el, start, dur = 0.9) {
    if (!el) return;
    const parsed = parseCounter(el);
    if (!parsed) return;
    counters.push({ node: parsed.node, from: 0, to: parsed.to, raw: parsed.raw, start, dur });
    const op = finalOpacity(el);
    animate(el, [{ opacity: 0 }, { opacity: op }], start - 0.06, 0.24, EASE_SOFT);
  }

  function pageBase(idx) {
    if (idx === 0) return 0.15;
    const prev = schedule.pages[idx - 1];
    return (prev ? prev.leave : 0) + 0.08;
  }

  function initPage(page, idx) {
    const base = pageBase(idx);
    const type = page.dataset.type || '';
    const $ = (sel) => page.querySelector(sel);
    const $$ = (sel) => Array.from(page.querySelectorAll(sel));

    fadeIn($('.top'), base, 0.3);
    fadeIn($('.foot'), base + 0.04, 0.3);

    if (type === 'cover') {
      fadeUp($('.cover-kicker'), base + 0.08, 0.38, 10);
      fadeUp($('.cover-name'), base + 0.14, 0.52, 26);
      fadeUp($('.cover-hook'), base + 0.36, 0.44, 18);
      fadeUp($('.cover-news'), base + 0.5, 0.42, 16);
      fadeUp($('.cover-art'), base + 0.62, 0.48, 16);
      $$('.band-seg').forEach((el, i) => growX(el, base + 0.86 + i * 0.1, 0.5));
      $$('.band-name').forEach((el, i) => fadeUp(el, base + 1.02 + i * 0.08, 0.32, 6));
      addCounter($('.cc-num'), base + 0.86, 1.0);
      fadeUp($('.cc-unit'), base + 1.0, 0.36, 8);
      fadeUp($('.cc-label'), base + 1.06, 0.36, 8);
      fadeIn($('.cover-foot'), base + 1.16, 0.34);
      return;
    }

    if (type === 'chapter') {
      fadeUp($('.chapter-no'), base + 0.04, 0.46, 10);
      fadeUp($('.chapter-kicker'), base + 0.16, 0.4, 10);
      fadeUp($('.chapter-title'), base + 0.24, 0.52, 22);
      $$('.chapter-lines p').forEach((el, i) => fadeUp(el, base + 0.42 + i * 0.11, 0.42, 12));
      fadeUp($('.chapter-grid'), base + 0.56, 0.48, 14);
      each(page, '.lg-grid .cell.on', (el, i) => pop(el, base + 0.72 + i * 0.026, 0.22));
      return;
    }

    if (type === 'quote') {
      fadeUp($('.quote-mark'), base + 0.06, 0.46, 12);
      fadeUp($('.quote-text'), base + 0.16, 0.62, 22);
      fadeUp($('.quote-by'), base + 0.52, 0.42, 12);
      fadeUp($('.quote-note'), base + 0.66, 0.38, 8);
      return;
    }

    if (type === 'ending') {
      fadeUp($('.ending-kicker'), base + 0.06, 0.38, 8);
      fadeUp($('.ending-title'), base + 0.14, 0.52, 22);
      $$('.ending-closing p').forEach((el, i) => fadeUp(el, base + 0.34 + i * 0.12, 0.42, 12));
      $$('.es-item').forEach((el, i) => {
        const st = base + 0.56 + i * 0.1;
        pop(el, st, 0.34);
        addCounter(el.querySelector('.es-num'), st + 0.08, 0.9);
      });
      $$('.dossier-row').forEach((el, i) => fadeUp(el, base + 0.86 + i * 0.1, 0.36, 10));
      fadeUp($('.sources'), base + 1.12, 0.4, 8);
      return;
    }

    // event
    fadeUp($('.title'), base + 0.06, 0.5, 22);
    fadeUp($('.lead'), base + 0.2, 0.42, 14);
    $$('.blocks > .block').forEach((blk, i) => {
      const st = base + 0.36 + i * 0.14;
      fadeUp(blk, st, 0.38, 14);
      const kind = blk.dataset.block || '';
      const $$b = (sel) => Array.from(blk.querySelectorAll(sel));
      if (kind === 'stat') {
        $$b('.stat-item').forEach((el, j) => {
          const s = st + 0.06 + j * 0.1;
          pop(el, s, 0.32);
          addCounter(el.querySelector('.stat-num'), s + 0.08, 0.9);
        });
      } else if (kind === 'timeline') {
        $$b('.tl-item').forEach((el, j) => fadeUp(el, st + 0.08 + j * 0.12, 0.42, 12));
      } else if (kind === 'text') {
        $$b('.para').forEach((el, j) => fadeUp(el, st + 0.05 + j * 0.1, 0.38, 10));
      } else if (kind === 'bullets') {
        $$b('.bullet-list li').forEach((el, j) => fadeUp(el, st + 0.06 + j * 0.09, 0.36, 10));
      } else if (kind === 'chips') {
        $$b('.chip').forEach((el, j) => pop(el, st + 0.08 + j * 0.06, 0.28));
      } else if (kind === 'quote') {
        fadeUp(blk.querySelector('.bq-text'), st + 0.08, 0.42, 10);
        fadeUp(blk.querySelector('.bq-by'), st + 0.2, 0.34, 8);
      } else if (kind === 'life_grid') {
        each(blk, '.lg-grid .cell.on', (el, j) => pop(el, st + 0.1 + j * 0.028, 0.22));
      } else if (kind === 'calendar') {
        each(blk, '.cal-grid .day.done, .cal-grid .day.hot', (el, j) => pop(el, st + 0.1 + j * 0.03, 0.22));
      } else if (kind === 'bars') {
        $$b('.bar-fill').forEach((el, j) => {
          const final = el.style.height || '0%';
          animate(el, [{ height: '0%' }, { height: final }], st + 0.12 + j * 0.08, 0.76, EASE);
        });
        $$b('.bar-val').forEach((el, j) => fadeUp(el, st + 0.1 + j * 0.08, 0.32, 8));
        $$b('.bar-label').forEach((el, j) => fadeUp(el, st + 0.18 + j * 0.06, 0.32, 8));
      } else if (kind === 'compare' || kind === 'scale') {
        const sel = kind === 'compare' ? '.cmp-fill' : '.sc-fill';
        $$b(sel).forEach((el, j) => {
          const final = el.style.width || '0%';
          animate(el, [{ width: '0%' }, { width: final }], st + 0.12 + j * 0.08, 0.72, EASE);
        });
        $$b(kind === 'compare' ? '.cmp-label, .cmp-val' : '.sc-label, .sc-val').forEach((el, j) => {
          fadeUp(el, st + 0.08 + Math.floor(j / 2) * 0.08, 0.32, 8);
        });
      } else if (kind === 'curve') {
        $$b('.curve-svg .line').forEach((el) => {
          try {
            const len = el.getTotalLength();
            el.style.strokeDasharray = `${len} ${len}`;
            animate(el, [{ strokeDashoffset: len }, { strokeDashoffset: 0 }], st + 0.14, 1.1, EASE_SOFT);
          } catch (e) {}
        });
        fadeIn(blk.querySelector('.area'), st + 0.22, 0.9);
        $$b('.curve-svg .dot').forEach((el, j) => pop(el, st + 0.55 + j * 0.08, 0.28));
        $$b('.curve-svg text').forEach((el, j) => fadeUp(el, st + 0.62 + j * 0.08, 0.32, 6));
      } else if (kind === 'people') {
        $$b('.person').forEach((el, j) => pop(el, st + 0.08 + j * 0.1, 0.34));
      } else if (kind === 'icons') {
        $$b('.icon-item').forEach((el, j) => pop(el, st + 0.08 + j * 0.08, 0.3));
      } else if (kind === 'image') {
        fadeUp(blk.querySelector('.figure img'), st + 0.04, 0.46, 12);
        fadeIn(blk.querySelector('.ai-badge'), st + 0.3, 0.28);
        fadeUp(blk.querySelector('.figure figcaption'), st + 0.22, 0.34, 8);
      }
    });
  }

  window.__initMotion = (sched) => {
    if (schedule) return;
    schedule = sched;
    document.querySelectorAll('.page').forEach((page, idx) => initPage(page, idx));
    document.documentElement.style.scrollBehavior = 'auto';
    window.__seek(0);
  };

  window.__seek = (t) => {
    for (const r of anims) {
      r.a.currentTime = clamp(t - r.start, 0, r.dur) * 1000;
    }
    for (const c of counters) {
      const u = clamp((t - c.start) / c.dur, 0, 1);
      const e = 1 - Math.pow(1 - u, 3);
      c.node.nodeValue = fmtCount(c.from + (c.to - c.from) * e, c.raw);
    }
    if (!schedule) return;
    const H = schedule.height || 1440;
    const pages = schedule.pages || [];
    let y = 0;
    for (let i = 0; i < pages.length; i++) {
      const p = pages[i];
      if (t < p.leave) { y = i * H; break; }
      if (i < pages.length - 1 && t < pages[i + 1].arrive) {
        const u = clamp((t - p.leave) / Math.max(1e-6, pages[i + 1].arrive - p.leave), 0, 1);
        const e = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
        y = (i + e) * H;
        break;
      }
      y = i * H;
    }
    window.scrollTo(0, y);
  };
})();
