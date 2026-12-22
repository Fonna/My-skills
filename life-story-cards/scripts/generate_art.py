#!/usr/bin/env python3
"""直接调用 AI 文生图 API（Agnes / images/generations 契约）生成卡片插画。

配置（只从环境变量 / 命令行读取，不写进仓库）：
  AGNES_API_KEY    必填；API Key
  AGNES_BASE_URL   可选；默认 https://apihub.agnes-ai.com/v1
  AGNES_MODEL      可选；默认 agnes-image-2.5-flash
  HTTPS_PROXY      可选；本机代理（如 http://127.0.0.1:7897），urllib 自动使用

用法：
  python scripts/generate_art.py examples/art-prompts --dry-run
  python scripts/generate_art.py examples/art-prompts
  uv run --with pillow python scripts/generate_art.py examples/art-prompts/cover.json
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_BASE_URL = "https://apihub.agnes-ai.com/v1"
DEFAULT_MODEL = "agnes-image-2.5-flash"


def resolve_config(args):
    """返回 (api_key, base_url, model)。Key 只在内存中使用，绝不打印。"""
    key = (os.environ.get("AGNES_API_KEY") or os.environ.get("AI_IMAGE_API_KEY") or "").strip()
    base = (
        args.base_url
        or os.environ.get("AGNES_BASE_URL")
        or os.environ.get("AI_IMAGE_BASE_URL")
        or DEFAULT_BASE_URL
    ).strip().rstrip("/")
    model = (
        args.model
        or os.environ.get("AGNES_MODEL")
        or os.environ.get("AI_IMAGE_MODEL")
        or DEFAULT_MODEL
    ).strip()
    return key, base, model


def collect_prompt_files(paths):
    files = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            files.extend(sorted(p.glob("*.json")))
        elif p.is_file():
            files.append(p)
        else:
            raise SystemExit(f"找不到提示词文件或目录：{raw}")
    if not files:
        raise SystemExit("没有找到任何提示词 JSON")
    return files


def load_prompt(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not str(data.get("prompt", "")).strip():
        raise SystemExit(f"{path} 缺少 prompt")
    return data


def build_payload(prompt: dict, model: str) -> dict:
    """Agnes images/generations 请求体：response_format 放在 extra_body 内。"""
    body = {
        "model": prompt.get("model") or model,
        "prompt": prompt["prompt"],
        "size": prompt.get("size", "2K"),
    }
    if prompt.get("ratio"):
        body["ratio"] = prompt["ratio"]
    extra = {}
    if prompt.get("image"):
        images = prompt["image"]
        extra["image"] = images if isinstance(images, list) else [images]
    extra["response_format"] = "url"
    body["extra_body"] = extra
    return body


def output_path(prompt: dict, prompt_path: Path, out_dir_override: str | None) -> Path:
    name = prompt.get("out") or (prompt_path.stem + ".png")
    out_dir = out_dir_override or prompt.get("out_dir") or "."
    return Path(out_dir) / name


def convert_image(raw_path: Path, out_path: Path, width: int = 1800, quality: int = 90):
    """把 API 返回的图片落盘；.jpg/.webp 时用 Pillow 缩放并压缩。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ext = out_path.suffix.lower()
    if ext in (".jpg", ".jpeg", ".webp"):
        try:
            from PIL import Image
        except ImportError as e:
            raise SystemExit(
                "把图片转成 JPEG 需要 Pillow：请用 `uv run --with pillow python scripts/generate_art.py ...`，"
                "或 `pip install Pillow`；也可以把提示词里的 out 改成 .png。"
            ) from e
        with Image.open(raw_path) as src:
            im = src.convert("RGB")
            if width and im.width > width:
                im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
            if ext == ".webp":
                im.save(out_path, "WEBP", quality=quality)
            else:
                im.save(out_path, "JPEG", quality=quality, optimize=True, progressive=True)
            im.close()
    else:
        shutil.copyfile(raw_path, out_path)


def download_image(url: str, timeout: int) -> Path:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        data = resp.read()
    suffix = ".png"
    ctype = (resp.headers.get("Content-Type") or "").lower()
    if "jpeg" in ctype or "jpg" in ctype:
        suffix = ".jpg"
    elif "webp" in ctype:
        suffix = ".webp"
    fd, tmp = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return Path(tmp)


def generate_one(prompt_path: Path, cfg: dict, args, opener=urllib.request.urlopen) -> Path | None:
    prompt = load_prompt(prompt_path)
    body = build_payload(prompt, cfg["model"])
    out_path = output_path(prompt, prompt_path, args.out_dir)
    endpoint = f"{cfg['base_url']}/images/generations"

    if args.skip_existing and out_path.exists():
        print(f"SKIP={out_path}（已存在）")
        return out_path

    if args.dry_run:
        print(f"[dry-run] POST {endpoint}")
        print(f"  model={body['model']} size={body.get('size')} ratio={body.get('ratio')}")
        print(f"  出图 → {out_path}")
        print(f"  prompt={body['prompt'][:90]}{'…' if len(body['prompt']) > 90 else ''}")
        return None

    if not cfg["api_key"]:
        raise SystemExit("缺少 API Key：请先在终端设置 AGNES_API_KEY（不要写进仓库或聊天）。")

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {cfg['api_key']}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with opener(req, timeout=args.timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:500]
        raise SystemExit(f"API 失败 HTTP {e.code}：{detail}") from e
    except urllib.error.URLError as e:
        raise SystemExit(
            f"连接失败：{e.reason}。请检查网络；如果本机需要代理，设置 HTTPS_PROXY 环境变量"
            "（例如 http://127.0.0.1:7897）后重试，或配置 AGNES_BASE_URL。"
        ) from e

    items = payload.get("data") or []
    if not items:
        raise SystemExit(f"API 没有返回图片：{str(payload)[:300]}")
    first = items[0]
    tmp_path = None
    try:
        if first.get("b64_json"):
            fd, tmp = tempfile.mkstemp(suffix=".png")
            with os.fdopen(fd, "wb") as f:
                f.write(base64.b64decode(first["b64_json"]))
            tmp_path = Path(tmp)
        elif first.get("url"):
            tmp_path = download_image(first["url"], args.timeout)
        else:
            raise SystemExit(f"返回里没有 url 或 b64_json：{str(first)[:200]}")
        convert_image(
            tmp_path,
            out_path,
            width=int(prompt.get("width", 1800)),
            quality=int(prompt.get("jpg_quality", 90)),
        )
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink()
    print(f"SAVED={out_path.resolve()}")
    return out_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help="提示词 JSON 文件或目录")
    ap.add_argument("--out-dir", help="覆盖提示词里的 out_dir")
    ap.add_argument("--base-url", help="覆盖 AGNES_BASE_URL")
    ap.add_argument("--model", help="覆盖 AGNES_MODEL")
    ap.add_argument("--timeout", type=int, default=300, help="单次请求超时秒数（默认 300）")
    ap.add_argument("--dry-run", action="store_true", help="只打印将请求的端点与参数，不真正调用 API")
    ap.add_argument("--skip-existing", action="store_true", help="目标文件已存在则跳过")
    args = ap.parse_args()

    key, base, model = resolve_config(args)
    cfg = {"api_key": key, "base_url": base, "model": model}
    files = collect_prompt_files(args.paths)
    ok = 0
    for f in files:
        generate_one(f, cfg, args)
        ok += 1
    print(f"完成：{ok} 个提示词（endpoint={base}/images/generations, model={model}）")


if __name__ == "__main__":
    main()
