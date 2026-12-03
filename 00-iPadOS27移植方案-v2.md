# TB710FU 移植 iPadOS 27 · 方案 v2（以此为准）

> 本文件取代 `../../02-iPadOS27移植可能性与方案.md` 的执行结论。
> 本轮只做盘点、审视与方案重述；**未修改任何参考仓库源码，未构建、未签名、未刷机、未写设备**。
> 基线：`repo/UniXNU-sheng/`（官方维护设备，SM8550，iPadOS 27 默认 profile）。
> 同型号参考：`repo/tb710fu-macos/`、`repo/UniXNU-tb710fu/`。同 SoC 参考：`repo/UniXNU-zorn/`。
> 唯一产物目录：`repo/UniXNU-tb710fu-iPadOS/`（构建机对应 `/home/jerk/Projects/phoneProjects/TB710FU/repo/UniXNU-tb710fu-iPadOS/`）。

---

## 0. 本轮盘点结果（事实）

| 项 | 结果 |
|---|---|
| `git pull` | 7 个目录中 6 个为 Git 仓库：`UniXNU`、`UniXNU-sheng`、`UniXNU-tb710fu`、`UniXNU-zorn`、`tb710fu-hyperos`、`tb710fu-macos` 全部 `Already up to date`。首次并发更新时 `UniXNU-sheng`、`UniXNU-zorn`、`tb710fu-hyperos` 遇到代理 429，串行重试后成功。`UniXNU-tb710fu-iPadOS/` 为空目录且**不是 Git 仓库**。 |
| 最新提交 | `UniXNU@1377404`（2026-12-02）、`UniXNU-sheng@9a69dc2`（2026-11-29）、`UniXNU-tb710fu@6fac098`（dev，2026-12-03）、`UniXNU-zorn@61dcf02`（2026-12-02）、`tb710fu-hyperos@a81e07d`、`tb710fu-macos@8e7242c`。六个仓库工作区均干净。 |
| 全量清点 | 排除 `.git` 后共 **9,913 个文件**；其中文本类 **8,500 个 / 1,804,518 行**已全量遍历读取；根目录 3 份文档、`unlock/` 13 个文件、`originalFactory/` 175 个文件均已列入清单并读取其文本部分。二进制镜像、IPSW、7z 包按哈希与来源核对，不作文本解析。 |
| 用户更正（2026-12-03） | 用户真机为 **8 GB RAM + 128 GB UFS**，不是参考仓库中的 256 GB 版本。参考仓库的 `userdata` 几何（`5105064..61390842`、234.2 GiB 磁盘、214.71 GiB userdata）来自 256 GB 样本，不能用于本机；必须在 G0 重新读取本机 GPT 后覆盖。 |
| 构建机 | `192.168.5.198`，SSH 可达，用户 `jerk`，Ubuntu 24.04 x86_64，内核 `7.0.0-44-generic`。目标目录 `/home/jerk/Projects/phoneProjects/TB710FU/` 已存在且为空；`/home` 可用 582 GiB。已装 git/python3/clang/lld/dtc/cmake/7z/plutil/xcrun；`/opt/unixnu-linux/bin` 存在上一轮遗留的 brew/llvm/sysctl/sw_vers 垫片，但**默认 PATH 未包含**，本方案不复用任何遗留中间产物。 |
| 免解锁前提 | 沿用 `01-免解锁刷机原理与方案.md` 的已确认结论：ABL 信任 AOSP testkey、EDL 9008 直写、防回滚索引不抬高。该结论不再重新论证。 |
| 原厂兜底 | 沿用 `03-原厂镜像兜底恢复.md`：`originalFactory/` 为最后兜底；`restore` 优先，`restore-stock` 仅为失效后手段。 |

---

## 1. 对旧方案文档的修正（关键差异）

