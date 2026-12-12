#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""原著全文检索。用法：
  ./检索.sh 剩余价值            默认：每处给 卷/节 与命中行，最多 40 条
  ./检索.sh 剩余价值 -n 100     改条数
  ./检索.sh 剩余价值 -c         只报各文件命中数（先看分布，再决定读哪卷）
  ./检索.sh 剩余价值 -C 2       带前后 2 行上下文
  ./检索.sh 剩余价值 -f 列宁     只搜路径含「列宁」的文件
说明：节标题取自抓取时写入的 `===== 篇名 ｜ 来源 =====` 标记；无该标记的文件退回用文件名。
"""
import os, re, sys, glob

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '原著')


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return
    kw = a[0]
    n, ctx, only, count = 40, 0, None, False
    i = 1
    while i < len(a):
        if a[i] == '-n':
            n = int(a[i + 1]); i += 2
        elif a[i] == '-C':
            ctx = int(a[i + 1]); i += 2
        elif a[i] == '-f':
            only = a[i + 1]; i += 2
        elif a[i] == '-c':
            count = True; i += 1
        else:
            i += 1

    files = sorted(glob.glob(os.path.join(ROOT, '**', '*.txt'), recursive=True))
    if only:
        files = [f for f in files if only in f]
    if not files:
        print('没有匹配的文件'); return

    total, shown = 0, 0
    for f in files:
        try:
            lines = open(f, encoding='utf-8', errors='ignore').read().split('\n')
        except Exception:
            continue
        sec = os.path.basename(f)
        hits = []
        for k, l in enumerate(lines):
            m = re.match(r'^===== (.+?) ｜ ', l)
            if m:
                sec = m.group(1)
                continue
            if kw in l:
                hits.append((k, sec, l.strip()))
        if not hits:
            continue
        total += len(hits)
        rel = os.path.relpath(f, ROOT)
        if count:
            print(f'{len(hits):>5}  {rel}')
            continue
        for k, sc, l in hits:
            if shown >= n:
                break
            print(f'\n[{rel}]  § {sc}')
            if ctx:
                for j in range(max(0, k - ctx), min(len(lines), k + ctx + 1)):
                    mark = '>' if j == k else ' '
                    print(f'  {mark} {lines[j].strip()[:300]}')
            else:
                print(f'  > {l[:300]}')
            shown += 1
        if shown >= n and not count:
            print(f'\n（已达 {n} 条上限，用 -n 放宽，或用 -c 先看分布）')
            break
    print(f'\n—— 合计命中 {total} 处' + ('' if count else f'，显示 {shown} 处'))


if __name__ == '__main__':
    main()
