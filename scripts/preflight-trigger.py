#!/usr/bin/env python3
"""触发前核验：不联网、不改文件，只读检查 workflow 与脚本的每一项前置。"""
import json
import re
import subprocess
import sys
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT.parent / 'UniXNU'
ok = []
bad = []


def chk(name, cond, detail=''):
    (ok if cond else bad).append((name, detail))
    print(('  OK   ' if cond else '  FAIL ') + name + ((' — ' + detail) if detail else ''))


print('== 触发前核验 ==')

# 1. workflow 存在且默认完整构建
wf = ROOT / '.github/workflows/tb710fu-macos-prelink.yml'
chk('workflow 文件存在', wf.is_file())
text = wf.read_text(encoding='utf-8')
chk('check_only 默认 false（点 Run 即完整构建）',
    re.search(r'check_only:.*?default: false', text, re.S) is not None)
chk('core_ref 与本地 UniXNU HEAD 一致',
    '137740473de6ce9026484f69eb3c5d1703cf77ee' in text and
    subprocess.run(['git', '-C', str(CORE), 'rev-parse', 'HEAD'],
                   capture_output=True, text=True).stdout.strip() == '137740473de6ce9026484f69eb3c5d1703cf77ee')
chk('runs-on macos-26', 'runs-on: macos-26' in text)
chk('上传 artifact 步骤存在', 'upload-artifact' in text)

# 2. 脚本
sh = ROOT / 'scripts/build-tb710fu-macos-prelink.sh'
chk('prelink 脚本存在', sh.is_file())
sht = sh.read_text(encoding='utf-8')
chk('脚本 LF 行尾（无 CRLF）', '\r\n' not in sht)
# WSL 的 /usr/bin/bash 会被安全策略拦截；优先用 PortableGit 自带的 bash。
_candidates = [
    Path.home() / '.workbuddy/binaries/PortableGit/versions/1.3.0/bin/bash.exe',
    Path('C:/Users/gpfei/.workbuddy/binaries/PortableGit/versions/1.3.0/bin/bash.exe'),
    Path('/usr/bin/bash'),
]
BASH = next((str(p) for p in _candidates if p.exists() and 'WindowsApps' not in str(p)
             and 'system32' not in str(p).lower()), 'bash')
r = subprocess.run([BASH, '-n', str(sh)], capture_output=True, text=True)
chk('bash -n 通过', r.returncode == 0, (r.stderr.strip() or r.stdout.strip())[:100])
chk('CHECK_ONLY 不再误杀 [kernel.prelink]',
    "grep -q 'kernel.prelink'" not in sht)
chk('脚本检查 sw_vers/flex/m4/llvm/lld',
    all(t in sht for t in ('sw_vers', 'flex', 'm4', 'llvm-objcopy', 'ld.lld')))
chk('脚本导出 UNIXNU_XNU_VERSION=12377.121.6', '12377.121.6' in sht)

# 3. board.toml
b = ROOT / 'board.toml'
import tomllib
d = tomllib.loads(b.read_text(encoding='utf-8'))
chk('board.toml 可解析', True)
chk('os_profile = ipados-27.0.1-24A446', d['board']['os_profile'] == 'ipados-27.0.1-24A446',
    d['board']['os_profile'])
chk('prelink roots 44 项', len(d['kernel']['prelink']['roots']) == 44,
    str(len(d['kernel']['prelink']['roots'])))
chk('os_overrides 挂起 regression_policy',
    d.get('os_overrides', {}).get('ipados-27.0.1-24A446', {}).get('remove') ==
    ['kernel.prelink.regression_policy'])
chk('board 未覆盖 regression_policy/extra_args',
    'regression_policy' not in d['kernel']['prelink'] and
    'extra_args' not in d['kernel']['prelink'])