| 旧文档表述 | 核对后的事实 | 对方案的影响 |
|---|---|---|
| `UniXNU-tb710fu` 「硬件启动/UFS/根卷/用户态尚未验收」 | `STATUS.md` 与 `README.md`（dev 工作树）写明：main 线 `1ec0f48` 已完成 Stage 4B v6c **整桌面硬件验收**；dev 线 43 个提交在验触控/背光/无刘海/ufs dpu-scanout。`docs/HARDWARE.md` 是旧快照。 | macOS 硬件地基成立；以 main 的已验事实为准，dev 只取已复核的修复。 |
| sheng iPadOS 27「仅 SpringBoard/backboardd + AppSync」 | `reports/ipados27-touch-frame-gaps.md` 记有 Home Screen 图标完整显示；`reports/ipados27-appsync.md` 记有未签名 App 安装、启动、跨重启保留；但 `porting.toml` 的 `arm64e-os` 分区仍为 `planned`，正常镜像的视觉呈现未作为发布级验收。 | iPadOS 27 可行性判断保持「高」，但表述改为「已有主屏/AppSync 实机证据，尚非发布级桌面验收」。 |
| 「Darwin 26 系统调用」 | 官方 profile 字段是 `darwin = "25.5.0"`；注释说明 24A446 跑在 xnu-12377.121.6 上，由补丁加入 Darwin 26 系统调用。 | 记录精确值：`xnu 12377.121.6 / revision ac9718fb… / darwin 25.5.0`。 |
| zorn「同 SoC 可直接参考构建」 | zorn 的 `ios-26.6.2-23G90/profile.toml` 明确 `[arch] page_size = 16384`；官方 iPadOS 27 是 4 KiB。 | zorn 只作驱动源码参考；页大小、构建参数、启动包格式一律不照抄。 |
| 「`--os 27` 即可切目标」 | iPadOS 与 macOS profile 的 prelink roots、IPSW、ADT 身份、userdata windows、runtime 均不同；macOS 还多 App cryptex 与 SIP 键。 | 必须建立独立 `board.toml` + `os_overrides`，不能只改 `--os`。 |
| 「固件/驱动双 profile 通用」 | 官方 arm64e 文档要求驱动 17/27 通用，但现有 TB710FU 驱动含 macOS 专属 ABI（如 `macos27-services`、`ml_static_mfree_prepare`、`IOAccelerator` 槽位）。 | 逐项按iPadOS ABI重审，禁止整包 force_load。 |

---

## 2. 仓库角色与复用边界

> **用户起点约束（2026-12-03 明确要求，复用边界的最高解释）**：`UniXNU-sheng/` 是 iPadOS 系统但为 SM8550 平台，**只能参考整个软件系统**；`tb710fu-macos/`、`UniXNU-tb710fu/` 是同型号 TB710FU 设备但运行 macOS，**只用于参考硬件驱动**；`UniXNU-zorn/` 是同 SM8650 平台手机、运行 iPadOS，但为 **8 核**。遇到编译失败、ABI 差异、缺符号或缺实现时，必须先在 `repo/` 各参考仓按上述角色定位同类实现，取得 `文件:行号` 或命令输出后再动手；禁止把 macOS 硬件配方直接套到 iPadOS 软件系统，也禁止把 SM8550 平台实现当成 TB710FU 硬件层。详见 `reports/2026-12-03-仓库角色与复用边界再确认.md`。

