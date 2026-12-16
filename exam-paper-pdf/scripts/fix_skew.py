#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""试卷图片倾斜检测与校正

用法:
    uv run --with pillow --with opencv-python-headless python fix_skew.py 输入目录 输出目录 [--threshold 0.5]

原理:
    1. Canny 边缘检测 + 霍夫直线变换，统计文字行/表格线的角度中位数
    2. 角度超过阈值时用 PIL 旋转校正（画布扩展、白色填充、双三次插值）
    3. 自动裁掉四周白边

说明:
    - 只写输出目录，不改动原图
    - 角度小于阈值时原样复制，避免无谓的插值损失
"""
import argparse
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageChops

EXTS = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}


def detect_skew(gray: np.ndarray) -> float:
    """返回文字行的倾斜角度（度）。0 表示水平。"""
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    lines = cv2.HoughLinesP(
        edges, 1, np.pi / 1800, threshold=100,
        minLineLength=100, maxLineGap=10,
    )
    arr = np.asarray(lines).reshape(-1, 4) if lines is not None else np.empty((0, 4))
    angles = []
    for x1, y1, x2, y2 in arr:
        a = np.degrees(np.arctan2(int(y2) - int(y1), int(x2) - int(x1)))
        a = ((a + 45) % 90) - 45  # 归一化到 -45°~45°
        if abs(a) < 30:
            angles.append(a)
    return float(np.median(angles)) if angles else 0.0


def crop_white(img: Image.Image, tolerance: int = 248) -> Image.Image:
    """裁掉四周接近纯白的边缘。"""
    gray = img.convert('L')
    bg = Image.new('L', gray.size, 255)
    diff = ImageChops.difference(gray, bg).point(lambda p: 255 if p > (255 - tolerance) else 0)
    box = diff.getbbox()
    return img.crop(box) if box else img


def main():
    ap = argparse.ArgumentParser(description='试卷图片倾斜检测与校正')
    ap.add_argument('src', type=Path)
    ap.add_argument('dst', type=Path)
    ap.add_argument('--threshold', type=float, default=0.5, help='超过该角度才旋转，默认 0.5°')
    args = ap.parse_args()

    args.dst.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in args.src.iterdir() if p.suffix.lower() in EXTS)
    print(f'共 {len(files)} 张图片，阈值 {args.threshold}°\n')

    for f in files:
        img = Image.open(f).convert('RGB')
        gray = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)
        angle = detect_skew(gray)
        if abs(angle) >= args.threshold:
            out = img.rotate(angle, resample=Image.Resampling.BICUBIC,
                             expand=True, fillcolor='white')
            out = crop_white(out)
            action = f'旋转 {angle:+.2f}° + 裁白边'
        else:
            out = img
            action = f'未倾斜 ({angle:+.2f}°)，原样复制'
        target = args.dst / f.name
        out.save(target, quality=95, subsampling=0)
        print(f'  {f.name}: {action}  -> {out.size}')


if __name__ == '__main__':
    main()
