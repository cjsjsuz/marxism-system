#!/bin/bash
# 只读核对文件与声明；不修改文件，不评价理论效果。2026-11-08 修订。
# 用法：bash check.sh [-v]。读取、解析或子检查失败必须报告失败，不能按空结果通过。
set -eu
cd -- "$(dirname -- "$0")"
exec python3 - "${1:-}" <<'PY'
from pathlib import Path
import filecmp
import hashlib
import re
import sys
from urllib.parse import unquote, urlsplit

root = Path.cwd()
verbose = sys.argv[1] == '-v'
failures = []

def ok(message):
    print('  PASS  ' + message)

def bad(message):
    failures.append(message)
    print('  FAIL  ' + message)

def note(message):
    print('        ' + message)

def text(path):
    return path.read_text(encoding='utf-8')

def files(path):
    if not path.is_dir():
        raise FileNotFoundError('缺目录：' + str(path))
    # walk 的 onerror 不能静默忽略无权读取的目录。
    import os
    result = []
    def raise_error(error):
        raise error
    for directory, _, names in os.walk(path, onerror=raise_error):
        for name in names:
            p = Path(directory) / name
            if p.is_file():
                result.append(p)
    return sorted(result)

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
    return h.hexdigest()

def han(value):
    return len(re.findall(r'[\u4e00-\u9fff]', value))

def section(number, title, operation):
    print(f'== {number} {title} ==')
    try:
        operation()
    except (OSError, UnicodeError, ValueError) as error:
        bad(f'第{number}节检查未完成：{type(error).__name__}: {error}')

def mirror_check():
    source = root / '01-方法论与实做档案'
    target = Path('/skills/methodology')
    if target.is_dir():
        # skill/ 不参与镜像比对：技能入口在 /skills 自成一目录（2026-12-11）。
        a = {p.relative_to(source): p for p in files(source) if p.relative_to(source).parts[0] != 'skill'}
        b = {p.relative_to(target): p for p in files(target) if p.relative_to(target).parts[0] != 'skill'}
        differences = []
        for rel in sorted(a.keys() | b.keys()):
            if rel not in b:
                differences.append('缺 ' + str(rel))
            elif rel not in a:
                differences.append('多 ' + str(rel))
            elif not filecmp.cmp(a[rel], b[rel], shallow=False):
                differences.append('异 ' + str(rel))
        if differences:
            bad(f'方法论镜像与权威源不一致（{len(differences)} 件差异）')
            if verbose:
                for line in differences:
                    note(line)
        else:
            ok('方法论镜像逐字节一致')
    else:
        note('跳过：方法论镜像不存在，不等于已经同步')
    style_miss = []
    for rel in ('SKILL.md', 'references/specimens.md'):
        a = root / '06-文风工具-列宁毛式' / rel
        b = Path('/skills/lenin-mao-voice') / rel
        if not a.is_file() or not b.is_file() or not filecmp.cmp(a, b, shallow=False):
            style_miss.append(rel)
    if style_miss:
        bad(f'文风镜像有 {len(style_miss)} 件缺失或不一致；以工作区文风源为准')
        if verbose:
            for rel in style_miss:
                note(rel)
    else:
        ok('文风入口及示例镜像逐字节一致')
    note('当前会话 /skills 按规则只读；本检查不执行同步。')

def skill_check():
    """技能文件必须由 build_skill.py 从 METHOD.md 生成；手改或漏重生成即过期。"""
    import subprocess
    script = root / '01-方法论与实做档案/skill/build_skill.py'
    if not script.is_file():
        bad('缺构建脚本：01-方法论与实做档案/skill/build_skill.py')
        return
    result = subprocess.run([sys.executable, str(script), '--check'],
                            capture_output=True, text=True)
    message = (result.stdout or result.stderr).strip().splitlines()
    if result.returncode == 0:
        ok(message[-1] if message else '技能文件与真源一致')
    else:
        bad(message[0] if message else '技能文件校验失败')

def snapshots_check():
    directory = root / '01-方法论与实做档案/snapshots'
    if not directory.is_dir():
        raise FileNotFoundError(directory)
    manifests = {directory / 'v5.2/SHA256SUMS'}
    manifests.update(p / 'SHA256SUMS' for p in directory.iterdir() if p.is_dir())
    older = root.parent / '马克思主义体系-研究程序改写前/SHA256SUMS'
    if older.is_file():
        manifests.add(older)
    else:
        note('更早的研究程序改写前备份未在相邻目录找到；未校验该备份。')
    for manifest in sorted(manifests):
        before = len(failures)
        try:
            rows = [line for line in text(manifest).splitlines() if line.strip()]
            if not rows:
                raise ValueError('空校验清单')
            seen = set()
            for row in rows:
                match = re.fullmatch(r'([0-9a-fA-F]{64}) [ *](.+)', row)
                if not match:
                    raise ValueError('校验行格式无效：' + row)
                expected, relative = match.groups()
                rel = Path(relative)
                if rel.is_absolute() or '..' in rel.parts or relative in seen:
                    raise ValueError('越界或重复的校验路径：' + relative)
                seen.add(relative)
                if digest(manifest.parent / rel) != expected.lower():
                    bad('快照摘要不匹配：' + str(manifest.parent / rel))
            if len(failures) == before:
                ok(f'{manifest.parent.name}：{len(rows)} 件快照摘要通过')
        except (OSError, UnicodeError, ValueError) as error:
            bad(f'快照校验未完成 {manifest}: {error}')