| 仓库 | 角色 | 直接复用内容 | 不可直接复用 / 需重审 |
|---|---|---|---|
| `UniXNU-sheng` | **基线（官方维护）** | format-2 `board.toml` 结构、`os_profile=ipados-27.0.1-24A446`、`sheng_ipados27_defconfig` 的配置逻辑、`payload.runtime`（ios27/appsync/wallpapers/runtime 服务）、`[os_overrides."ipados-27.0.1-24A446"]`、prelink roots 扩展、`porting.toml` 记录格式、`scripts/package.sh` 固定脚本、iPadOS 27 补丁思路（dyld pager、appsync、startup 修复） | sheng 的 SM8550 SoC 源、J120/J820 硬件值、`ShengUfs`/`ShengHidInput`/`ShengNovatekTouch` 子模块绑定、`sheng-*` 板级补丁名、firmware URL/UUID/内存窗口 |
| `UniXNU-tb710fu` | 同型号 macOS 工程（硬件证据） | board 身份 `SM8650Q-AB` 六核、8 GiB 内存图、`owned_memory_size=0x140000000`、`soc/soc.toml`、TB710FU DTS 来源、`package/Tb710fuA750|Tb710fuInput|Tb710fuAdsp|Tb710fuPower|Tb710fuUsbCdc|Tb710fuSourceStorage`、USB CDC 诊断、`main@1ec0f48` 已验证 bootargs 原则 | 其 `userdata` LBA `5105064..61390842 @4096`（`docs/USERDATA_BUILD.md:45-55` 写明磁盘 234.2 GiB）来自 **256 GB 样本**，用户真机 128 GB 不可复用；macOS 专属 defconfig force_load 清单、`macos27-services`、`apfs-boot-shim`/SIP/text-fixup 相关参数、`fb-half=2`、`aks-sls=3` 需按 iPadOS 语义重定 |
| `tb710fu-macos` | 同型号实机补丁记录 | `patches/touch-input`（GENI SPI + 108 字节 NT36532 报告）、`patches/backlight`（SY7758 I2C）、`patches/usb-c`（UCSI）、`patches/armcpu`（GICv3 LPI）、`patches/adreno-metal`（行对齐）及 `docs/HARDWARE.md` 验收表 | 这些是补丁形式而非完整驱动；仅在对等基线可应用且 `git apply --check` 通过时移植，保留原始 SHA-256 清单 |
| `UniXNU-zorn` | 同 SM8650 平台手机（K80），iPadOS **26.5.2（23F84）** 同平台参考，**8 核** | 「从 sheng 软件栈剥离外设」的同平台参考（`scripts/build-zorn-display.py:2-5`）、A750/GMU、UFS、PMGR、时钟、FT3683/触控、App 登记与 Data 持久化的**源码级思路** | zorn 的 OS 有三条线：`ipados-26.5.2-23F84`（`--os 26` 别名，`UniXNU/profiles/os/ipados-26.5.2-23F84/profile.toml:2,15-21`；`zorn/docs/build-and-debug.md:28`）、`ipados-17.7.11-21H461`（`board.toml:19` 历史默认，`build-zorn-display.py:2` 针对它）、`ios-26.6.2-23G90`（当前活跃主线，`README.md:5`）；8 核常量（`porting.toml:76`、`GenericARMPE.cpp:273`）与 16 KiB 页、HFSX Data、`unixnu64` 分区不照抄；TB710FU 六核，核数按本板重算 |
| `tb710fu-hyperos` + `unlock/` + `originalFactory/` | 刷入与回滚通道 | `tools/tb710fu.py` 的 `doctor/check/backup/flash/restore/restore-stock`、testkey 与 avbtool、firehose、495 免解锁补充包、原厂 495 兜底包 | 该工具面向 HyperOS 的 `super` 内容；iPadOS 只复用其 AVB 校验/签名/EDL 写入/读回/红线约束，系统镜像内容须由 UniXNU 产物替换 |

---

## 3. 锁定的技术基线（精确到值）

