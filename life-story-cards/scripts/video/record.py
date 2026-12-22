#!/usr/bin/env python3
"""竖版视频导出：把同一份 spec 做成 1080×1440（3:4）H.264 无声视频。

    uv run --with playwright --with pillow python scripts/video/record.py person.json -o out.mp4
    python scripts/video/record.py person.json --plan
    python scripts/video/record.py person.json -o out.mp4 --motion static   # 旧的静态页 + xfade

默认 --motion smooth：连续滚动长图 + 页内入场动画（数字滚动、柱图生长、格子点亮、曲线描线等），
通过浏览器虚拟时间逐帧采集后交给 ffmpeg 编码。

输出：
  out.mp4            1080×1440（3:4），默认 30fps，H.264，无音轨
  out-cover.jpg      封面图（第一页最终态）
  out-beats.txt      卡点表（每页到达 / 离开 / 停留时间）
  out-phone.mp4      可选：原画超过 --phone-mb 时自动压缩的手机版
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import browser  # noqa: E402
import check as checker  # noqa: E402
import scenes  # noqa: E402
from icons import ICON_NAMES  # noqa: E402
from spec import is_num, load_spec, page_hanzi, prepare, validate  # noqa: E402

PAGE_W, PAGE_H = 1080, 1440


def default_hold(ptype: str, hanzi: int) -> float:
    """按页面类型与汉字数估算停留秒数（不读 DOM，plan 与成片保持一致）。"""
    if ptype == "cover":
        h = max(4.0, 1.4 + 0.06 * hanzi)
    elif ptype == "chapter":
        h = max(3.2, 1.6 + 0.06 * hanzi)
    elif ptype == "quote":
        h = max(3.8, 1.8 + 0.08 * hanzi)
    elif ptype == "ending":
        h = max(5.0, 1.8 + 0.07 * hanzi)
    else:  # event
        h = max(3.4, 1.4 + 0.07 * hanzi)
    return round(min(12.0, h), 1)


def compute_plan(spec: dict, glide: float = 1.2, hold_scale: float = 1.0):
    """返回 (items, total)。items: [{page, type, title, hold, arrive, leave, input_dur}]。"""
    sp = prepare(spec)
    pages = sp["pages"]
    items = []
    arrive = 0.0
    for i, pg in enumerate(pages):
        ptype = pg["type"]
        override = pg.get("hold")
        if is_num(override) and override > 0:
            hold = float(override)
        else:
            hold = default_hold(ptype, page_hanzi(pg)) * max(0.1, hold_scale)
            if i == len(pages) - 1:
                hold += 1.0
        hold = round(max(0.5, hold), 2)
        leave = round(arrive + hold, 3)
        title = pg.get("title") or pg.get("name")
        if not title and ptype == "quote":
            text = str(pg.get("text", ""))
            title = "引语：" + (text[:14] + ("…" if len(text) > 14 else ""))
        if not title:
            title = (pg.get("_phase") or {}).get("name") or ""
        items.append({
            "page": i + 1,
            "type": ptype,
            "title": title or ("封面" if ptype == "cover" else ""),
            "hold": hold,
            "arrive": round(arrive, 3),
            "leave": leave,
        })
        arrive = round(leave + glide, 3)
    n = len(items)
    for i, it in enumerate(items):
        if n == 1 or i == 0 or i == n - 1:
            it["input_dur"] = round(it["hold"] + glide, 3)
        else:
            it["input_dur"] = round(it["hold"] + 2 * glide, 3)
    total = round(items[-1]["leave"], 3) if items else 0.0
    return items, total


def plan_lines(items, total, fps: int = 30) -> str:
    rows = [f"总时长 {total:.1f} 秒，{len(items)} 页（{fps}fps）",
            "页   到达      离开      停留      时长   类型     标题"]
    for it in items:
        rows.append(
            f'{it["page"]:02d}  {it["arrive"]:7.2f}  {it["leave"]:7.2f}  {it["hold"]:7.2f}  '
            f'{it["hold"]:6.1f}s  {it["type"]:<8} {it["title"]}'
        )
    return "\n".join(rows)


def write_beats(plan_path: Path, items, total, width: int, height: int, fps: int):
    lines = [
        "人生轨迹竖版视频 · 卡点表",
        f"画布 {width}×{height}（3:4），{fps}fps，H.264，无声",
        f"总时长 {total:.1f} 秒，{len(items)} 页",
        "节奏：每页到达后播放入场动画，演完停在最终态；离开时连续滚动到下一页",
        "",
        "页   到达      离开      停留      标题",
    ]
    for it in items:
        lines.append(f'{it["page"]:02d}  {it["arrive"]:7.2f}  {it["leave"]:7.2f}  {it["hold"]:6.2f}    {it["title"]}')
    plan_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_schedule(items, height: int = PAGE_H):
    return {
        "height": height,
        "pages": [{"arrive": it["arrive"], "leave": it["leave"], "hold": it["hold"]} for it in items],
    }


def render_pages(html_path: Path, work_dir: Path):
    """用 Playwright 把 HTML 每页截成 PNG（static 模式用）；返回 [Path, ...]。"""
    from playwright.sync_api import sync_playwright

    pngs = []
    with sync_playwright() as pw:
        br = browser.launch(pw)
        pg = br.new_page(viewport={"width": PAGE_W, "height": PAGE_H}, device_scale_factor=1)
        pg.goto(html_path.resolve().as_uri(), wait_until="load")
        pg.evaluate("document.fonts.ready.then(() => 1)")
        count = pg.locator(".page").count()
        for i in range(count):
            target = work_dir / f"{i + 1:02d}.png"
            pg.locator(".page").nth(i).screenshot(path=str(target), type="png")
            pngs.append(target)
        br.close()
    return pngs


def build_ffmpeg_cmd(pngs, items, out_path: Path, glide: float = 1.2, fps: int = 30,
                     width: int = 1080, height: int = 1440, crf: int = 18, preset: str = "medium"):
    """static 模式：每页 PNG + xfade slideup 的 ffmpeg 命令。"""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for png, it in zip(pngs, items):
        cmd += ["-loop", "1", "-framerate", str(fps), "-t", f'{it["input_dur"]:.3f}', "-i", str(png)]
    parts = []
    n = len(items)
    for i in range(n):
        parts.append(
            f"[{i}:v]fps={fps},scale={width}:{height}:flags=lanczos,setsar=1,"
            f"format=yuv420p,settb=AVTB[v{i}]"
        )
    if n == 1:
        vout = "v0"
    else:
        prev = "v0"
        for i in range(n - 1):
            label = "vout" if i == n - 2 else f"x{i + 1}"
            offset = items[i]["leave"]
            parts.append(
                f"[{prev}][v{i + 1}]xfade=transition=slideup:duration={glide:.3f}:offset={offset:.3f}[{label}]"
            )
            prev = label
        vout = "vout"
    cmd += ["-filter_complex", ";".join(parts), "-map", f"[{vout}]",
            "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-r", str(fps), "-an", "-movflags", "+faststart", str(out_path)]
    return cmd


def capture_smooth(html_path: Path, items, total: float, out_path: Path,
                   fps: int = 30, width: int = PAGE_W, height: int = PAGE_H,
                   crf: int = 18, preset: str = "medium", quality: int = 86,
                   progress: bool = True) -> Path:
    """smooth 模式：页面动效 + 连续滚动相机，逐帧采集 JPEG 管道喂 ffmpeg。"""
    from playwright.sync_api import sync_playwright

    schedule = build_schedule(items, height=PAGE_H)
    frames = max(1, int(round(total * fps)))
    ff_cmd = build_smooth_ffmpeg_cmd(out_path, fps=fps, width=width, height=height, crf=crf, preset=preset)

    t0 = time.time()
    if progress:
        print(f"逐帧采集：{frames} 帧（{fps}fps × {total:.1f}s）…", flush=True)
    with sync_playwright() as pw:
        br = browser.launch(pw)
        pg = br.new_page(viewport={"width": PAGE_W, "height": PAGE_H}, device_scale_factor=1)
        pg.goto(html_path.resolve().as_uri(), wait_until="load")
        pg.evaluate("document.fonts.ready.then(() => 1)")
        pg.evaluate("(s) => window.__initMotion(s)", schedule)
        client = pg.context.new_cdp_session(pg)
        proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for k in range(frames):
                t = k / fps
                pg.evaluate("(t) => window.__seek(t)", t)
                shot = client.send("Page.captureScreenshot", {
                    "format": "jpeg", "quality": quality, "fromSurface": True,
                })
                proc.stdin.write(base64.b64decode(shot["data"]))
                if progress and k and k % (fps * 10) == 0:
                    print(f"  已采集 {t:5.1f}s / {total:.1f}s", flush=True)
            # 封面：第一页停留结束时的最终态
            pg.evaluate("(t) => window.__seek(t)", max(0.0, items[0]["leave"] - 0.05))
            shot = client.send("Page.captureScreenshot", {"format": "jpeg", "quality": 92, "fromSurface": True})
            cover_path = out_path.with_name(out_path.stem + "-cover.jpg")
            cover_path.write_bytes(base64.b64decode(shot["data"]))
        finally:
            try:
                proc.stdin.close()
            except Exception:  # noqa: BLE001
                pass
            err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
            rc = proc.wait()
            br.close()
        if rc != 0:
            raise RuntimeError("ffmpeg 编码失败：" + err[-600:])
    if progress:
        print(f"采集与编码完成，用时 {time.time() - t0:.0f}s", flush=True)
    return cover_path


def build_smooth_ffmpeg_cmd(out_path: Path, fps: int = 30, width: int = PAGE_W, height: int = PAGE_H,
                            crf: int = 18, preset: str = "medium"):
    """smooth 模式：从 stdin 读 JPEG 帧序列，转标准 yuv420p（limited range）编码。"""
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-pix_fmt", "yuv420p", "-r", str(fps), "-an", "-movflags", "+faststart",
    ]
    if (width, height) != (PAGE_W, PAGE_H):
        vf = f"scale={width}:{height}:flags=lanczos:in_range=full:out_range=tv,format=yuv420p"
    else:
        vf = "scale=in_range=full:out_range=tv,format=yuv420p"
    cmd += ["-vf", vf, str(out_path)]
    return cmd


def write_cover(first_png: Path, base: Path):
    """把第一页另存为封面 jpg；没有 Pillow 时退回 png。"""
    try:
        from PIL import Image
    except ImportError:
        target = base.parent / (base.name.replace(".mp4", "") + "-cover.png")
        shutil.copyfile(first_png, target)
        return target
    target = base.parent / (base.name.replace(".mp4", "") + "-cover.jpg")
    with Image.open(first_png) as im:
        rgb = im.convert("RGB")
        rgb.save(target, "JPEG", quality=92, optimize=True, progressive=True)
        rgb.close()
    return target


def probe_video(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=codec_name,width,height,r_frame_rate,pix_fmt:format=duration,size",
         "-of", "json", str(path)],
        check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    data = json.loads(out)
    st = (data.get("streams") or [{}])[0]
    fmt = data.get("format") or {}
    return {
        "codec": st.get("codec_name", ""),
        "width": int(st.get("width", 0)),
        "height": int(st.get("height", 0)),
        "fps": st.get("r_frame_rate", ""),
        "pix_fmt": st.get("pix_fmt", ""),
        "duration": float(fmt.get("duration", 0)),
        "size_mb": round(int(fmt.get("size", 0)) / 1024 / 1024, 2),
    }


def compress_phone(src: Path, target_mb: float, fps: int = 30, preset: str = "medium") -> Path | None:
    if target_mb <= 0 or not src.exists():
        return None
    if src.stat().st_size / 1024 / 1024 <= target_mb:
        return None
    dst = src.with_name(src.stem + "-phone.mp4")
    for crf in (27, 30, 33):
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
             "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
             "-pix_fmt", "yuv420p", "-r", str(fps), "-an", "-movflags", "+faststart", str(dst)],
            check=True,
        )
        if dst.stat().st_size / 1024 / 1024 <= target_mb:
            return dst
    return dst


def record(spec_path: str, out: str, glide: float = 1.2, fps: int = 30, width: int = 1080,
           crf: int = 18, preset: str = "medium", hold_scale: float = 1.0,
           phone_mb: float = 30.0, motion: str = "smooth", plan_only: bool = False,
           work_dir: str | None = None, keep_frames: bool = False, no_check: bool = False) -> int:
    spec_path = os.path.abspath(spec_path)
    base_dir = os.path.dirname(spec_path)
    height = int(round(width * 4 / 3))
    try:
        spec = load_spec(spec_path)
    except Exception as e:  # noqa: BLE001
        print(f"读取 spec 失败：{e}", file=sys.stderr)
        return 1

    errors, warnings = validate(spec, base_dir, icon_names=ICON_NAMES)
    if errors:
        print(f"spec 校验没通过（{len(errors)} 处错误）：")
        for e in errors:
            print(f"  错误：{e}")
        return 1
    for w in warnings:
        print(f"  提醒：{w}")

    items, total = compute_plan(spec, glide=glide, hold_scale=hold_scale)
    print(plan_lines(items, total, fps=fps))
    if plan_only:
        return 0

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            print(f"找不到 {tool}：请先安装 ffmpeg（Windows 可用 winget/choco，macOS: brew install ffmpeg）。", file=sys.stderr)
            return 2

    out_path = Path(out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work = Path(work_dir).resolve() if work_dir else Path(tempfile.mkdtemp(prefix="lsc_video_"))
    work.mkdir(parents=True, exist_ok=True)
    try:
        html = scenes.build_document(spec, base_dir, video=True)
        html_path = work / "cards.html"
        html_path.write_text(html, encoding="utf-8")

        if not no_check:
            try:
                res = checker.collect(str(html_path))
                errs = [i for i in res["issues"] if i["level"] == "error"]
                warns = [i for i in res["issues"] if i["level"] != "error"]
                for it in res["issues"]:
                    tag = "要改" if it["level"] == "error" else "提醒"
                    print(f'  [页 {it["page"]:02d}] {tag}  {it["kind"]}  {it["msg"]}')
                print(f'  质检：{len(errs)} 处要改，{len(warns)} 处提醒')
                if errs:
                    return 1
            except ImportError:
                print("提示：没有 playwright，跳过浏览器质检。")

        if motion == "smooth":
            try:
                cover = capture_smooth(html_path, items, total, out_path, fps=fps,
                                       width=width, height=height, crf=crf, preset=preset)
            except ImportError:
                print(
                    "需要 playwright 才能逐帧采集：请用 `uv run --with playwright --with pillow python scripts/video/record.py ...`",
                    file=sys.stderr,
                )
                return 2
            except Exception as e:  # noqa: BLE001
                print(f"视频生成失败：{e}", file=sys.stderr)
                return 1
        else:
            try:
                pngs = render_pages(html_path, work)
            except ImportError:
                print(
                    "需要 playwright 才能渲染页面：请用 `uv run --with playwright --with pillow python scripts/video/record.py ...`",
                    file=sys.stderr,
                )
                return 2
            if len(pngs) != len(items):
                print(f"页面数量不一致：spec {len(items)} 页，渲染 {len(pngs)} 页", file=sys.stderr)
                return 1
            cmd = build_ffmpeg_cmd(pngs, items, out_path, glide=glide, fps=fps, width=width,
                                   height=height, crf=crf, preset=preset)
            print(f"开始合成视频（静态页 + xfade，{len(items)} 页，{total:.1f}s，{width}×{height}，{fps}fps）…")
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode != 0:
                print("ffmpeg 失败：", r.stderr[-800:], file=sys.stderr)
                return 1
            cover = write_cover(pngs[0], out_path)

        info = probe_video(out_path)
        print(
            f'已生成 {out_path}（{info["codec"]} {info["width"]}×{info["height"]}，'
            f'{info["fps"]} fps，{info["duration"]:.1f}s，{info["size_mb"]}MB）'
        )
        print(f"已生成封面 → {cover}")
        beats = out_path.with_name(out_path.stem + "-beats.txt")
        write_beats(beats, items, total, width, height, fps)
        print(f"已生成卡点表 → {beats}")
        phone = compress_phone(out_path, phone_mb, fps=fps, preset=preset)
        if phone:
            print(f"已生成手机版 → {phone}（{phone.stat().st_size / 1024 / 1024:.1f}MB）")
        return 0
    finally:
        if not keep_frames and not work_dir:
            shutil.rmtree(work, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default="out.mp4", help="输出 mp4 路径（默认 out.mp4）")
    ap.add_argument("--glide", type=float, default=1.2, help="每次切屏滚动时长秒（默认 1.2）")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--width", type=int, default=1080, help="宽度（默认 1080，高度按 3:4 推导）")
    ap.add_argument("--crf", type=int, default=18, help="画质，越小越清晰（默认 18）")
    ap.add_argument("--preset", default="medium", help="x264 preset（默认 medium）")
    ap.add_argument("--hold-scale", type=float, default=1.0, help="统一缩放每页停留时间（默认 1.0）")
    ap.add_argument("--phone-mb", type=float, default=30.0, help="超过该体积再压一份手机版；0 表示不压")
    ap.add_argument("--motion", choices=["smooth", "static"], default="smooth",
                    help="smooth=连续滚动 + 页内动效（默认）；static=静态页 + xfade 旧方案")
    ap.add_argument("--plan", action="store_true", help="只打印时间表，不渲染不编码")
    ap.add_argument("--work-dir", help="保留中间页面的工作目录（默认临时目录）")
    ap.add_argument("--keep-frames", action="store_true", help="保留临时目录里的页面 PNG/HTML")
    ap.add_argument("--no-check", action="store_true", help="跳过浏览器质检")
    a = ap.parse_args()
    sys.exit(record(
        a.spec, a.out, glide=a.glide, fps=a.fps, width=a.width, crf=a.crf, preset=a.preset,
        hold_scale=a.hold_scale, phone_mb=a.phone_mb, motion=a.motion, plan_only=a.plan,
        work_dir=a.work_dir, keep_frames=a.keep_frames, no_check=a.no_check,
    ))


if __name__ == "__main__":
    main()