def inventory_check():
    base = root / '03-原始文献'
    catalog = text(base / '00-文献总目.md')
    inventories = {name: files(base / name) for name in ('原著', '二手', '原件', '提取')}
    checks = [
        ('原著件数', len(inventories['原著']), r'\| 原著文件 \| ([\d,]+) 件'),
        ('原著汉字', sum(han(text(p)) for p in inventories['原著'] if p.suffix == '.txt'), r'原著汉字 \| \*\*([\d,]+)\*\*'),
        ('二手件数', len(inventories['二手']), r'\| 二手读物 \| (\d+) 件'),
        ('原件件数', len(inventories['原件']), r'\| 原件（epub/pdf） \| (\d+) 件'),
        ('提取层件数', len(inventories['提取']), r'\| 提取层 \| (\d+) 件'),
    ]
    for name, actual, pattern in checks:
        matches = re.findall(pattern, catalog)
        if len(matches) != 1:
            bad(f'{name}：总目声明缺失或重复，实测 {actual}')
            continue
        declared = int(matches[0].replace(',', ''))
        if actual == declared:
            ok(f'{name} = {actual}')
        else:
            bad(f'{name}：磁盘 {actual} / 总目 {declared}')
            note('先查漏件、重复与统计口径；不以改声明自动消除差异。')

def method_check():
    count = han(text(root / '01-方法论与实做档案/METHOD.md'))
    if count > 8000:
        bad(f'METHOD.md {count} 汉字，超过篇幅预算8000；审查复杂度，不机械删限定')
    else:
        ok(f'METHOD.md {count} 汉字（篇幅预算8000，非理论验收标准）')

def local_links(markdown):
    for value in re.findall(r'\]\(([^)]+)\)', markdown):
        value = value.strip('<>')
        if not urlsplit(value).scheme and not value.startswith('#'):
            yield unquote(value.split('#', 1)[0])

def runs_check():
    readme = root / '01-方法论与实做档案/README.md'
    rows = re.findall(r'^\|\s*(R\d+)\s*\|(.+)$', text(readme), flags=re.M)
    if not rows:
        raise ValueError('README未识别到任何实做条目，不能判为全部存在')
    seen = set()
    for number, row in rows:
        if number in seen:
            bad('实做编号重复：' + number)
        seen.add(number)
        links = list(local_links(row))
        if not links:
            bad(number + ' 没有可核对的文件链接')
            continue
        missing = [link for link in links if not (readme.parent / link).is_file()]
        if missing:
            bad(number + ' 文件链接缺失：' + '，'.join(missing))
        else:
            ok(number + ' 实做链接存在')

def entry_check():
    entries = ['00-导读.md', '05-计划.md', '01-方法论与实做档案/METHOD.md',
               '01-方法论与实做档案/README.md', '01-方法论与实做档案/记忆钩子.md',
               '01-方法论与实做档案/CHANGELOG.md', '01-方法论与实做档案/mirror.sh',
               '03-原始文献/00-文献总目.md', '06-文风工具-列宁毛式/SKILL.md',
               '01-方法论与实做档案/skill/SKILL.md']
    link_entries = {'00-导读.md', '05-计划.md', '01-方法论与实做档案/README.md',
                    '01-方法论与实做档案/METHOD.md', '01-方法论与实做档案/记忆钩子.md',
                    '06-文风工具-列宁毛式/SKILL.md'}
    for name in entries:
        p = root / name
        if not p.is_file():
            bad('缺入口：' + name)
            continue
        missing = [link for link in local_links(text(p)) if not (p.parent / link).exists()] if name in link_entries else []
        if missing:
            bad(name + ' 悬空链接：' + '，'.join(missing))
        else:
            ok(name)

def names_check():
    base = root / '03-原始文献'
    def normalize(value):
        return re.sub(r'[\s\u3000（）()\-_·・、，,/]', '', value)
    catalog = normalize(text(base / '00-文献总目.md'))
    before = len(failures)
    count = 0
    for directory, strict in [('二手', True), ('原件', False)]:
        for p in files(base / directory):
            key = normalize(re.split(r'[-—（(_]', p.stem)[0] or p.stem)
            if strict:
                count += 1
            if not key or key not in catalog:
                if strict:
                    bad('二手层有件但总目未留名：' + str(p.relative_to(base)))
                else:
                    note('原件层未逐件登记：' + str(p.relative_to(base)))
    if len(failures) == before:
        if count:
            ok(f'二手层 {count} 件均可在总目匹配名称（名称匹配不验证内容）')
        else:
            note('二手层为空，未执行逐件名称匹配；库存是否正确由第三节核对。')

for number, title, operation in [
    (1, '方法论及文风镜像差异（只比较）', mirror_check),
    (2, '各版快照校验', snapshots_check),
    (3, '文献库件数与字数', inventory_check),
    (4, 'METHOD.md篇幅', method_check),
    (5, '实做编号与README链接', runs_check),
    (6, '关键入口及现行链接', entry_check),
    (7, '文献逐件留名', names_check),
    (8, '技能文件与真源一致', skill_check),
]:
    section(number, title, operation)
print()
print(f'检查发现 {len(failures)} 项不一致或执行错误。' if failures else '上述文件检查均完成，未发现不一致。')
note('只检查文件与声明；不评价理论正确性或历史事实。')
sys.exit(1 if failures else 0)
PY
