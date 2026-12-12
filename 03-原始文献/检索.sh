#!/bin/sh
# 原著全文检索入口，参数见 检索.py 头部说明
exec python3 "$(dirname "$0")/检索.py" "$@"