| 项 | 取值 | 来源 / 说明 |
|---|---|---|
| 目标 OS | `ipados-27.0.1-24A446`（arm64e） | `UniXNU/profiles/os/ipados-27.0.1-24A446/profile.toml` |
| XNU | `12377.121.6`，revision `ac9718fb1af618d5ce8678d0dc6e8a58f252216f`，`darwin=25.5.0` | 官方 profile；Apple 原版 kernelcache SHA `38e6d9fa…` 仅作预链接输入 |
| IPSW | `iPad17,1/2/3/4_27.0.1_24A446_Restore.ipsw`，product `iPad17,3`，`device_class=j820ap`，`chip_id=33090 (0x8142)`，`board_id=12` | 官方 profile；新板 ADT 身份沿用该组值 |
| 页大小 | **4 KiB** | 官方 arm64e 要求 4 KiB 一级翻译；TB710FU macOS 已用 4 KiB；zorn 16 KiB 不采用 |
| PAC | 每核需验证 `FEAT_PAuth`（APA/API + GPA/GPI 或 APA3/GPA3）、EL1 五组 key 寄存器可写、`PACIA/AUTIA` 不 trap | 官方 arm64e 文档；TB710FU 仅 EL0 字符串观察到 `paca/pacg`，逐核 EL1 未验，列为 G0 门槛 |
| SoC | `SM8650Q-AB` 六核（1×X4 + 3×A720 + 2×A520），`soc_source=sm8650`（本地源） | `UniXNU-tb710fu/board.toml`；官方框架 `devices.toml` 未列 sm8650，故保留本地 soc 源 |
| GPU | Adreno 750v2，`A750`，DCVS 至 903 MHz | `UniXNU-tb710fu/README.md` / `STATUS.md`（main 已验） |
| 显示 | NT36532，3200×2000，8-bit BGRA，`fb-gamma=2`，`vsync=60`，双 SY7758 背光 `i2c6/i2c2 @0x2e` | macOS 硬件验收；iPadOS 27 需按 `IOCoreSurfaceRoot` 命名与 signed nits 接口重接 |
| 触控 | NT36532 over QUP1 SE4 SPI (`spi@a90000`)，108 字节报告；QUP1 clock vote `0x152008` + CBCR 轮询 | `tb710fu-macos/patches/touch-input` 与 `UniXNU-tb710fu/README.md` |
| 存储 | UFS `ufshc@1d84000`，LBA 4096；**用户真机 128 GB，userdata 几何必须重新实测**。参考仓库 `5105064..61390842`（214.71 GiB）属 256 GB 样本，禁止直接写入新 `board.toml` | `UniXNU-tb710fu/board.toml:88-91`、`docs/USERDATA_BUILD.md:45-55`；用户 2026-12-03 更正 |
| 内存窗口 | `owned_memory_size=0x140000000`（5 GiB 连续高段 `0x8C0000000+0x140000000`），`owned_memory_excluded_ranges=64` | 实测内存图；iPadOS 启动失败时再按 DarwinBoot 日志调整，不直接抄 sheng 的 `0x130000000` |
| 关键内核参数原则 | `-v serial=3 debug=0x14e kt_fixed_zones=120 -no_slto_panic native-source-storage=1 native-ufs-root=1 tb710fu-root-partition=unixnu smp=1 armcpu-spi-ipi=1 armcpu-self-ipi=1 data-persist=2 aks=1 touch=4 touch-hid=1 buttons=1 backlight=1 cpufreq=4 gpu-power=9 gpu-metal=1 gpu-addon=1 vsync=60 fb-gamma=2 appsync=1 aks-sls=3 lite=1` | 合并 sheng iPadOS27 主线参数与 TB710FU 已验硬件参数；`aks-sls=3` 是 iPadOS 专用「无密码」语义，macOS 上会破坏认证，故仅在 iPadOS 侧启用 |
| 明确禁用 | `text-fixup0` 到 `dyld_shared_cache_arm64e.03+0x5de1134`；macOS 的 `apfs-boot-shim=1`、`fb-half=2`、`gpu-bundle-system=1`、`ethernet=1` | 4 KiB vs 16 KiB `decmpfs` 会触发 `error 94`/SIGBUS；其余为 macOS 语义 |
| AVB | 样本值：`boot` rollback location 3 / index `1736035200`，`vbmeta_system` index `1783209600`；其它样本出现 `1780617600`、`1788566400`。**一律以 G0 `check` 实读覆盖，且不得抬高** | `01-免解锁…md:39-42`、`tb710fu-hyperos/docs/boot-chain.md:47-52`、`UniXNU/docs/devices/tb710fu.md:472` |
| 写入红线 | 永不写 `persist/modemst1/2/fsg/fsc/devinfo/frp/keystore/ssd/secdata/uefivarstore/cdt/ddr/proinfo/lenovolock` | `01` / `03` 文档 |

