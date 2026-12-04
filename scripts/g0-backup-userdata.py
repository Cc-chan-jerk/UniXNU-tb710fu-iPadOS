#!/usr/bin/env python3
"""G0 真全量备份补充脚本：在官方 backup 之外，单独只读 userdata。

背景（不改参考仓库）：
  tb710fu-hyperos/tools/tb/backup.py:16  SKIP = ('userdata',)
  官方 backup 硬编码跳过 userdata，且没有命令行开关。用户要求「真全量（含 userdata）」，
  因此本脚本复用官方 EdlSource 的只读读取路径，按 SUPER_CHUNK 的分片方式把 userdata
  追加写入同一个备份目录，并登记到 backup.json / SHA256SUMS 的同一套格式里。

只读保证：
  只调用 EdlSource.read_sectors()，其内部是 edl 的读命令（无写入路径）。
  不调用 flash / restore / write / erase。

用法（构建机 Linux，设备在 9008）：
  cd <本目录>
  python3 scripts/g0-backup-userdata.py --backup-dir work/backup/<serial>-<time>

前提：
  1. 已跑过官方 backup（同一目录里有 backup.json，含 GPT 与分区表）
  2. 设备仍在 9008
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HYPEROS = ROOT.parent / 'tb710fu-hyperos'
sys.path.insert(0, str(HYPEROS / 'tools'))

from tb import backup as official  # noqa: E402
from tb import layout  # noqa: E402
from tb.sources import EdlSource, SourceError, find_loader, WORK  # noqa: E402

CHUNK = 1 << 30  # 1 GiB pieces, same idea as SUPER_CHUNK in the official backup


def gib(n):
    return f'{n / 2**30:.2f} GiB'


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--backup-dir', required=True,
                    help='官方 backup 已建立的目录（work/backup/<serial>-<time>）')
    ap.add_argument('--partitions', default='userdata',
                    help='逗号分隔，默认 userdata；也可指定其它被官方跳过的分区')
    ap.add_argument('--loader', default=None)
    ap.add_argument('--no-reset', action='store_true', help='读完留在 9008')
    a = ap.parse_args()

    dest = Path(a.backup_dir)
    state_path = dest / 'backup.json'
    if not state_path.is_file():
        raise SystemExit(f'{state_path} 不存在：先用官方 scripts/tb.sh backup 建立备份目录')
    state = json.loads(state_path.read_text())
    print(f'备份目录：{dest}')
    print(f'设备：{state.get("device")}')

    loader = find_loader(a.loader)
    os.makedirs(os.path.join(WORK, 'device'), exist_ok=True)
    log = os.path.join(WORK, 'device', f'userdata-{time.strftime("%Y%m%d-%H%M%S")}.log')
    print(f'加载器：{loader}')
    print(f'日志：{log}')
    print('连接 9008（只读）…', flush=True)
    src = EdlSource(loader, log)
    print(f'当前槽：{src.slot}')

    names = [n.strip() for n in a.partitions.split(',') if n.strip()]
    for name in names:
        if name not in src.parts:
            raise SystemExit(f'GPT 里没有分区 {name}')
        p = src.parts[name]
        print(f'\n== {name}: LUN {p["lun"]}  start {p["start"]}  sectors {p["sectors"]}  {gib(p["bytes"])}')

        path = dest / f'{name}.bin'
        already = state.get('items', {}).get(f'{name}.bin')
        if already and path.is_file() and path.stat().st_size == p['bytes']:
            print(f'  已完整存在（{already["sha256"][:16]}…），跳过')
            continue

        done = 0
        if path.is_file() and path.stat().st_size < p['bytes']:
            done = path.stat().st_size
            print(f'  续读：已有 {gib(done)}')
        chunk_sectors = CHUNK // layout.SECTOR
        start_t = time.time()
        resumed_from = done
        with open(path, 'r+b' if path.is_file() else 'wb') as out:
            out.truncate(done)
            while done < p['bytes']:
                first = done // layout.SECTOR
                count = min(chunk_sectors, p['sectors'] - first)
                piece = dest / f'.{name}.piece'
                src.read_sectors(p['lun'], p['start'] + first, count, str(piece))
                got = piece.stat().st_size
                if got != count * layout.SECTOR:
                    raise SourceError(f'{name}: 这一段读到 {got} 字节，应为 {count * layout.SECTOR}')
                with open(piece, 'rb') as f, open(path, 'r+b') as out2:
                    out2.seek(done)
                    shutil.copyfileobj(f, out2, 1 << 22)
                piece.unlink()
                done += got
                # 每片都落状态：断了能续
                items = state.setdefault('items', {})
                items[f'{name}.bin'] = {'bytes': done, 'sha256': None, 'partial': True}
                official._save(dest, state)
                elapsed = max(time.time() - start_t, 1)
                rate = (done - resumed_from) / elapsed / 2**20
                print(f'  {name} {gib(done)} / {gib(p["bytes"])}  ({rate:.0f} MiB/s)', flush=True)

        print(f'  校验 {name} …', flush=True)
        digest = file_sha256(path)
        items = state.setdefault('items', {})
        items[f'{name}.bin'] = {'bytes': p['bytes'], 'sha256': digest}
        official._save(dest, state)
        print(f'  {name}.bin  {p["bytes"]} bytes  sha256 {digest}')

    total = sum(v.get('bytes') or 0 for v in state.get('items', {}).values())
    partial = [k for k, v in state.get('items', {}).items() if v.get('partial')]
    print(f'\nbackup.json items 合计 {gib(total)}；未完成项 {len(partial)}')
    if partial:
        print('  未完成：', ', '.join(partial))
    print('\n注意：SHA256SUMS 由官方 backup 在它认为「完整」时写一次（它不含 userdata）。')
    print('      userdata 的 sha256 记录在 backup.json 的 items["userdata.bin"]。')
    if not a.no_reset:
        print('复位设备（离开 9008）…')


if __name__ == '__main__':
    main()
