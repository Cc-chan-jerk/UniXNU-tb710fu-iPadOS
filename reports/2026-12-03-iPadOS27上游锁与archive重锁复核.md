# iPadOS 27 上游锁与 kernel archive 重锁复核

## 结论

上一轮 G2-H 停在 `Framework revision differs from the device source lock`。根因不是单一 commit 过期：`upstream.lock.json` 直接来自同型号 **macOS 27.3** 仓，整份锁连同 source-storage / display archive 都按 macOS ABI 写死。继续复用这份锁会把 iPadOS 27 编进 macOS 27.3 的策略与 ABI 断言里。

本轮把锁和 kernel archive 配方重锁到当前 iPadOS 27 目标；同时确认 **signed root policy headers 尚未生成**，这是下一处真实停点，不能用 macOS 策略或合成断言替代。

## 锁字段消费者（逐项实查）

| 脚本 | 字段 | 行为 |
|---|---|---|
| `scripts/build-tb710fu-source-storage-archive.py:111-119` | `unixnu.commit`、`xnu_commit` | 比较框架 HEAD；用锁内 commit 反查 `kits/VerifiedRoot`、`drivers/VirtioMmioBlock`、`drivers/RamBlock` 的 gitlink |
| `scripts/build-tb710fu-source-storage.py:26,100-105` | `os_profile`、`kernelcache_sha256` | 读取 `framework/profiles/os/<os_profile>/profile.toml`，要求 profile 的 prelink kernelcache 与锁一致，并要求存在 OS/SystemOS/App 三个 root profile 字段 |
| `scripts/build-tb710fu-source-storage.py:162-167` | 环境变量 | 硬性要求 `('arm64e','27.0','macosx')`；iPadOS profile 的 `target` 缺省是 `ios`，因此该 recipe 不可直接用于本目标 |
| `scripts/build-tb710fu-gop-display.py:928-953` | `unixnu.commit`、`kernelcache_sha256` | 框架锁 + macOS 26C5035r display ABI fixture |
| `scripts/check-gop-display-abi.py:216-219` | `kernelcache_sha256`、`os_profile` | 断言 fixture 是 `abi=macos` 且 profile 以 `26C5035r` 结尾 |
| `scripts/build-tb710fu-{a750,adsp,bt,wifi,input,power,macos27-services}.py` | `unixnu.commit` | 仅比较框架 HEAD 或反查 gitlink |

因此只把 `unixnu.commit` 改成当前 HEAD 会让 archive 09 过第一道检查，但随后仍会撞上 macOS 27.3 的 `kernelcache_sha256` / `os_profile` / `macosx` 断言。

## 新锁取值（命令实读，不凭记忆）

```text
framework HEAD            137740473de6ce9026484f69eb3c5d1703cf77ee
os_profile                ipados-27.0.1-24A446
xnu_commit                ac9718fb1af618d5ce8678d0dc6e8a58f252216f
kernelcache_sha256        38e6d9fa5f789b8228f4617ef4c6d2a3fd8ab564abdc9b62920f1db53fc1780a
XnuPrelink                34c80648e10bb08c13c44502e165fab37342049f
DarwinBoot                98f528dd3c367c22de8635254494b52a0d67e343
GopFramebuffer            96c183498769aadd9af774ee71588570afb9b5e3
AppleKeyStoreState        309cf58559f4671cc8541c9375440801a698c671
RamBlock                  00a6e5dd6bb1709e817e13daec7986308cfb6d0f
```

证据：构建机 `unixnu status --json -D .` 的 `modules` 列表，`UniXNU/profiles/os/ipados-27.0.1-24A446/profile.toml:8,32`，以及 `git -C ../UniXNU rev-parse HEAD`。

## 配方调整