---

## 4. 新仓库与目标目录

`repo/UniXNU-tb710fu-iPadOS/` 已建立执行契约文件，但尚未 Git 化。初始化方式：

1. 先在本目录执行 `git init` 并提交契约基线；再将 `repo/UniXNU-sheng`（`9a69dc2`）的工作树（排除 `.git`）复制到本目录，或用临时 clone 后合并。禁止对已非空的本目录直接 `git clone`。来源 commit 写入 `porting.toml` 与基线提交信息；新仓库 `origin` 地址确定后再设置。
2. `board.toml` 中 `[package] unixnu = "../UniXNU"` 保持不变，与同级框架目录对应。
3. 用 `UniXNU-tb710fu` 的 `soc/`、`package/`、`configs/`、`patches/`、`scripts/`、`firmware/overlay` 作为 TB710FU 硬件层输入；sheng 的 `board.toml`/`porting.toml`/`messages` 结构作为组织模板。
4. 所有构建输出只写 `out/tb710fu/ipados-27.0.1-24A446/<config>/`；本机与构建机目录结构完全一致。

---

## 5. 已锁定决策（默认值）

| 编号 | 决策点 | 锁定值 | 理由 |
|---|---|---|---|
| D1 | 目标 profile | `ipados-27.0.1-24A446`，不走 iPadOS 17/26 过渡 | arm64e 是本机器已验证路径；iPadOS 17 的 arm64 prelink 成果不可迁移 |
| D2 | 新设备名 | `tb710fu`（输出路径 `out/tb710fu/ipados-27.0.1-24A446/...`） | 与同型号仓库保持一致；用目录/profile 区分系统 |
| D3 | 基线复刻方式 | 本目录先 `git init` 提交契约基线，再复制 sheng 工作树（排除 `.git`）并逐项替换硬件层 | 保留官方 format-2 与 iPadOS 27 配置全貌，且可对非空目录真实落地 |
| D4 | SoC 源 | 本地 `soc/`（`sm8650`，minimal identity）+ zorn 源码作参考 | 官方框架 devices.toml 未列 sm8650；避免引入未审的第三方 common 分支 |
| D5 | ADT 身份 | `model=iPad17,3`、`target-type=J820`、`compatible=J820AP`、`chip_id=8142`、`board_id=12` | 与官方 24A446 profile 一致；TB710FU 硬件身份留在 DTS/ADT 硬件节点 |
| D6 | 内存窗口 | 先按 `0x140000000`，失败时按 DarwinBoot 日志修正 | 实测连续高段；sheng 的 4.75 GiB 值属另一台设备 |
| D7 | Data 种子 | 首次构建用 `scripts/package.sh --os 27 --init-data` 生成；SHA-256 与 UUID 写入仓库记录，后续一律 `--data-ramdisk` 复用 | 官方 packaging 文档硬性要求；重新生成会丢失既有安装 |
| D8 | `data_gib` | 该型号有 8+128/8+256/12+256 三种 SKU；采用**固定起点 5,105,064 + 保守窗口**，如 64 GiB Data。验收式：`data_gib × 2^30 + OS/SystemOS 镜像尺寸 + 1 GiB 日志区 ≤ 实际 userdata 字节数`。精确 GPT 读数用于核对与扩容，不是 G1 前置条件 | sheng 的 215 GiB 与参考仓 214.71 GiB 均属 256 GB 样本，不能整段照抄；保守窗口必须覆盖最小 SKU |
| D9 | 驱动移植顺序 | 先 UFS/root → 显示/GPU → HID/触控 → USB CDC → 电池/背光 → Wi-Fi/BT/音频/相机 | 与官方 bring-up 7 阶段一致 |
| D10 | 触控目标 | iPadOS 侧先做 Digitizer + Desktop Absolute Pointer 等价路径，再验多点与 Apple Pencil 协议 | macOS 仅单指已验；iPadOS 需要完整 HID 语义 |
| D11 | App 运行 | 复用 sheng AppSync 机制（`appsync=1`）；`fairplayd.A2` 与 `adid` 保持禁用，FairPlay/加密 App 不在目标内 | sheng 已实机验证未签名 App 安装/启动/保留；`porting.toml:759` 记录两者同时启用会让 SpringBoard 起不来 |
| D12 | 刷机通道 | EDL 9008 + testkey 重签 + 当前槽写入；官方 495 原厂 BL 时第一阶段换 CN 279 的 abl | 免解锁前提已确认；不改变 ABL 策略 |
| D13 | 设备写入授权 | 每轮写盘前先 `backup` + `flash --dry-run`；唯一数据分区永不写 | 01/03 文档红线 |
| D14 | 构建执行位置 | 192.168.5.198 的 `/home/jerk/Projects/phoneProjects/TB710FU/`；本机只做源码阅读与审核。所有 `tb710fu.py` 调用经 `scripts/tb.sh`，其 `TB_WORK` 指向本目录 `work/` | 用户指定；构建机当前为空，避免混入上一轮中间产物 |

