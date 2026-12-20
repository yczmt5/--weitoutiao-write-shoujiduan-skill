#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
字数统计（YT-NX 专用）

口径：含标点、不含空格换行的字符数（与头条正文显示的字数一致）。
署名行"与天 · 原创写作技能"不计入。

用法：
  python count_words.py 草稿文件                    # 默认按事件型区间判定
  python count_words.py 草稿文件 --list             # 按罗列型区间判定
  python count_words.py --dir 草稿目录              # 批量数目录下所有 txt

区间（2026-09-17 用户定）：
  事件型：480-680（默认目标 580）
  罗列型：400-900（条目数按主题定，每条 60-90 字）
"""

import argparse
import re
from pathlib import Path

SIGN = "与天 · 原创写作技能"
EVENT_RANGE = (450, 550, 500)
LIST_RANGE = (400, 900, 600)


def measure(path):
    text = Path(path).read_text(encoding="utf-8").replace(SIGN, "")
    n = len(re.sub(r"\s", "", text))
    han = len(re.findall(r"[\u4e00-\u9fa5]", text))
    return n, han


def judge(n, rng):
    lo, hi, target = rng
    if n < lo:
        return f"偏短：差 {lo - n} 字到下限（目标 {target}）"
    if n > hi:
        return f"偏长：超 {n - hi} 字于上限"
    return f"合格（目标 {target}，可微调 ±{min(n - lo, hi - n)}）"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--list", action="store_true", help="按罗列型区间判定")
    ap.add_argument("--dir", help="批量统计目录下所有 .txt")
    args = ap.parse_args()

    rng = LIST_RANGE if args.list else EVENT_RANGE
    kind = "罗列型" if args.list else "事件型"

    targets = list(args.files)
    if args.dir:
        targets += [str(p) for p in sorted(Path(args.dir).glob("*.txt"))]
    if not targets:
        ap.print_help()
        return

    print(f"口径：含标点不含空格 | 区间：{kind} {rng[0]}-{rng[1]}")
    for f in targets:
        if not Path(f).exists():
            print(f"  [缺文件] {f}")
            continue
        n, han = measure(f)
        print(f"  {Path(f).name}: {n} 字（纯汉字 {han}）→ {judge(n, rng)}")


if __name__ == "__main__":
    main()
