#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""试卷双指纹判重：pHash（同图转载）+ OCR SimHash（重拍/改版）。

指纹库为 skill 目录下的全局库 data/fingerprints.json，可 --db 覆盖。
试题与答案分别建指纹，绝不揉成一个签名。
文章标题 / 公众号名只作溯源，不参与判重。

用法:
  # 查重（下载后、制作前调用；返回码 2 表示疑似重复需人工确认）
  uv run --with pillow --with imagehash --with rapidocr_onnxruntime python dedupe.py check \
      --image <首页图> --role question|answer --db <库路径>

  # 入库（用户确认是新卷后）
  uv run --with pillow --with imagehash --with rapidocr_onnxruntime python dedupe.py add \
      --image <首页图> --role question|answer --name "<正式名>" \
      --source "<公众号>" --title "<文章标题>" [--force]

  # 批量建库（对已有 PDF 的首页图建档）
  uv run --with pillow --with imagehash --with rapidocr_onnxruntime python dedupe.py build \
      --spec '<json文件>' [--db <库路径>]

阈值（64 位汉明距离）：
  pHash:  <=5 重复 / 6-15 灰区 / >15 不同
  simhash: <=3 重复 / 4-6 灰区 / >6 不同
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parent.parent / 'data' / 'fingerprints.json'

ANCHOR_WORDS = [
    '已知', '设', '在', '如图', '函数', '数列', '三棱锥', '证明', '求', '若',
    '定义', '集合', '向量', '椭圆', '双曲线', '抛物线', '概率', '算法', '统计',
]
DUP, GREY, DIFF = 'duplicate', 'grey', 'different'


def phash_of(path: Path) -> str:
    import imagehash
    from PIL import Image
    with Image.open(path) as im:
        return str(imagehash.phash(im.convert('RGB')))


def ocr_text(path: Path) -> str:
    from rapidocr_onnxruntime import RapidOCR
    result, _ = RapidOCR()(str(path))
    if not result:
        return ''
    return '\n'.join(item[1] for item in result)


def simhash_of(text: str) -> str:
    """64 位 SimHash：中文词组 + 数字 + 锚点短语加权。

    数字（题号、分值、参数）是区分不同试卷的关键信号，必须保留；
    公式符号、英文、标点不参与（OCR 对其识别不稳定）。
    """
    words = re.findall(r'[一-鿿]{2,8}|\d{1,6}', text)
    if not words:
        return '0' * 16
    counts: dict[str, int] = {}
    for w in words:
        weight = 2 if w.isdigit() else 1
        if any(w.startswith(a) for a in ANCHOR_WORDS):
            weight += 1
        counts[w] = counts.get(w, 0) + weight
    bits = [0] * 64
    for token, weight in counts.items():
        # 用 hashlib 生成均匀分布的 64 位摘要，避免整数取模导致的位偏置
        h = int.from_bytes(hashlib.sha256(token.encode('utf-8')).digest()[:8], 'big')
        for i in range(64):
            if (h >> i) & 1:
                bits[i] += weight
            else:
                bits[i] -= weight
    value = 0
    for i, b in enumerate(bits):
        if b > 0:
            value |= 1 << i
    return f'{value:016x}'


def hamming(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count('1')


def judge(dist: int, dup: int, grey: int) -> str:
    if dist <= dup:
        return DUP
    if dist <= grey:
        return GREY
    return DIFF


def load_db(path: Path) -> dict:
    if not path.exists():
        return {'version': 1, 'entries': []}
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save_db(path: Path, db: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def fingerprint(image: Path) -> dict:
    ph = phash_of(image)
    text = ocr_text(image)
    return {'phash': ph, 'simhash': simhash_of(text), 'ocr_chars': len(text)}


def check(args):
    db = load_db(args.db)
    fp = fingerprint(args.image)
    hits = []
    for e in db.get('entries', []):
        if e.get('role') != args.role:
            continue
        pd = hamming(fp['phash'], e['phash'])
        sd = hamming(fp['simhash'], e['simhash'])
        pj, sj = judge(pd, 5, 15), judge(sd, 3, 6)
        if pj != DIFF or sj != DIFF:
            hits.append({
                'name': e.get('name'), 'role': e['role'],
                'source': e.get('source'), 'title': e.get('title'),
                'phash_dist': pd, 'phash_judge': pj,
                'simhash_dist': sd, 'simhash_judge': sj,
            })
    hits.sort(key=lambda h: min(h['phash_dist'], h['simhash_dist']))
    result = {'fingerprint': fp, 'role': args.role, 'hits': hits,
              'verdict': DUP if any(h['phash_judge'] == DUP or h['simhash_judge'] == DUP for h in hits)
              else (GREY if hits else DIFF)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    # 疑似重复返回 2，供调用方暂停等待人工确认
    sys.exit(2 if result['verdict'] in (DUP, GREY) else 0)


def add(args):
    db = load_db(args.db)
    fp = fingerprint(args.image)
    same_role = [e for e in db.get('entries', []) if e.get('role') == args.role]
    for e in same_role:
        pd = hamming(fp['phash'], e['phash'])
        sd = hamming(fp['simhash'], e['simhash'])
        if (pd <= 5 or sd <= 3) and not args.force:
            print(f'已存在疑似重复：{e.get("name")}（pHash距{pd}, SimHash距{sd}）。确认仍要入库请加 --force')
            sys.exit(2)
    db.setdefault('entries', []).append({
        'name': args.name, 'role': args.role,
        'source': args.source or '', 'title': args.title or '',
        'date': datetime.now().strftime('%Y-%m-%d'),
        'phash': fp['phash'], 'simhash': fp['simhash'],
    })
    save_db(args.db, db)
    print(f'已入库：{args.name}（{args.role}）→ {args.db}')


def build(args):
    spec = json.loads(Path(args.spec).read_text(encoding='utf-8'))
    for item in spec:
        image = Path(item['image'])
        if not image.exists():
            print(f'跳过（文件不存在）：{image}')
            continue
        sys.argv = [sys.argv[0], 'add',
                    '--image', str(image), '--role', item['role'],
                    '--name', item['name'], '--db', str(args.db)]
        if item.get('source'):
            sys.argv += ['--source', item['source']]
        if item.get('title'):
            sys.argv += ['--title', item['title']]
        if args.force:
            sys.argv += ['--force']
        try:
            add(argparse.Namespace(image=image, role=item['role'], name=item['name'],
                                   source=item.get('source'), title=item.get('title'),
                                   db=args.db, force=args.force))
        except SystemExit:
            pass


def main():
    ap = argparse.ArgumentParser(description='试卷双指纹判重')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('check')
    p.add_argument('--image', type=Path, required=True)
    p.add_argument('--role', choices=['question', 'answer'], required=True)
    p.set_defaults(func=check)
    p = sub.add_parser('add')
    p.add_argument('--image', type=Path, required=True)
    p.add_argument('--role', choices=['question', 'answer'], required=True)
    p.add_argument('--name', required=True)
    p.add_argument('--source', default='')
    p.add_argument('--title', default='')
    p.add_argument('--force', action='store_true')
    p.set_defaults(func=add)
    p = sub.add_parser('build')
    p.add_argument('--spec', required=True)
    p.add_argument('--force', action='store_true')
    p.set_defaults(func=build)
    for sp in [sub.choices['check'], sub.choices['add'], sub.choices['build']]:
        sp.add_argument('--db', type=Path, default=DEFAULT_DB)
    args = ap.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
