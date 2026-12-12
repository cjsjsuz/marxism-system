#!/usr/bin/env python3
"""把 METHOD.md 与 原著调用表.md 构建成一份自足的技能文件。

为什么要构建而不是手写：技能里手抄条款，改 METHOD.md 之后必然分叉。
2026-10-29 那份 /skills/methodology 镜像六周烂成 143 件差异就是前例。
构建产物与副本的区别只有一条：它带真源指纹，可以被 --check 判过期。

用法：
  python3 build_skill.py           生成工作区 skill/SKILL.md 与 /skills/marxist-research-lenin-mao/SKILL.md
  python3 build_skill.py --check   只比对，不一致退出码 1（check.sh 用这个）

条款唯一源：METHOD.md。本脚本只做搬运与编号，不改写任何一句论证。
"""
import hashlib
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
METHOD = ROOT / '01-方法论与实做档案' / 'METHOD.md'
TABLE = ROOT / '01-方法论与实做档案' / '原著调用表.md'
WS_OUT = HERE / 'SKILL.md'
SK_OUT = Path('/skills/marxist-research-lenin-mao/SKILL.md')
REF_SRC = ROOT / '01-方法论与实做档案' / 'tests' / '方法回归题-2026-11-14.md'

DESCRIPTION = (
    '用马列毛判据给社会、历史、政治、经济与意识形态问题定性：先算生产条件与剩余劳动归属，'
    '再定阶级位置、国家形态、主要矛盾与力量对比。自足执行版，含六步链、八栏交付、自检六问与'
    '原著调用表；技术排障、查资料、虚构推演不读。'
)

READ_ME = """## 零 读法（技能专用，不属于方法论条款）

本技能是自足的：条款全文在下面，触发后一次读完，不必再回工作区取文件。

顺序：先过 §二 三条硬约束（决定这道题值不值得做）→ 走 §三 六步链（可往返，不必线性）→ 按 §五 八栏交付 → 收尾跑 §六 六问 → 要引原文时查 §九 原著调用表。

技能内文与工作区 METHOD.md 不一致时：以工作区为准，并在回答里说明「技能已过期、按最新源作答」。技能头部有生成日期与真源指纹，可据此判断新旧。
"""

TAIL = """## 十 边界

不当用：技术操作与排障、查资料与文献核对、虚构推演与创作、纯事实问答。这些用了不会更准，只会更长。

不当预填：用户既有的政治定性是其身份表述，不是每道题的结论。涉及这类问题时按时期、标准与证据重新检验，可能得出同向结论，也可能得出别的。

不当加码：不因为立场而降低证据门槛，也不因为要显得锋利而夸大事实、拼贴引文、虚构对手。有义愤可以写，但每句带情绪的话前面须有一笔账。没有账的同等句式只是煽情。

一次分析用一次。后续每个回答不必重跑整套框架；框架重跑一遍不会让结论更对，只会让对话变长。
"""

MAINT = """## 十一 维护

本文件是构建产物，不手改。改条款改 `METHOD.md`（或 `原著调用表.md`），然后：

```
python3 /workspace/马克思主义体系/01-方法论与实做档案/skill/build_skill.py
```

`build_skill.py --check` 只比对不写入，指纹不一致即表示技能过期；`check.sh` 每次自检会跑这一项。

要检验本方法是否真的改变输出（而不是换了一套措辞），读 `references/回归题.md`：六题、四判据、满分 4 分，判分只看具体生产关系／分配未被当原因／国家出场／判词有材料。同一次会话内自评不算独立验证。
"""


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def han(text: str) -> int:
    return len(re.findall(r'[\u4e00-\u9fff]', text))


def strip_links(text: str) -> str:
    return re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)


def method_body() -> tuple[str, str]:
    """返回（开头立场段, 其余全文）。立场段单独放在读法之前，不与章节粘连。"""
    lines = METHOD.read_text(encoding='utf-8').splitlines()
    out = []
    for line in lines:
        if line.startswith('# '):
            continue
        if line.startswith('2026-11-14 改。'):
            continue
        out.append(line)
    body = strip_links('\n'.join(out).strip('\n'))
    blocks = body.split('\n\n')
    intro, rest = [], []
    for block in blocks:
        if block.startswith('## ') or rest:
            rest.append(block)
        else:
            intro.append(block)
    return '\n\n'.join(intro).strip(), '\n\n'.join(rest).strip()


def table_body() -> str:
    text = TABLE.read_text(encoding='utf-8')
    text = text.split('\n', 1)[1] if text.startswith('# ') else text
    text = text.lstrip('\n')
    text = re.sub(r'^配合 .*?使用：.*$', '', text, count=1, flags=re.M)
    text = strip_links(text)
    for old, new in (('一 总原则', '9.1 总原则'), ('二 按题调用', '9.2 按题调用'),
                     ('三 使用纪律', '9.3 使用纪律'), ('四 版本标注', '9.4 版本标注')):
        text = text.replace('## ' + old, '### ' + new)
    return text.strip('\n')


def build() -> str:
    m_sha, t_sha = sha(METHOD), sha(TABLE)
    head = (
        '---\n'
        'name: marxist-research-lenin-mao\n'
        f'description: {DESCRIPTION}\n'
        '---\n\n'
        '<!-- 构建产物，勿手改：python3 01-方法论与实做档案/skill/build_skill.py -->\n'
        f'<!-- 真源 METHOD.md sha256:{m_sha}（{han(METHOD.read_text(encoding="utf-8"))} 汉字）'
        f' · 原著调用表.md sha256:{t_sha} · 构建于 {date.today().isoformat()} -->\n\n'
        '# 马列毛研究：执行版\n\n'
    )
    intro, rest = method_body()
    rest = rest.replace('回归题见 tests/方法回归题。', '回归题见 `references/回归题.md`。')
    body = (
        intro + '\n\n' +
        READ_ME + '\n' +
        rest + '\n\n' +
        '## 九 原著调用表（按题取用）\n\n' +
        '这张表管「这个问题该回哪段文本、抓什么」。行内引文取自本地 `03-原始文献/原著/`，'
        '均为网页转写、无纸本页码。完整清单见 `03-原始文献/00-文献总目.md`'
        '（103 件，按 `===== 篇名 ｜ URL =====` 分节，按主题汇编不必联网）。\n\n' +
        table_body() + '\n\n' +
        TAIL + '\n' + MAINT
    )
    return head + body


def main() -> int:
    text = build()
    if '--check' in sys.argv:
        stale = []
        for target in (WS_OUT, SK_OUT):
            if not target.is_file():
                stale.append(f'缺 {target}')
            elif target.read_text(encoding='utf-8') != text:
                stale.append(f'过期 {target}')
        if stale:
            print('技能文件与 METHOD.md 不一致：' + '；'.join(stale))
            return 1
        print(f'技能文件与真源一致（{han(text)} 汉字）')
        return 0
    WS_OUT.parent.mkdir(parents=True, exist_ok=True)
    WS_OUT.write_text(text, encoding='utf-8')
    SK_OUT.parent.mkdir(parents=True, exist_ok=True)
    SK_OUT.write_text(text, encoding='utf-8')
    ref = SK_OUT.parent / 'references'
    ref.mkdir(exist_ok=True)
    if REF_SRC.is_file():
        (ref / '回归题.md').write_text(REF_SRC.read_text(encoding='utf-8'), encoding='utf-8')
    print(f'已生成：{WS_OUT}\n已生成：{SK_OUT}\n汉字 {han(text)}，字符 {len(text)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
