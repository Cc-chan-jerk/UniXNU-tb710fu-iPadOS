"""核验 G0 全量备份完整性并生成清单 + SHA256。

只读：只统计与哈希，不改动备份内容。
"""
import hashlib
import json
import os
import sys

DEST = r'E:\Projects\phoneProjects\TB710FU\repo\UniXNU-tb710fu-iPadOS\work\g0-backup\44826704ebc-20261204'

# 契约里的唯一数据分区（永不写入，但备份必须有）
CRITICAL = ('persist', 'modemst1', 'modemst2', 'fsg', 'fsc', 'devinfo', 'frp',
            'keystore', 'ssd', 'secdata', 'uefivarstore', 'cdt', 'ddr',
            'proinfo', 'lenovolock')


def sha256(path, chunk=1 << 22):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(chunk), b''):
            h.update(b)
    return h.hexdigest()


def main():
    if not os.path.isdir(DEST):
        raise SystemExit(f'not found: {DEST}')
    rows = []
    total = 0
    for lun in sorted(os.listdir(DEST)):
        d = os.path.join(DEST, lun)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name)
            if not os.path.isfile(p):
                continue
            size = os.path.getsize(p)
            total += size
            rows.append({'lun': lun, 'name': name, 'bytes': size})
    print(f'文件数: {len(rows)}   合计: {total} bytes = {total / 2**30:.2f} GiB')
    print()

    # 按 lun 汇总
    by_lun = {}
    for r in rows:
        by_lun.setdefault(r['lun'], [0, 0])
        by_lun[r['lun']][0] += 1
        by_lun[r['lun']][1] += r['bytes']
    print('按 LUN:')
    for lun in sorted(by_lun):
        n, b = by_lun[lun]
        print(f'  {lun}: {n:3d} files  {b / 2**30:8.2f} GiB')
    print()

    # 关键分区检查
    names = {os.path.splitext(r['name'])[0].lower(): r for r in rows}
    missing = [c for c in CRITICAL if c not in names]
    print('契约唯一数据分区:')
    for c in CRITICAL:
        r = names.get(c)
        if r:
            print(f"  OK   {c:14s} {r['lun']} {r['bytes']:>12d} bytes")
        else:
            print(f'  MISS {c}')
    if missing:
        print(f'\n警告：缺 {missing}')

    # GPT 备份
    print('\nGPT 备份文件:')
    for r in rows:
        if r['name'].startswith('gpt_'):
            print(f"  {r['lun']}/{r['name']}  {r['bytes']} bytes")

    # 关键大分区
    print('\n主要分区:')
    for key in ('userdata.bin', 'super.bin', 'metadata.bin'):
        for r in rows:
            if r['name'] == key:
                print(f"  {r['lun']}/{key}  {r['bytes']} bytes = {r['bytes'] / 2**30:.2f} GiB")

    # 写清单
    man = os.path.join(DEST, 'MANIFEST.json')
    with open(man, 'w', encoding='utf-8') as f:
        json.dump({'device': 'TB710FU', 'chip_serial': '44826704ebc',
                   'created': '2026-12-04', 'total_bytes': total,
                   'files': rows}, f, ensure_ascii=False, indent=1)
    print(f'\n清单 -> {man}')

    # 对关键分区与 GPT 计算 sha256（userdata/super 太大，跳过逐字节哈希，改记大小）
    sums = os.path.join(DEST, 'SHA256SUMS')
    lines = []
    print('\n计算 sha256（关键分区 + GPT + 小分区）…')
    for r in rows:
        p = os.path.join(DEST, r['lun'], r['name'])
        if r['bytes'] > 2 * 2**30:      # >2 GiB 跳过（userdata/super）
            print(f"  跳过 {r['lun']}/{r['name']} ({r['bytes'] / 2**30:.1f} GiB)")
            continue
        h = sha256(p)
        lines.append(f"{h}  {r['lun']}/{r['name']}")
        print(f"  {h[:16]}…  {r['lun']}/{r['name']}")
    with open(sums, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'\nSHA256SUMS -> {sums}  ({len(lines)} 项)')


if __name__ == '__main__':
    main()