# size_mib 是未压缩 FAT 卷（payload.py:191 原样拷贝 kernel，DarwinBoot 不解压），
# 必须容纳 strict kernel(91.8 MiB) + ADT/trust/addon/vroot/seed；ramdisk_max_bytes
# 才是 vendor_boot 的 96 MiB 限制，它约束的是 uefi-chunks 压缩后的 ramdisk
# (bootimg.py:131-133)。
chk('payload size_mib 能容纳 91.8 MiB kernel', d['payload']['size_mib'] >= 92,
    f"{d['payload']['size_mib']} MiB")
chk('ramdisk_max_bytes = 100663296 (96 MiB 分区实测值)',
    d['bootimg']['image']['ramdisk_max_bytes'] == 100663296)
chk('packed_data_ramdisk = true', d['payload']['adt'].get('packed_data_ramdisk') is True)
chk('defconfig 存在', (ROOT / 'configs/tb710fu_ipados27_defconfig').is_file())

# 4. profile（框架侧）
prof = CORE / 'profiles/os/ipados-27.0.1-24A446/profile.toml'
pt = prof.read_text(encoding='utf-8')
chk('profile 自带 regression_policy', 'regression_policy' in pt)
chk('profile 含 --fileset-reference', '--fileset-reference' in pt)
chk('profile 含 --allow-missing（官方 bring-up 策略）', '--allow-missing' in pt)
chk('kernelcache_sha256 = 38e6d9fa...', '38e6d9fa5f789b8228f4617ef4c6d2a3fd8ab564abdc9b62920f1db53fc1780a' in pt)

# 5. fileset reference 脚本与 archive
ref_script = CORE / 'scripts/build-fileset-release-reference.py'
chk('build-fileset-release-reference.py 存在', ref_script.is_file())
rst = ref_script.read_text(encoding='utf-8')
# stub_names 是从 XNU build log 正则提取的（:154），不是硬编码清单；核验提取机制本身存在即可。
chk('reference 脚本按 build log 提取 native stub（:154）',
    'stub_names' in rst and 'native-stubs.c' in rst)

# 6. policy 文件
pol = CORE / 'scripts/policies/ipados-27.0.1-24A446/prelink-regression.json'
chk('policy 文件存在且 kernelcache sha 匹配',
    pol.is_file() and json.loads(pol.read_text())['kernelcache_sha256'] ==
    '38e6d9fa5f789b8228f4617ef4c6d2a3fd8ab564abdc9b62920f1db53fc1780a')

# 7. board.toml 引用的框架侧脚本必须存在（它们由 ctx.tree 解析，不在设备仓库）
frame_tools = [
    'scripts/build-boot-runtime.py', 'scripts/seed-data-skip-setup.py',
    'scripts/patch-xnu-entry-probe.py', 'scripts/seal-source-crypto-kernel.py',
    'scripts/build-fileset-release-reference.py',
]
missing_tools = [t for t in frame_tools if not (CORE / t).is_file()]
chk('框架侧 payload/runtime 脚本齐备', not missing_tools, ', '.join(missing_tools))

# 8. 设备仓库硬件构建脚本
dev_scripts = [
    'build-tb710fu-cdc-log.py', 'build-tb710fu-ipados-source-storage.py',
    'build-tb710fu-ipados-gop-display.py', 'build-tb710fu-a750.py',
    'build-tb710fu-power.py', 'build-tb710fu-adsp.py', 'build-tb710fu-input.py',
    'build-tb710fu-wifi.py', 'build-tb710fu-bt.py',
]
missing_dev = [s for s in dev_scripts if not (ROOT / 'scripts' / s).is_file()]
chk('设备仓库硬件构建脚本齐备', not missing_dev, ', '.join(missing_dev))

# 9. 本地改动已推送
r = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain'], capture_output=True, text=True)
chk('设备仓库工作区干净（改动已提交）', r.stdout.strip() == '', r.stdout.strip()[:120])

print()
print(f'结果：{"PASS" if not bad else "FAIL"}（{len(ok)} 项通过，{len(bad)} 项失败）')
sys.exit(0 if not bad else 1)