---

## 6. 分阶段实施（每阶段有独立门）

### G0 · 前置核验（主机 + 设备只读）

- 在构建机建立干净目录，同步 `UniXNU`、`UniXNU-sheng`、`UniXNU-tb710fu-iPadOS` 及三个参考仓；记录各仓 commit。
- 按官方 arm64e 文档逐核记录 PAC 检查； TB710FU 是六核，不可只测启动核。
- 用 `scripts/tb.sh check`（9008 只读）确认当前 abl 类型、回滚索引、活动槽与设备档案；包装器强制 `TB_WORK=<本目录>/work`，写入 `work/device/latest.json`。禁止直接调用 `tb710fu.py`。
- `tb710fu.py backup` 做完整只读备份，并把备份另存一份到不同盘。
- **针对 128 GB 真机重新读取 GPT**：在 TWRP/9008 只读环境取 `sgdisk --print` 或等价分区表，记录 LUN0 总扇区、`userdata` 起止 LBA、分区数、活动槽；用本机结果覆盖参考仓的 `5105064..61390842`，不要沿用 256 GB 样本。
- 离线解析 `vendor_boot_a/b.img` 的 DTB/DTBO，选定与当前活动槽一致的输入；不假设 A/B 相同。
- 门槛：PAC 六核全通过；备份有 sha256 与芯片序列号；本机 GPT 实测值已记录并覆盖参考值；未做任何写操作。

### G1 · 新仓库骨架与静态配置

- 先 `git init` 本目录并提交契约基线，再复制 sheng 工作树（排除 `.git`）；把 `board.toml` 改为 TB710FU 硬件 + iPadOS 27 profile，新增 `configs/tb710fu_ipados27_defconfig`。ADT 差异清单必须含 `artwork-display-gamut=sRGB`、`ideal-screen-colorspace=sRGB`、`partially-occluded-display=0`、`kernel-ctrr-to-be-enabled=0`、`vmm-present=1`、`kern.maxvnodes=82944`。
- 建立 `patches/xnu-12377/series`：arch → soc → os → device 四层；从 TB710FU 现有 15 个 core patch 中筛出硬件通用项，移除 macOS 专属项；从 sheng series 中移植 iPadOS 27 必需项（dyld pager、appsync、startup 修复）并按本板重写板级钩子。
- 加入 `scripts/package.sh`（与官方模板逐字一致）、`porting.toml`、`docs/`；把 sheng 的 `payload.runtime` 改为 `target=ios27 / build=24A446 / appsync=true / wallpapers=ipados27`。
- 门槛：`scripts/package.sh --check --os 27` 通过；`./unixnu status --json` 输出的 profile、补丁顺序、组件集与预期完全一致。

