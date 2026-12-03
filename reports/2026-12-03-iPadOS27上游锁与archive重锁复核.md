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

## 已核验的策略输入

重跑后 root policy preflight 输出 `root policies: 2 windows - matching owner key, UUIDs and verified image records`，archive 09 已通过。构建机 `scripts/policies/ipados-27.0.1-24A446/{OS,SystemOS}/` 实有 `manifest.header.bin`、`trusted-key.bin`、`verification.json`；已同步回目标仓。

本地逐字段复验：

```text
OS        header 544 B, magic VROOT01, image_sha256 8a12cdad…739, uuid 2F8E6EED-…A2DD4
SystemOS  header 544 B, magic VROOT01, image_sha256 d5b4873d…4cdb4a, uuid F914C62A-…C339A
owner key SHA-256 73090c0a8fb76a83742486247e32ab2f77dc781723c8f798a7c1e73836c45945
```

两份 header 的 image SHA、UUID、key SHA 均与各自 `verification.json` 一致；`root_policies.validate` 也要求 `real_c_signature_and_block_verification=true`、`original_image_modified=false`、block count 与 image bytes 一致。没有用 macOS 26C5035r 策略顶替，也没有改成弱校验。

## 当前编译停点

补齐 `tree/kits/sheng` 后曾出现部署版本断言：

```text
Kernel compilation recipe: deployment (2, 1114112), expected (2, 1769472)
```

实读旧 bootstrap 对象 `IOPlatformExpert.cpo` 与 `startup.o` 的 `LC_BUILD_VERSION` 均为 `0x110000`（iOS 17.0），而 `kernel_target.py` 按 `UNIXNU_IOS_VERSION=27.0` 期望 `0x1b0000`。已删除 resolved tree 的 `build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837` 生成对象并强制重跑 bootstrap；复验结果：

```text
IOPlatformExpert.cpo  LC_BUILD_VERSION minos=0x1b0000
startup.o             LC_BUILD_VERSION minos=0x1b0000
link.filelist         197,377 B
```

没有改 `kernel_target.py` 放宽断言，也没有 patch Mach-O load command。重跑后部署断言消失，archive 09 通过，archive 10 已生成 `NativeLegacyDisplay`、`AppleKeyStoreState`、`NativeGOPPresenter` 对象。随后逐项补齐：

- 从 `UniXNU-sheng` 的 pinned gitlink 恢复 `Ath12kWifi@61c3fac…`、`QcaBluetooth@a47409…`、`QcomDwc3@d4e96f3…`、`ShengHidInput@1140614…`、`ShengNovatekTouch@988239b…`；从框架 gitlink 恢复 `QcomGeniSpi@eac47ba…`，共 341 个文件到目标仓 `drivers/`。
- `IOHIDTypes.h` 缺 `IOKit/graphics/IOGraphicsTypes.h`：从 `apple-oss-distributions/IOGraphics` 的公开头取 76,481 B（SHA-256 `e7221e3a…e723ea3a698cda46`），新增目标仓 `scripts/headers/IOKit/graphics/IOGraphicsTypes.h`；因 `prepare-storage-headers.py` 会重建 include 目录，改为在该脚本重建后落地，而不是提前复制。
- 实跑确认 `build/sheng-source-drivers/headers/include/IOKit/graphics/IOGraphicsTypes.h` 已存在，上一处 fatal error 消失。

当前 archive 10 停在下一处缺失：

```text
IOKit/hid/IOHIDDevice.h:38:10: fatal error:
  'HIDDriverKit/IOHIDDevice.h' file not found
```

`scripts/build-sheng-source-drivers.py:121-123` 通过 `-idirafter <SDK>/System/Library/Frameworks/Kernel.framework/Versions/A/Headers` 取 HIDDriverKit 头；当前 Linux 工具链的 fakeroot SDK 没有这份 **由 DriverKit `.iig` 生成** 的头文件。没有用空头文件或手写声明绕过。

## 下一步

1. 取得与 24A446/DriverKit SDK 对应的真实 `HIDDriverKit/IOHIDDevice.h`（以及它传递包含的 HIDDriverKit 头），或用框架 `iig` 从 pinned `IOHIDDevice.iig` 生成并核对 SHA；不得伪造声明或放宽 include。
2. 重跑同一 `unixnu kernel` 命令，确认 archive 10 及后续 archive 全部通过，再执行 strict prelink 与 ABI 审计。
3. `*.vroot` hash tables 仍属于 G3 userdata 输入；当前 root policy header 已足够通过 G2-H 的 kernel archive 预检。

G2-H 仍未通过，G2 仍为 PENDING。