- `board.toml` 的 `kernel.archives` 把 macOS 专属 `build-tb710fu-source-storage-archive.py` 换成 `build-tb710fu-ipados-source-storage.py --policy-dir scripts/policies/ipados-27.0.1-24A446`；该包装器把 `--tree` 绑定到 resolved tree、`--device` 绑定到 `UNIXNU_DEVICE`，再调用框架 `build-sheng-source-storage.py`。框架 recipe 明确支持 arm64e iPadOS 26+（`UniXNU/scripts/build-sheng-source-storage.py:104-108`）和 OS/SystemOS 两个窗口（`:118-124`）。直接调用框架脚本会把 `device` 默认成 resolved tree，从而找不到 `package/BootLog.c`；本轮实跑已复现该报错。
- `board.toml` 的 `kernel.archives` 把 macOS 专属 `build-tb710fu-gop-display.py` 换成 `build-gop-legacy-display-27.py`；该脚本按 `UNIXNU_IPSW_BUILD=24A446`、`MACOS=False` 选择 `legacy-display-24A446.json`，Ethernet/SoftwareAES 的 macOS-only fixture 分支不执行（`scripts/build-gop-legacy-display-27.py:19-21,751,836`）。
- `payload.root_policies` 与 `configs/tb710fu_ipados27_defconfig` 的 `CONFIG_XNU_EXTRA_LD_ARCHIVES` 改为 `build/sheng-source-storage/root-policies.bin` / `libShengSourceStorage.a`，并加入 `libNativeLegacyDisplay.late.a`。
- 实跑发现框架 recipe 还要求 `drivers/ShengUfs/NativeUfs.cpp`、`tree/kits/VerifiedRoot/include` 与 `tree/drivers/VirtioMmioBlock`。已从 `UniXNU/out/feeds/ShengUfs-38c19c2b`（HEAD `99d8bcd3e43dd24fc3c8437c67b5d4cc71ab94d0`）恢复 31 个 ShengUfs 源文件到目标仓 `drivers/ShengUfs/`；包装器按 `components.toml` 的真实框架路径为后两个目录建立只读链接。未改框架源码。
- `upstream.lock.json` 改为本目标的 framework/profile/kernelcache 与当前 gitlink 值；不再携带 macOS 27.3 的 `26C5035r` kernelcache 与 `macos-27.3-26C5035r` profile。

## 仍然缺的真实输入

`scripts/policies/ipados-27.0.1-24A446/{OS,SystemOS}/` 目前只有 `verification.json`，没有 `manifest.header.bin` 与 `trusted-key.bin`。`UniXNU/scripts/make-root-policies.py:32-78` 说明这两个文件必须由实际 OS/SystemOS 原始镜像、owner key 与 C 校验器生成；`scripts/build-sheng-source-storage.py:124-153` 会逐字段核对签名、UUID、image SHA、generation 与 verification 记录。

`unixnu ipsw info -D . --os 27` 实读窗口大小：

```text
OS               043-68950-668.dmg.aea   8,254,390,272 B
Cryptex1,SystemOS 043-69086-713.dmg.aea  2,348,810,240 B
```

这两份 AEA DMG 尚未解密/提取，也没有生成 `*.vroot` hash tables。按 `make-root-policies.py` 生成 signed headers 之前，不能生成可信的 `root-policies.bin`。

## 下一步

1. 用 Apple IPSW 工具链按 `ipsw info` 给出的路径提取并解密 OS / SystemOS 原始镜像；保持镜像 SHA 与 profile `:123-126` 一致。
2. 运行 `make-root-policies.py --tree <resolved tree> --output scripts/policies/ipados-27.0.1-24A446 --window OS=<image>:<uuid> --window SystemOS=<image>:<uuid>`，生成两份 `manifest.header.bin`、`trusted-key.bin` 与 `verification.json`，并把 `hashes.bin` 作为 `OS.vroot` / `SystemOS.vroot` 留到 G3。
3. 重新跑 `unixnu kernel`，确认 source-storage 与 display archive 全通过；随后再执行 strict prelink 与 ABI 审计。

当前不得用 macOS 26C5035r 的 `trusted-key.bin` / `manifest.header.bin` 顶替，也不得把 verification-only 目录改成弱校验。G2-H 仍未通过，G2 仍为 PENDING。
