#!/bin/bash
# 用途：把方法论权威源镜像到 /skills/methodology。
# 存在理由：某些会话处于 skills-only 模式时，read_file 只允许读 /skills/，
#           而 kelivo_fetch 也不接受 kelivo://workspace/... 链接；此时工作区文件读不到，
#           加载钩子会失败。镜像提供一条 read_file 能走的读取路径。
# 2026-12-11：镜像排除 skill/ 子目录。技能入口自成一个 /skills 目录
#   （/skills/marxist-research-lenin-mao），再镜像一份会在 /skills 里出现同 name 的第二份。
# 纪律：镜像**不是副本、不是备份、不承担回滚**。权威源永远是 $SRC（见下方）。
# 2026-10-17 迁址：本目录由 /workspace/methodology-runs/ 移到
#   /workspace/马克思主义体系/01-方法论与实做档案/ ，内部结构未动，SRC 随之改指新址。
#       两边不一致时，一律以工作区为准，并且**不得**用镜像去覆盖工作区。
# 用法：
#   bash mirror.sh           只核对（默认，不写任何文件）
#   bash mirror.sh --sync    以工作区为准刷新镜像
set -u

SRC="/workspace/马克思主义体系/01-方法论与实做档案"
DST="/skills/methodology"
SYNC=0
[ "${1:-}" = "--sync" ] && SYNC=1

if [ ! -d "$SRC" ]; then
  echo "错误：权威源不存在：$SRC"
  exit 2
fi

if [ "$SYNC" = "1" ]; then
  mkdir -p "$DST"
  # 2026-10-16 修：原实现只做 cp -r，目标侧的已删文件会残留（首次同步即残留了
  # current/_基线副本-CORE-v5.2.md），核对时报「多」，镜像逐渐失真。
  # 现改为先清空再复制，保证镜像 == 权威源。
  if command -v rsync >/dev/null 2>&1; then
    rsync -a --delete --exclude 'skill' "$SRC"/ "$DST"/
  else
    find "$DST" -mindepth 1 -depth -delete 2>/dev/null
    cp -r "$SRC"/. "$DST"/
    rm -rf "$DST/skill"
  fi
  echo "已刷新镜像：$SRC -> $DST"
fi

if [ ! -d "$DST" ]; then
  echo "镜像不存在：$DST（用 --sync 建立）"
  exit 3
fi

cd "$SRC" || exit 2
find . -type f -not -path './skill/*' | sort | while read -r f; do
  a=$(sha256sum "$f" 2>/dev/null | cut -d' ' -f1)
  b=$(sha256sum "$DST/$f" 2>/dev/null | cut -d' ' -f1)
  if [ -z "$b" ]; then
    echo "缺  $f"
  elif [ "$a" != "$b" ]; then
    echo "异  $f"
  fi
done
find "$DST" -type f | while read -r f; do
  rel="${f#$DST/}"
  case "$rel" in skill/*) continue;; esac
  [ -f "$SRC/$rel" ] || echo "多  $rel"
done
echo "核对完毕：以上无输出即两边逐字节一致（镜像不含独立内容，多出的条目会使本次核对报告「多」）。"
