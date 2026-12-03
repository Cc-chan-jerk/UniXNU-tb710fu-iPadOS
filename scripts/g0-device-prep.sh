#!/usr/bin/env bash
# G0 设备侧一键准备（只在构建机 Linux 上跑；本机 Windows 不可用）。
# 产出：work/device/latest.json（PAC/回滚索引/活动槽）、work/backup/（含 sha256 + 序列号）、本机 GPT 实测值。
#
# 用法（构建机 192.168.5.198）：
#   cd /home/jerk/Projects/phoneProjects/TB710FU/repo/UniXNU-tb710fu-iPadOS
#   bash scripts/g0-device-prep.sh 2>&1 | tee g0-prep.log
#
# 前置：设备进 9008/EDL 只读模式并用 USB 连接构建机；edl 已安装；构建机不是 Windows 盘。
set -uo pipefail

cd "$(dirname "$0")/.."
ROOT=$(pwd)
WRAP="$ROOT/scripts/tb.sh"

say() { printf '\n=== %s ===\n' "$*"; }
fail() { printf 'FAIL: %s\n' "$*" >&2; }

say "0. 环境自检（doctor）"
python3 ../tb710fu-hyperos/tools/tb710fu.py doctor 2>&1 | tail -30 || true
say "1. 确认 TB_WORK 落在本仓库"
export TB_WORK="$ROOT/work"
echo "TB_WORK=$TB_WORK"

say "2. 9008 只读检查（check）"
if ! "$WRAP" check; then
    fail "check 失败：设备是否在 9008 只读模式并已连接？"
    exit 1
fi
echo "--- work/device/latest.json ---"
python3 - <<'PY'
import json, pathlib
p = pathlib.Path('work/device/latest.json')
if p.is_file():
    d = json.loads(p.read_text())
    print(json.dumps(d, indent=2, ensure_ascii=False)[:3000])
else:
    print('latest.json 不存在')
PY

say "3. 完整只读备份（backup）"
if ! "$WRAP" backup; then
    fail "backup 失败"
    exit 1
fi
echo "--- work/backup/ ---"
ls -la work/backup/ 2>/dev/null | head -20

say "4. 记录备份 sha256 与芯片序列号"
find work/backup -maxdepth 2 -type f \( -name '*.json' -o -name 'SHA256SUMS*' \) 2>/dev/null | head -10
[ -f work/backup/SHA256SUMS ] && cat work/backup/SHA256SUMS | head -20 || true

say "5. 提醒：把 work/backup 另拷一份到不同物理盘"
echo '  rsync -a work/backup/ /mnt/other-disk/tb710fu-backup-'"$(date +%Y%m%d)"'/'

say "完成。请把 work/device/latest.json 与 work/backup 的 sha256/序列号贴回给智能体。"
say "未做任何写操作；本脚本只调用 check 与 backup。"
