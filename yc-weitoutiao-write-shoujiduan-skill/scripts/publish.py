# -*- coding: utf-8 -*-
"""
出稿收尾一步完成：实测字数 + 追加工作日志
用法：
    python publish.py 草稿路径 --type list  --log "日志行"
    python publish.py 草稿路径 --type event
    python publish.py 草稿路径 --type event --no-log

口径：含标点、不含空格换行；署名行不计入（与头条显示一致）。
"""
import io
import os
import sys
import time

MEM_DIR = r'C:/Users/Administrator/WorkBuddy/2026-06-02-23-41-51/.workbuddy/memory'
RANGES = {'event': (450, 550, 500), 'list': (400, 900, 500)}
SIGN = '云澈 · 原创写作技能'


def count(path):
    t = io.open(path, encoding='utf-8').read()
    lines = [l for l in t.split('\n') if SIGN not in l]
    body = ''.join(lines)
    n = len([c for c in body if not c.isspace()])
    raw = len([c for c in body if not c.isspace() and not ('\u4e00' <= c <= '\u9fff')])
    return n, n - raw


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    path = args[0]
    typ = 'event'
    log = None
    do_log = True
    if '--type' in args:
        typ = args[args.index('--type') + 1]
    if '--log' in args:
        log = args[args.index('--log') + 1]
    if '--no-log' in args:
        do_log = False

    n, han = count(path)
    lo, hi, target = RANGES[typ]
    if n < lo:
        verdict = '偏短：差 %d 字到下限' % (lo - n)
    elif n > hi:
        verdict = '偏长：超 %d 字' % (n - hi)
    else:
        verdict = '合格（目标 %d，可微调 ±%d）' % (target, abs(n - target))
    print('口径：含标点不含空格 | 区间：%s %d-%d' % ('事件型' if typ == 'event' else '罗列型', lo, hi))
    print('  %s: %d 字（纯汉字 %d）→ %s' % (os.path.basename(path), n, han, verdict))

    if do_log and log:
        d = os.path.join(MEM_DIR, time.strftime('%Y-%m-%d') + '.md')
        os.makedirs(MEM_DIR, exist_ok=True)
        with io.open(d, 'a', encoding='utf-8') as f:
            f.write('\n' + log.strip() + '\n')
        print('  日志已追加 → %s' % os.path.basename(d))


if __name__ == '__main__':
    main()
