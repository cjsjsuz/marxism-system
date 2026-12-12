#!/usr/bin/env python3
"""生成 INDEX.md：全量文件树，标件数与体积。

用法：cd 仓库根目录 && python3 tools/make_index.py
只读文件系统，只写 INDEX.md。目录在前、文件在后，各自按名称升序。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {'.git', '__pycache__', '.secrets'}
OUT = ROOT / 'INDEX.md'


def human(n: float) -> str:
    for unit in ('B', 'KB', 'MB', 'GB'):
        if n < 1024 or unit == 'GB':
            return f'{n:.0f}{unit}' if unit == 'B' else f'{n:.1f}{unit}'
        n /= 1024
    return f'{n:.1f}GB'


lines = []


def walk(d: Path, prefix: str = '') -> None:
    items = sorted(
        (p for p in d.iterdir() if p.name not in SKIP_DIRS),
        key=lambda p: (p.is_file(), p.name),
    )
    for i, p in enumerate(items):
        last = i == len(items) - 1
        conn = '└── ' if last else '├── '
        if p.is_dir():
            count = sum(1 for f in p.rglob('*') if f.is_file())
            lines.append(f'{prefix}{conn}{p.name}/  ({count} 件)')
            walk(p, prefix + ('    ' if last else '│   '))
        else:
            lines.append(f'{prefix}{conn}{p.name}  {human(p.stat().st_size)}')


walk(ROOT)
files = [p for p in ROOT.rglob('*') if p.is_file() and '.git' not in p.parts]
total = len(files)
size = sum(p.stat().st_size for p in files)
counts: dict[str, int] = {}
for p in files:
    counts[p.suffix or '(无后缀)'] = counts.get(p.suffix or '(无后缀)', 0) + 1

body = [
    '# 全量文件索引',
    '',
    f'由 `tools/make_index.py` 生成。文件 **{total}** 件，合计 **{human(size)}**。',
    '',
    '类型分布：' + '、'.join(f'`{k}` {v}' for k, v in sorted(counts.items(), key=lambda x: -x[1])),
    '',
    '```',
    *lines,
    '```',
    '',
    '## 说明',
    '',
    '- 括号里是目录内件数，文件后面是体积。',
    '- `snapshots/` 与 `02-记忆抄本-归档/` 是历史件，不参与当前加载。',
    '- 增删文件后重跑 `python3 tools/make_index.py` 即可再生，不要手改 `INDEX.md`。',
]
OUT.write_text('\n'.join(body) + '\n', encoding='utf-8')
print(f'{OUT.name}: {total} 件 / {human(size)}')