### G2 · 内核与预链接（构建机）

- **编译时机**：G2 的设备无关编译（kernel native build、strict prelink、ABI 审计）可在 G0 设备侧完成前启动；这些步骤只依赖源码、defconfig、补丁、SDK 与 Linux 工具链。G0-D 只阻塞 AVB 最终签名、`flash --dry-run`、分区写入与真机验收。G2-H 子检查通过不等于 G2 阶段 PASS；依据见 `reports/2026-12-03-G2设备无关编译拆分复核.md`。
- 依次构建：`build-corecrypto-14.py` ×2、`ArmDTPlatform`、`ArmCpu`、TB710FU 硬件 archives（`cdc-log`、`source-storage`、`gop-display`、`a750`、`power`、`adsp`、`input`、`wifi`、`bt`）、sheng 风格的 iOS27 runtime 工具、`build-fileset-release-reference.py --lto`。
- 严格预链接到 24A446 kernelcache，`regression_policy` 按 profile 执行；不靠修改 policy 放行缺口。`AppleM2ScalerCSCDriver` 的 `0xfffffe000ad94128` stub 是 native 内核空间里 legacy-display 绑定（IOMobileFramebufferLegacy）缺失侧，官方 vermeer 路线为在 `[os_overrides]` 挂起 policy（stub 保留在 kernel.macho.json 可见），见 `reports/2026-12-03-0xad94128符号确定与vermeer挂起路线.md`。
- 门槛：`kernel.macho` 产出、manifest 匹配、prelink regression 全绿；记录 native run id、prelink run id、SHA-256。

### G3 · 运行时、Data 与 payload

- G3-H 候选 payload/trust cache 可在 G0-D 前构建；最终 Data seed 必须服从 `data_gib×2^30 + OS/SystemOS 镜像 + 1 GiB 日志区 ≤ 实际 userdata 字节数`，GPT 实测用于核对与扩容。
- 首次执行 `--init-data` 生成 APFS Data 种子，锁定 UUID/SHA；之后只用 `--data-ramdisk` 复用。
- 构建 payload/FAT：`size_mib` 按 24A446 kernel/Data/trust addon 实际体积计算，**硬上限 96 MiB，起点 86 MiB**；sheng 的 176 MiB 明确不可用于本板。
- 用 24A446 的 StaticTrustCache / Cryptex1,SystemTrustCache 与 AppSync owner trust bundle 组装。
- 门槛：`payload.img` 中 kernel、ADT sidecar、trust cache、Data seed 齐全；`root_match_volume_uuid` 与 defconfig 一致。

### G4 · 固件、boot/vendor_boot 与签名（不写设备）

- 用 TB710FU 固件覆盖层构建 UEFI FD（保留 `USE_CUSTOM_DISPLAY_DRIVER=0`、`TB710FU_VENDOR_HW=0` 的已验策略；如需 vendor DXE 再分批加）。
- `./unixnu bootimg` + `./unixnu vendor_boot --stock <本机活动槽 vendor_boot> --ramdisk payload.img --ramdisk-addr 0x2400000`；保留原厂 DTB/bootconfig/头部参数。
- 用 `tb710fu-hyperos/tools/avb/avbtool.py` + `testkey_rsa4096` 重签 boot/vbmeta，按 G0 实读档案保留 rollback index；生成 `scripts/tb.sh flash --dry-run` 可读的 manifest。
- 门槛：`scripts/tb.sh flash --dry-run` 全绿；AVB 校验通过；写入目标仅限当前槽 `boot/init_boot/dtbo/vendor_boot/vbmeta(/abl)`，无唯一数据分区。

### G5 · 设备写入与阶段 1–6 bring-up

