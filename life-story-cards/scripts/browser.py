"""Playwright 浏览器启动辅助：优先系统 Chrome，失败再试 Playwright 自带 Chromium。"""
from __future__ import annotations

ARGS = ["--hide-scrollbars", "--force-color-profile=srgb"]


def launch(pw):
    errors = []
    for kwargs in (
        {"channel": "chrome", "headless": True, "args": ARGS},
        {"headless": True, "args": ARGS},
    ):
        try:
            return pw.chromium.launch(**kwargs)
        except Exception as e:  # noqa: BLE001
            first = str(e).splitlines()[0][:160] if str(e) else type(e).__name__
            errors.append(first)
    raise RuntimeError(
        "找不到可用的 Chrome/Chromium。请安装 Chrome，或执行 "
        "`python -m playwright install chromium`。详情：" + " | ".join(errors)
    )
