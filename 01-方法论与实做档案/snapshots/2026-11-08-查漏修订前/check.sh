#!/bin/bash
# 马克思主义体系自检（2026-10-23 建）
#
# 存在理由：三十处历史缺陷里二十余处是纯计数错（件数、字数、份数、分母），
# 每一次都靠人眼数、每一次都数错，两份描述同一件事的文档还会互相矛盾。
# 人眼记账这个方法本身不成立，故把它换成脚本。
#
# 纪律：本脚本只核对「文档声明」与「磁盘实际」是否一致，不改任何文件、不自动修复。
#       不一致就报出来，由人决定改文档还是改磁盘。
# 用法：bash check.sh        # 全项核对
#       bash check.sh -v     # 附带打印实测值

set -u
cd "$(dirname "$0")" || exit 2
VERBOSE=0
[ "${1:-}" = "-v" ] && VERBOSE=1

FAIL=0
ok()   { printf '  \033[32mPASS\033[0m  %s\n' "$1"; }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAIL=$((FAIL+1)); }
note() { printf '         %s\n' "$1"; }

echo "== 1 方法论及文风镜像差异（只比较） =="
if [ -d /skills/methodology ]; then
  OUT=$(bash 01-方法论与实做档案/mirror.sh 2>&1)
  RC=$?
  if [ "$RC" -ne 0 ]; then
    bad "方法论镜像检查执行失败（退出码 $RC）"
    printf '%s\n' "$OUT"
  elif echo "$OUT" | grep -qE '^(缺|异|多) '; then
    N=$(printf '%s\n' "$OUT" | grep -cE '^(缺|异|多) ')
    bad "方法论镜像与权威源不一致（${N} 件差异）"
    if [ "$VERBOSE" = 1 ]; then
      echo "$OUT" | grep -E '^(缺|异|多) ' | sed 's/^/         /'
    fi
    note "当前会话 /skills 按规则只读；不执行 --sync。读取工作区现行稿。"
  else
    ok "方法论镜像逐字节一致"
  fi
else
  note "跳过：方法论镜像不存在，不等于已经同步"
fi
STYLE_MISS=0
for rel in SKILL.md references/specimens.md; do
  if ! cmp -s "06-文风工具-列宁毛式/$rel" "/skills/lenin-mao-voice/$rel"; then
    STYLE_MISS=$((STYLE_MISS+1))
    [ "$VERBOSE" = 1 ] && note "文风镜像缺失或不一致：$rel"
  fi
done
if [ "$STYLE_MISS" -ne 0 ]; then
  bad "文风镜像有 ${STYLE_MISS} 件缺失或不一致；以工作区文风源为准"
else
  ok "文风入口及示例镜像逐字节一致"
fi

echo "== 2 快照校验 =="
if ( cd 01-方法论与实做档案/snapshots/v5.2 && sha256sum -c SHA256SUMS >/dev/null 2>&1 ); then
  ok "snapshots/v5.2 四份 sha256 全部通过"
else
  bad "快照校验失败（回滚基线被改动等于回滚失效）"
  ( cd 01-方法论与实做档案/snapshots/v5.2 && sha256sum -c SHA256SUMS 2>&1 | grep -v ': OK' | sed 's/^/         /' )
fi

echo "== 3 文献库件数与字数 =="
PYPATH=""
command -v python3 >/dev/null 2>&1 && PYPATH=python3 || PYPATH=python
TMP=$(mktemp)
"$PYPATH" - > "$TMP" <<'PY'
import re, os, sys
base = '03-原始文献'
def count(d, pat='*'):
    n = 0
    for root, _, fs in os.walk(os.path.join(base, d)):
        n += len(fs)
    return n
def han(path):
    t = open(path, encoding='utf-8', errors='ignore').read()
    return len(re.findall(r'[\u4e00-\u9fff]', t))
def han_tree(d):
    n = 0
    for root, _, fs in os.walk(os.path.join(base, d)):
        for f in fs:
            if f.endswith('.txt'):
                n += han(os.path.join(root, f))
    return n

cat = open(os.path.join(base, '00-文献总目.md'), encoding='utf-8').read()
def decl(pat):
    m = re.search(pat, cat)
    return int(m.group(1).replace(',', '')) if m else None