- 只有在 G0 备份完成、G4 dry-run 通过后，才执行 9008 写入；先写启动链，再按设备反馈决定后续。
- 按官方顺序验：UEFI → UniXNU 菜单 → payload → DarwinBoot → XNU entry → UFS/root → launchd。
- 每步保留串口/帧缓冲回读、镜像 SHA、命令与时间戳；失败即停在最后一份通过证据，不改多个变量。
- 门槛：阶段 6 通过（root 挂载 + `launchd` 启动 + Data 可写可保留）。

### G6 · iPadOS 用户态验收

- 依次验：SpringBoard/backboardd → 锁屏/Home Screen → AppSync 安装与跨重启 → 多点触控/手势 → GPU 合成 → Wi-Fi/BT/USB/音频/相机/电池。
- 固定 `boot-progress=2` 与诊断参数记录停点；视觉结果必须同轮同时有实屏照片与串口记录。
- 门槛：连续冷启动 ≥5 次进主屏；无面板回归；至少一款未签名 App 可安装、启动、跨重启保留。

### G7 · 回归与交付

- 代码、配置、补丁、产物清单落库；`porting.toml` 按官方 schema 更新每个 area 的 findings/evidence/completion。
- 构建机产物同步回 `repo/UniXNU-tb710fu-iPadOS/out/`，按 SHA-256 与 manifest 逐一核对；中间产物删除，仅保留可复核证据。
- 回退演练：`restore --dry-run` 必须通过；`restore-stock` 仅在 `restore` 失效时使用。

---

## 7. 风险与停止条件

| 风险 | 停止条件 | 处置 |
|---|---|---|
| PAC 非全核可用 | 任一核写 key 或 PACIA/AUTIA trap | 停止 iPadOS 27，回到方案评审；不降级到 iPadOS 17（arm64 路径不可复用） |
| 4 KiB / fileset 预链接回归 | 新增 unresolved branch 超出 profile 策略 | 停止打包；按 sheng 的 `vmwait-dyld-pager-source-release` 与 startup 修复逐项定位 |
| 4 KiB vs decmpfs | 出现 `apfs_pagein error 94` / SIGBUS | 确认未启用 `text-fixup0`；不要靠重启绕开 |
| 根卷 UUID/Data 不匹配 | `root_match_volume_uuid` 与 seed 不符 | 停止启动；重新绑定 defconfig 与 seed，禁止重建覆盖旧 Data |
| AVB/回滚索引 | 设备索引高于镜像索引，或 readback 不一致 | 立即停在 9008，不复位、不重试写入；保存日志 |
| 背光/显示回归 | 黑屏、紫纹、Dock 丢失 | 回退到上一份通过候选；只改一个参数再测 |
| AppSync / SEP 功能 | FairPlay、Face/Touch ID、Apple Pay、iCloud 钥匙串、Apple Intelligence 不可用 | 属预期硬限制，不作为本移植的验收项 |

---

## 8. 本轮不做什么

- 不修改 `UniXNU-sheng`、`UniXNU-tb710fu`、`UniXNU-zorn`、`tb710fu-macos`、`tb710fu-hyperos`、`UniXNU` 任何一个参考仓库。
- 不在本机或构建机开始 G1 之后的任何实现动作；本文件是后续实施的唯一依据。
- 不生成可刷写镜像、不签名、不连设备写分区、不运行 `restore-stock`。

---

## 参考

- `01-免解锁刷机原理与方案.md`、`03-原厂镜像兜底恢复.md`、`02-iPadOS27移植可能性与方案.md`（仅作历史对照）
- `repo/UniXNU/docs/porting/{arm64e,bring-up,packaging,records}.md`
- `repo/UniXNU-sheng/{board.toml,porting.toml,configs/sheng_ipados27_defconfig,reports/ipados27-*}`
- `repo/UniXNU-tb710fu/{README.md,STATUS.md,board.toml,configs/tb710fu_macos_defconfig,docs/HARDWARE.md}`
- `repo/tb710fu-macos/docs/{PROGRESS.md,HARDWARE.md,SOURCES.md}`、`repo/UniXNU-zorn/docs/ios26-mainline.md`
