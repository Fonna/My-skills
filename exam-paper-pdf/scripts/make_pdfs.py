#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把图片分组拼成 PDF（试卷试题 / 答案两个文档，或单文档）。

用法:
  # 双文档（试卷：试题 + 答案）
  uv run --with img2pdf --with pillow python make_pdfs.py --outdir <目录> \
      --q-name "<试题正式名>" --a-name "<答案正式名>" \
      --questions 1,2,3,4 --answers 5,6,7

  # 单文档（把全部图拼成一个 PDF）
  uv run --with img2pdf python make_pdfs.py --outdir <目录> \
      --single-name "<正式名>" --all

  # 打印版：A4 contain 居中（默认无损模式按原图比例）
  uv run --with reportlab --with pillow python make_pdfs.py --outdir <目录> \
      --q-name "<名>" --questions 1,2 --mode printable

说明:
  - 图片默认在 <outdir>/images/img_NN.jpg（fetch_images.py 产出）
  - 序号 1-based，对应 img_NN.jpg 的 NN
  - 默认 mode=lossless：img2pdf 无损封装，不重编码，页宽≈A4
  - mode=printable：reportlab A4 contain 等比居中，绝不裁切
  - 命名规则：优先用卷内/图内正式名称（--q-name / --a-name / --single-name），
    没有才用文章标题；不要自动加 "-题目"/"-答案" 后缀
"""
import argparse
import os
import shutil
import sys
from pathlib import Path

EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp'}


def parse_list(s: str) -> list[int]:
    return [int(x) for x in s.split(',') if x.strip()] if s else []


def resolve_images(imgdir: Path, indices: list[int]) -> list[Path]:
    files = []
    for n in indices:
        matches = sorted(imgdir.glob(f'img_{n:02d}.*'))
        if matches:
            files.append(matches[0])
        else:
            print(f'  跳过 img_{n:02d}（文件不存在）')
    return files


def build_lossless(files: list[Path], out_pdf: Path, dpi: float = 130):
    """img2pdf 无损封装保留 JPEG 原始字节，页宽≈A4。"""
    import img2pdf
    layout = img2pdf.get_fixed_dpi_layout_fun((dpi, dpi))
    with open(out_pdf, 'wb') as fh:
        fh.write(img2pdf.convert([str(f) for f in files], layout_fun=layout))
    print(f'  生成 {out_pdf.name}（{len(files)} 页，无损）')


def build_printable(files: list[Path], out_pdf: Path):
    """reportlab A4 contain 等比居中，适合打印。"""
    from PIL import Image
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    PW, PH = A4
    c = canvas.Canvas(str(out_pdf), pagesize=A4)
    for f in files:
        with Image.open(f) as im:
            iw, ih = im.size
        scale = min(PW / iw, PH / ih)
        w, h = iw * scale, ih * scale
        c.drawImage(str(f), (PW - w) / 2, (PH - h) / 2, w, h)
        c.showPage()
    c.save()
    print(f'  生成 {out_pdf.name}（{len(files)} 页，A4 打印版）')


def main():
    ap = argparse.ArgumentParser(description='图片分组生成 PDF')
    ap.add_argument('--outdir', required=True)
    ap.add_argument('--q-name', help='试题文档正式名称（无后缀）')
    ap.add_argument('--a-name', help='答案文档正式名称（无后缀）')
    ap.add_argument('--single-name', help='单文档正式名称')
    ap.add_argument('--questions', default='', help='试题图片序号，逗号分隔')
    ap.add_argument('--answers', default='', help='答案图片序号，逗号分隔')
    ap.add_argument('--all', action='store_true', help='所有图片拼成单文档（配 --single-name）')
    ap.add_argument('--mode', choices=['lossless', 'printable'], default='lossless')
    ap.add_argument('--no-archive', action='store_true', help='不归档原图')
    args = ap.parse_args()

    outdir = Path(args.outdir).resolve()
    imgdir = outdir / 'images'
    if not imgdir.is_dir():
        print(f'ERROR: 找不到 {imgdir}，请先运行 fetch_images.py')
        sys.exit(2)

    build = build_lossless if args.mode == 'lossless' else build_printable
    groups = []
    if args.all:
        if not args.single_name:
            print('ERROR: --all 需要 --single-name')
            sys.exit(2)
        all_files = sorted(p for p in imgdir.iterdir() if p.suffix.lower() in EXTS)
        groups.append((args.single_name.strip(), all_files))
    else:
        q, a = parse_list(args.questions), parse_list(args.answers)
        if not q and not a:
            print('ERROR: 需指定 --questions/--answers 或 --all')
            sys.exit(2)
        if q:
            if not args.q_name:
                print('ERROR: 试题组需 --q-name（优先卷内正式名称）')
                sys.exit(2)
            groups.append((args.q_name.strip(), resolve_images(imgdir, q)))
        if a:
            if not args.a_name:
                print('ERROR: 答案组需 --a-name（优先卷内正式名称）')
                sys.exit(2)
            groups.append((args.a_name.strip(), resolve_images(imgdir, a)))

    print(f'[1/2] 模式: {args.mode} | 分组: {len(groups)}')
    for name, files in groups:
        if not files:
            print(f'  跳过「{name}」（无可用图片）')
            continue
        build(files, outdir / f'{name}.pdf')

    if not args.no_archive:
        arch = outdir / '原图'
        arch.mkdir(exist_ok=True)
        n = 0
        for f in sorted(imgdir.iterdir()):
            if f.suffix.lower() in EXTS:
                shutil.copy2(f, arch / f.name)
                n += 1
        print(f'[2/2] 原图已归档到 {arch}（{n} 张）')


if __name__ == '__main__':
    main()