checks = [
    ('原著件数', count('原著'), decl(r'\| 原著文件 \| ([\d,]+) 件')),
    ('原著汉字', han_tree('原著'), decl(r'原著汉字 \| \*\*([\d,]+)\*\*')),
    ('二手件数', count('二手'), decl(r'\| 二手读物 \| (\d+) 件')),
    ('原件件数', count('原件'), decl(r'\| 原件（epub/pdf） \| (\d+) 件')),
    ('提取层件数', count('提取'), decl(r'\| 提取层 \| (\d+) 件')),
]
for name, real, d in checks:
    if d is None:
        print('BAD\t%s\t总目未声明，实测 %s' % (name, real))
    elif real == d:
        print('OK\t%s\t%s' % (name, real))
    else:
        print('BAD\t%s\t磁盘 %s / 总目写 %s' % (name, real, d))
PY
while IFS=$'\t' read -r st name detail; do
  case "$st" in
    OK)  ok "$name = $detail" ;;
    BAD) bad "$name：$detail"; note "修：改总目，不改磁盘（磁盘是事实）" ;;
  esac
done < "$TMP"
rm -f "$TMP"

echo "== 4 METHOD.md 篇幅 =="
M_C=$(python3 -c "import re;print(len(re.findall(r'[\u4e00-\u9fff]',open('01-方法论与实做档案/METHOD.md',encoding='utf-8').read())))")
if [ "$M_C" -gt 8000 ]; then
  bad "METHOD.md ${M_C} 汉字，超过篇幅预算 8000：请审查复杂度，不机械删除必要限定"
else
  ok "METHOD.md ${M_C} 汉字（篇幅预算 8000，非理论验收标准）"
fi
note "字数只报实测，不比对任何文档里写的数字——「用字数注记校验字数」是自指污染，2026-10-16 已踩过"

echo "== 5 实做编号与 README 台账 =="
MISS=0
for n in $(grep -oE '\| R0[0-9] ' 01-方法论与实做档案/README.md | grep -oE 'R0[0-9]' | sort -u); do
  if ls 01-方法论与实做档案/runs/ 2>/dev/null | grep -q "^${n}"; then :; else
    bad "README 台账里的 ${n} 在 runs/ 下找不到文件"; MISS=$((MISS+1)); fi
done
[ "$MISS" = 0 ] && ok "README 台账所列 R0x 均有对应记录"

echo "== 6 关键入口文件存在 =="
for f in 00-导读.md 05-计划.md \
         01-方法论与实做档案/METHOD.md 01-方法论与实做档案/CHANGELOG.md \
         01-方法论与实做档案/mirror.sh 03-原始文献/00-文献总目.md \
         01-方法论与实做档案/runs/R05-限枪与百亿/00-评估.md; do
  [ -f "$f" ] && ok "$f" || bad "缺 $f"
done

echo "== 7 文献逐件留名（二手层严格，原件层只提示）=="
TMP7=$(mktemp)
python3 - > "$TMP7" <<'PY'
import os, re
base = '03-原始文献'
cat = open(os.path.join(base, '00-文献总目.md'), encoding='utf-8').read()
def norm(s):
    return re.sub(r'[\s\u3000（）()\-_·・、，,/]', '', s)
NC = norm(cat)
for d, strict in (('二手', True), ('原件', False)):
    root_dir = os.path.join(base, d)
    for r, _, fs in os.walk(root_dir):
        for f in sorted(fs):
            stem = os.path.splitext(f)[0]
            key = re.split(r'[-—（(_]', stem)[0] or stem
            key = norm(key)
            if key and key in NC:
                print('OK\t%s\t%s' % (os.path.join(d, f), key))
            else:
                print('%s\t%s\t%s' % ('BAD' if strict else 'WARN', os.path.join(d, f), key or '空'))
PY
while IFS=$'\t' read -r st name key; do
  case "$st" in
    OK)   : ;;
    BAD)  bad "二手层有件但总目未留名：$name"; note "修：在总目第七节补一行并定性（不命名就等于没登记，引用时查不到它不能引）" ;;
    WARN) note "提示：原件层未逐件登记：$name（总目只报了件数，未列条目；不算缺陷）" ;;
  esac
done < "$TMP7"
grep -q '^BAD' "$TMP7" || ok "二手层每件均已在总目第七节留名"
rm -f "$TMP7"

echo
if [ "$FAIL" = 0 ]; then
  echo "全部通过（$0）"
else
  echo "检查发现 ${FAIL} 项不一致或执行错误；按报告核实原因，不自动修复。"
fi
note "本脚本只检查文件与声明，不评价理论正确性或历史事实。"
exit $FAIL
