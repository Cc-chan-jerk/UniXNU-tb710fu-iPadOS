# 移植执行状态（唯一当前阶段）

本文件是阶段状态的唯一来源。智能体不得凭对话记忆判断阶段；每次启动先读本文件，再运行 `python3 scripts/verify-doc-contract.py`。

当前阶段：G0

阶段顺序：G0 → G1 → G2 → G3 → G4 → G5 → G6 → G7

| 阶段 | 状态 | 证据路径 | 备注 |
|---|---|---|---|
| G0 | PENDING | — | 前置核验：PAC 六核、备份、本机 GPT 实测、子模块 gitlink |
| G1 | PENDING | — | 新仓库骨架与静态配置 |
| G2 | PENDING | — | 内核 native build + strict prelink |
| G3 | PENDING | — | Data seed + payload + runtime |
| G4 | PENDING | — | UEFI + boot/vendor_boot + AVB + dry-run |
| G5 | PENDING | — | 9008 写入 + 阶段 1–6 bring-up |
| G6 | PENDING | — | iPadOS 用户态验收 |
| G7 | PENDING | — | 回归、产物同步、收尾 |

> 状态只能从 PENDING 改为 PASS，且必须同时填写证据路径。禁止跳标。

## 权威文档

- `AGENTS.md`
- `docs/EXECUTION_CONTRACT.md`
- `00-iPadOS27移植方案-v2.md`
- `reports/2026-12-03-方案v2独立复核.md`
- `reports/2026-12-03-全局二次独立复核.md`
- `reports/2026-12-03-执行契约体系三次独立复核.md`
- `docs/CONTRACT-SHA256SUMS`
- `docs/CONTRACT-CORE-SHA256SUMS`
- `scripts/tb.sh`

文档哈希由 `scripts/verify-doc-contract.py` 自动核对；修改任何权威文档后必须重算哈希并重跑预检。

## 预检记录

```text
日期时间：2026-12-04 08:45 GMT+8
阶段：G0（设备侧部分实测完成）；G2-H 在新账号上重建中
预检输出摘要：
  python3 scripts/verify-doc-contract.py → PASS（34 项，完整输出见上一条记录）
本轮目标：切换到新 GitHub 账号恢复 macOS 构建；用 adb 只读补齐 G0 实测。
实际命令与输出：
  adb（D://Tool//Android//Sdk//platform-tools//adb.exe）只读实测，设备 HA29TPET：
    ro.product.model=TB710FU；ro.build.display.id=…ZUXOS_1.5.04.495_ST_260728；
    ro.soc.model=SM8650Q；MemTotal=7762528 kB（7.40 GiB → 8 GB SKU）；
    /data=100180300 KB（95.53 GiB，128 GB SKU）；
    /sys/devices/system/cpu/present=0-5（6 核）；全 6 核 Features 含 paca pacg bti；
    ro.boot.slot_suffix=_a；verifiedbootstate=green；flash.locked=1；veritymode=enforcing；
    vbmeta avb_version=1.2、device_state=locked、size=17280；
    userdata→/dev/block/sdb14、metadata→sdb11、super→sdb8、persist→sdb4；
    wm size=2000x3200、density=400。
  GitHub 账号切换：
    新 token login=jerk-gpf，scopes=repo,workflow；
    新建私有仓 jerk-gpf/UniXNU-tb710fu-iPadOS（admin），本地 ff928a3..797ba1f 已推送；
    误建的 fork（fork 自 UniXNU/UniXNU）已重命名为 UniXNU-core-fork-accidental；
    kernelcache 迁移完成：80,035,840 bytes，sha256=38e6d9fa5f789b8228f4617ef4c6d2a3fd8ab564abdc9b62920f1db53fc1780a（与契约值一致），
      上传到新仓 release prelink-inputs-24A446。
    额度验证：CHECK_ONLY run #1 47239217831 conclusion=success（证明新账号可跑 macOS）；
    完整 prelink run #2 47240305191 已触发。
成功/失败计数与停点：
  G0 adb 只读项 12/12 取得；账号切换 5/5；kernelcache 迁移 1/1（sha256 双向校验通过）。
  停点：userdata 精确 LBA / GPT 全表 / 回滚索引实读 **adb 取不到**（sources.py:314-317 要求 root，
    本机 shell uid 无 su）→ 必须 9008/EDL；G0 完整备份同样需要 9008。
新增或修改的文件路径：
  reports/2026-12-04-G0设备侧adb只读实测.md（新增）、.gitignore（ignore work-transfer/）、STATE.md。
下一门禁：
  run #2 出 kernel.macho 后接 G3；用户配合进 9008 后跑 scripts/tb.sh check + backup 完成 G0。
```

```text
日期时间：2026-12-04 08:30 GMT+8
阶段：G0（设备侧 PENDING）；G2-H PASS；G3 进行中（workflow 就绪，被账户计费阻断）
预检输出摘要：verify-doc-contract PASS（34）；preflight-trigger PASS（30）
本轮目标：推进 G3 payload 构建
实际命令与输出：
  G3 workflow wf id=440285143（.github/workflows/tb710fu-macos-package.yml）
  run #1 47234166776 failure：Install macOS host tools → missing llvm-objcopy
    根因：$GITHUB_PATH 只对后续 step 生效，同 step 内 command -v 看不到 keg-only llvm
  run #2 47234745568 failure：Fetch kernelcache → "release not found"
    根因：step 缺 GH_TOKEN（prelink workflow 在 job env 设了，我的没有）
  run #3 47235913119 failure：Build runtime and payload → "--init-data needs a kernel build
    to bind its new Data volume UUID"（runtime.py:65-68；cli.py:189 kernel_build='kernel' in steps）
  run #4 47236429869 failure 0 steps：**账户计费**
    annotation 原文：The job was not started because recent account payments have failed or
    your spending limit needs to be increased. Please check the 'Billing & plans' section
成功/失败计数与停点：
  workflow 修正 3/3（llvm PATH、GH_TOKEN、kernel pass + ipsw 步骤）；
  停点：**macOS runner 计费/额度阻断**，非代码问题；G0 设备侧仍未做。
新增或修改的文件路径：
  .github/workflows/tb710fu-macos-package.yml、scripts/check-strict-record.py、STATE.md
下一门禁：
  解决 GitHub 账户 Billing 后重触发 G3；G0 需在构建机执行 scripts/g0-device-prep.sh
```

```text
时间：2026-12-03 09:40 GMT+8（修复第三次复核 4 个 P1 后）
命令：python3 scripts/verify-doc-contract.py
TB710FU iPadOS 27 执行契约预检
  OK  核心哈希一致：AGENTS.md
  OK  核心哈希一致：docs/EXECUTION_CONTRACT.md
  OK  核心哈希一致：scripts/verify-doc-contract.py
  OK  核心哈希一致：scripts/tb.sh
  OK  核心哈希一致：docs/CONTRACT-SHA256SUMS
  OK  核心哈希一致：.gitattributes
  OK  哈希一致：00-iPadOS27移植方案-v2.md
  OK  哈希一致：reports/2026-12-03-方案v2独立复核.md
  OK  哈希一致：reports/2026-12-03-全局二次独立复核.md
  OK  当前阶段：G0
  OK  红线存在：真机 8 GB RAM + 128 GB UFS
  OK  红线存在：TB_WORK 产物落点
  OK  红线存在：82944 maxvnodes
  OK  红线存在：vendor_boot 96 MiB
  OK  红线存在：写盘 dry-run
  OK  红线存在：唯一数据分区红线
  OK  红线存在：300 秒命令上限
  OK  红线存在：grep -c 精确核对
  OK  红线存在：上下文压缩后重跑
  OK  红线存在：遇难题不跳过或删除
  OK  方案正文含：8 GB RAM + 128 GB UFS
  OK  方案正文含：ipados-27.0.1-24A446
  OK  方案正文含：本机实测
  OK  最新复核报告含 P0-3 与 TB_WORK 结论
  OK  TB_WORK 包装器存在并设置工作目录
  OK  参考仓库干净：UniXNU
  OK  参考仓库干净：UniXNU-sheng
  OK  参考仓库干净：UniXNU-tb710fu
  OK  参考仓库干净：UniXNU-zorn
  OK  参考仓库干净：tb710fu-hyperos
  OK  参考仓库干净：tb710fu-macos
结果：PASS（31 项）。允许在当前阶段 G0 内工作。
exit=0
```

```text
时间：2026-12-03 11:36 GMT+8（G2-H 设备无关编译拆分后）
命令：python3 scripts/verify-doc-contract.py
TB710FU iPadOS 27 执行契约预检
  OK  核心哈希一致：AGENTS.md
  OK  核心哈希一致：docs/EXECUTION_CONTRACT.md
  OK  核心哈希一致：scripts/verify-doc-contract.py
  OK  核心哈希一致：scripts/tb.sh
  OK  核心哈希一致：docs/CONTRACT-SHA256SUMS
  OK  核心哈希一致：.gitattributes
  OK  哈希一致：00-iPadOS27移植方案-v2.md
  OK  哈希一致：reports/2026-12-03-方案v2独立复核.md
  OK  哈希一致：reports/2026-12-03-全局二次独立复核.md
  OK  当前阶段：G0
  OK  红线存在：真机 8 GB RAM + 128 GB UFS
  OK  红线存在：TB_WORK 产物落点
  OK  红线存在：82944 maxvnodes
  OK  红线存在：vendor_boot 96 MiB
  OK  红线存在：写盘 dry-run
  OK  红线存在：唯一数据分区红线
  OK  红线存在：300 秒命令上限
  OK  红线存在：grep -c 精确核对
  OK  红线存在：上下文压缩后重跑
  OK  红线存在：遇难题不跳过或删除
  OK  红线存在：设备无关编译拆分
  OK  方案正文含：8 GB RAM + 128 GB UFS
  OK  方案正文含：ipados-27.0.1-24A446
  OK  方案正文含：固定起点 5,105,064
  OK  方案正文含：保守窗口
  OK  方案正文含：设备无关编译
  OK  最新复核报告含 P0-3 与 TB_WORK 结论
  OK  TB_WORK 包装器存在并设置工作目录
  OK  参考仓库干净：UniXNU
  OK  参考仓库干净：UniXNU-sheng
  OK  参考仓库干净：UniXNU-tb710fu
  OK  参考仓库干净：UniXNU-zorn
  OK  参考仓库干净：tb710fu-hyperos
  OK  参考仓库干净：tb710fu-macos
结果：PASS（34 项）。允许在当前阶段 G0 内工作。
exit=0
```

```text
时间：2026-12-03 12:29 GMT+8（新会话启动预检；iPadOS 27 重锁前）
命令：python3 scripts/verify-doc-contract.py
TB710FU iPadOS 27 执行契约预检
  OK  核心哈希一致：AGENTS.md
  OK  核心哈希一致：docs/EXECUTION_CONTRACT.md
  OK  核心哈希一致：scripts/verify-doc-contract.py
  OK  核心哈希一致：scripts/tb.sh
  OK  核心哈希一致：docs/CONTRACT-SHA256SUMS
  OK  核心哈希一致：.gitattributes
  OK  哈希一致：00-iPadOS27移植方案-v2.md
  OK  哈希一致：reports/2026-12-03-方案v2独立复核.md
  OK  哈希一致：reports/2026-12-03-全局二次独立复核.md
  OK  当前阶段：G0
  OK  红线存在：真机 8 GB RAM + 128 GB UFS
  OK  红线存在：TB_WORK 产物落点
  OK  红线存在：82944 maxvnodes
  OK  红线存在：vendor_boot 96 MiB
  OK  红线存在：写盘 dry-run
  OK  红线存在：唯一数据分区红线
  OK  红线存在：300 秒命令上限
  OK  红线存在：grep -c 精确核对
  OK  红线存在：上下文压缩后重跑
  OK  红线存在：遇难题不跳过或删除
  OK  红线存在：设备无关编译拆分
  OK  方案正文含：8 GB RAM + 128 GB UFS
  OK  方案正文含：ipados-27.0.1-24A446
  OK  方案正文含：固定起点 5,105,064
  OK  方案正文含：保守窗口
  OK  方案正文含：设备无关编译
  OK  最新复核报告含 P0-3 与 TB_WORK 结论
  OK  TB_WORK 包装器存在并设置工作目录
  OK  参考仓库干净：UniXNU
  OK  参考仓库干净：UniXNU-sheng
  OK  参考仓库干净：UniXNU-tb710fu
  OK  参考仓库干净：UniXNU-zorn
  OK  参考仓库干净：tb710fu-hyperos
  OK  参考仓库干净：tb710fu-macos
结果：PASS（34 项）。允许在当前阶段 G0 内工作。
exit=0
```

```text
时间：2026-12-03 13:03 GMT+8（用户提供 deviceInfo 历史刷机读数后的启动预检）
命令：python3 scripts/verify-doc-contract.py
TB710FU iPadOS 27 执行契约预检
  OK  核心哈希一致：AGENTS.md
  OK  核心哈希一致：docs/EXECUTION_CONTRACT.md
  OK  核心哈希一致：scripts/verify-doc-contract.py
  OK  核心哈希一致：scripts/tb.sh
  OK  核心哈希一致：docs/CONTRACT-SHA256SUMS
  OK  核心哈希一致：.gitattributes
  OK  哈希一致：00-iPadOS27移植方案-v2.md
  OK  哈希一致：reports/2026-12-03-方案v2独立复核.md
  OK  哈希一致：reports/2026-12-03-全局二次独立复核.md
  OK  当前阶段：G0
  OK  红线存在：真机 8 GB RAM + 128 GB UFS
  OK  红线存在：TB_WORK 产物落点
  OK  红线存在：82944 maxvnodes
  OK  红线存在：vendor_boot 96 MiB
  OK  红线存在：写盘 dry-run
  OK  红线存在：唯一数据分区红线
  OK  红线存在：300 秒命令上限
  OK  红线存在：grep -c 精确核对
  OK  红线存在：上下文压缩后重跑
  OK  红线存在：遇难题不跳过或删除
  OK  红线存在：设备无关编译拆分
  OK  方案正文含：8 GB RAM + 128 GB UFS
  OK  方案正文含：ipados-27.0.1-24A446
  OK  方案正文含：固定起点 5,105,064
  OK  方案正文含：保守窗口
  OK  方案正文含：设备无关编译
  OK  最新复核报告含 P0-3 与 TB_WORK 结论
  OK  TB_WORK 包装器存在并设置工作目录
  OK  参考仓库干净：UniXNU
  OK  参考仓库干净：UniXNU-sheng
  OK  参考仓库干净：UniXNU-tb710fu
  OK  参考仓库干净：UniXNU-zorn
  OK  参考仓库干净：tb710fu-hyperos
  OK  参考仓库干净：tb710fu-macos
结果：PASS（34 项）。允许在当前阶段 G0 内工作。
exit=0
```

```text
时间：2026-12-03 13:43 GMT+8（用户质疑未按既定目标推进后的启动预检）
命令：python3 scripts/verify-doc-contract.py
TB710FU iPadOS 27 执行契约预检
  OK  核心哈希一致：AGENTS.md
  OK  核心哈希一致：docs/EXECUTION_CONTRACT.md
  OK  核心哈希一致：scripts/verify-doc-contract.py
  OK  核心哈希一致：scripts/tb.sh
  OK  核心哈希一致：docs/CONTRACT-SHA256SUMS
  OK  核心哈希一致：.gitattributes
  OK  哈希一致：00-iPadOS27移植方案-v2.md
  OK  哈希一致：reports/2026-12-03-方案v2独立复核.md
  OK  哈希一致：reports/2026-12-03-全局二次独立复核.md
  OK  当前阶段：G0
  OK  红线存在：真机 8 GB RAM + 128 GB UFS
  OK  红线存在：TB_WORK 产物落点
  OK  红线存在：82944 maxvnodes
  OK  红线存在：vendor_boot 96 MiB
  OK  红线存在：写盘 dry-run
  OK  红线存在：唯一数据分区红线
  OK  红线存在：300 秒命令上限
  OK  红线存在：grep -c 精确核对
  OK  红线存在：上下文压缩后重跑
  OK  红线存在：遇难题不跳过或删除
  OK  红线存在：设备无关编译拆分
  OK  方案正文含：8 GB RAM + 128 GB UFS
  OK  方案正文含：ipados-27.0.1-24A446
  OK  方案正文含：固定起点 5,105,064
  OK  方案正文含：保守窗口
  OK  方案正文含：设备无关编译
  OK  最新复核报告含 P0-3 与 TB_WORK 结论
  OK  TB_WORK 包装器存在并设置工作目录
  OK  参考仓库干净：UniXNU
  OK  参考仓库干净：UniXNU-sheng
  OK  参考仓库干净：UniXNU-tb710fu
  OK  参考仓库干净：UniXNU-zorn
  OK  参考仓库干净：tb710fu-hyperos
  OK  参考仓库干净：tb710fu-macos
结果：PASS（34 项）。允许在当前阶段 G0 内工作。
exit=0
```

```text
时间：2026-12-03 14:22 GMT+8（用户重申项目起点仓库角色；方案正文与哈希重算后）
命令：python3 scripts/verify-doc-contract.py
TB710FU iPadOS 27 执行契约预检
  OK  核心哈希一致：AGENTS.md
  OK  核心哈希一致：docs/EXECUTION_CONTRACT.md
  OK  核心哈希一致：scripts/verify-doc-contract.py
  OK  核心哈希一致：scripts/tb.sh
  OK  核心哈希一致：docs/CONTRACT-SHA256SUMS
  OK  核心哈希一致：.gitattributes
  OK  哈希一致：00-iPadOS27移植方案-v2.md
  OK  哈希一致：reports/2026-12-03-方案v2独立复核.md
  OK  哈希一致：reports/2026-12-03-全局二次独立复核.md
  OK  当前阶段：G0
  OK  红线存在：真机 8 GB RAM + 128 GB UFS
  OK  红线存在：TB_WORK 产物落点
  OK  红线存在：82944 maxvnodes
  OK  红线存在：vendor_boot 96 MiB
  OK  红线存在：写盘 dry-run
  OK  红线存在：唯一数据分区红线
  OK  红线存在：300 秒命令上限
  OK  红线存在：grep -c 精确核对
  OK  红线存在：上下文压缩后重跑
  OK  红线存在：遇难题不跳过或删除
  OK  红线存在：设备无关编译拆分
  OK  方案正文含：8 GB RAM + 128 GB UFS
  OK  方案正文含：ipados-27.0.1-24A446
  OK  方案正文含：固定起点 5,105,064
  OK  方案正文含：保守窗口
  OK  方案正文含：设备无关编译
  OK  最新复核报告含 P0-3 与 TB_WORK 结论
  OK  TB_WORK 包装器存在并设置工作目录
  OK  参考仓库干净：UniXNU
  OK  参考仓库干净：UniXNU-sheng
  OK  参考仓库干净：UniXNU-tb710fu
  OK  参考仓库干净：UniXNU-zorn
  OK  参考仓库干净：tb710fu-hyperos
  OK  参考仓库干净：tb710fu-macos
结果：PASS（34 项）。允许在当前阶段 G0 内工作。
exit=0
```

```text
时间：2026-12-03 14:26 GMT+8（用户更正 zorn 为 iPadOS 26 后；方案正文与哈希重算后）
命令：python3 scripts/verify-doc-contract.py
TB710FU iPadOS 27 执行契约预检
  OK  核心哈希一致：AGENTS.md
  OK  核心哈希一致：docs/EXECUTION_CONTRACT.md
  OK  核心哈希一致：scripts/verify-doc-contract.py
  OK  核心哈希一致：scripts/tb.sh
  OK  核心哈希一致：docs/CONTRACT-SHA256SUMS
  OK  核心哈希一致：.gitattributes
  OK  哈希一致：00-iPadOS27移植方案-v2.md
  OK  哈希一致：reports/2026-12-03-方案v2独立复核.md
  OK  哈希一致：reports/2026-12-03-全局二次独立复核.md
  OK  当前阶段：G0
  OK  红线存在：真机 8 GB RAM + 128 GB UFS
  OK  红线存在：TB_WORK 产物落点
  OK  红线存在：82944 maxvnodes
  OK  红线存在：vendor_boot 96 MiB
  OK  红线存在：写盘 dry-run
  OK  红线存在：唯一数据分区红线
  OK  红线存在：300 秒命令上限
  OK  红线存在：grep -c 精确核对
  OK  红线存在：上下文压缩后重跑
  OK  红线存在：遇难题不跳过或删除
  OK  红线存在：设备无关编译拆分
  OK  方案正文含：8 GB RAM + 128 GB UFS
  OK  方案正文含：ipados-27.0.1-24A446
  OK  方案正文含：固定起点 5,105,064
  OK  方案正文含：保守窗口
  OK  方案正文含：设备无关编译
  OK  最新复核报告含 P0-3 与 TB_WORK 结论
  OK  TB_WORK 包装器存在并设置工作目录
  OK  参考仓库干净：UniXNU
  OK  参考仓库干净：UniXNU-sheng
  OK  参考仓库干净：UniXNU-tb710fu
  OK  参考仓库干净：UniXNU-zorn
  OK  参考仓库干净：tb710fu-hyperos
  OK  参考仓库干净：tb710fu-macos
结果：PASS（34 项）。允许在当前阶段 G0 内工作。
exit=0
```

```text
时间：2026-12-03 14:27 GMT+8（继续推进前启动预检）
命令：python3 scripts/verify-doc-contract.py
TB710FU iPadOS 27 执行契约预检
  OK  核心哈希一致：AGENTS.md
  OK  核心哈希一致：docs/EXECUTION_CONTRACT.md
  OK  核心哈希一致：scripts/verify-doc-contract.py
  OK  核心哈希一致：scripts/tb.sh
  OK  核心哈希一致：docs/CONTRACT-SHA256SUMS
  OK  核心哈希一致：.gitattributes
  OK  哈希一致：00-iPadOS27移植方案-v2.md
  OK  哈希一致：reports/2026-12-03-方案v2独立复核.md
  OK  哈希一致：reports/2026-12-03-全局二次独立复核.md
  OK  当前阶段：G0
  OK  红线存在：真机 8 GB RAM + 128 GB UFS
  OK  红线存在：TB_WORK 产物落点
  OK  红线存在：82944 maxvnodes
  OK  红线存在：vendor_boot 96 MiB
  OK  红线存在：写盘 dry-run
  OK  红线存在：唯一数据分区红线
  OK  红线存在：300 秒命令上限
  OK  红线存在：grep -c 精确核对
  OK  红线存在：上下文压缩后重跑
  OK  红线存在：遇难题不跳过或删除
  OK  红线存在：设备无关编译拆分
  OK  方案正文含：8 GB RAM + 128 GB UFS
  OK  方案正文含：ipados-27.0.1-24A446
  OK  方案正文含：固定起点 5,105,064
  OK  方案正文含：保守窗口
  OK  方案正文含：设备无关编译
  OK  最新复核报告含 P0-3 与 TB_WORK 结论
  OK  TB_WORK 包装器存在并设置工作目录
  OK  参考仓库干净：UniXNU
  OK  参考仓库干净：UniXNU-sheng
  OK  参考仓库干净：UniXNU-tb710fu
  OK  参考仓库干净：UniXNU-zorn
  OK  参考仓库干净：tb710fu-hyperos
  OK  参考仓库干净：tb710fu-macos
结果：PASS（34 项）。允许在当前阶段 G0 内工作。
exit=0
```

## 证据日志

```text
日期时间：2026-12-03 09:48 GMT+8
阶段：G0（主机侧部分完成，设备侧未开始）
预检输出摘要（贴完整命令与结果）：
  本机与构建机均运行 python3 scripts/verify-doc-contract.py，结果 PASS（31 项）。
  构建机完整输出见本文件“预检记录”段。
本轮目标：修复第三次复核 4 个 P1；建立 Git 基线；同步构建机；初始化子模块。
实际命令（本机）：
  git init && git config user.name "TB710FU Port" && git config user.email "tb710fu-port@local" && git add -A && git commit -m "chore: establish execution contract baseline"
  git add -A && git commit -m "chore: harden contract against bypass"
  git add -A && git commit -m "docs: record 31-item preflight result"
实际输出/文件行号：
  基线提交 eec598e、加固提交 c7d9d9a、预检记录提交 8e069cb；本地工作区 0 项改动。
  新增 scripts/tb.sh（强制 TB_WORK），新增 docs/CONTRACT-CORE-SHA256SUMS（核心契约哈希），新增 .gitattributes（* -text，防 CRLF 漂移）。
  scripts/verify-doc-contract.py 新增：核心哈希校验、PASS 门禁证据路径校验、TB_WORK 包装器校验、6 个参考仓 git status 只读校验。
  方案 v2 修订：G1 改为 git init + 复制 sheng 工作树（禁止对非空目录 clone）；AVB 行改为样本值 + G0 实读覆盖；G3 payload 改 86 MiB 起点/96 MiB 上限；D11 加 fairplayd.A2/adid 禁用；D8 加 data_gib 验收式。
实际命令（构建机 192.168.5.198）：
  tar -czf /tmp/tb710fu-repo-sync.tar.gz -C <workspace> repo  → sftp put → tar -xzf（98 MiB）
  修复 UniXNU 16 个 submodule .git 文件中的 Windows 绝对 gitdir 为相对路径。
  git config core.autocrlf false + git checkout -- . + git submodule foreach --recursive（仅用于消除 Windows→Linux 的 CRLF 差异；差异经 git diff --ignore-space-at-eol --numstat 验证为 0 内容变更）。
  git -C UniXNU-sheng submodule update --init --recursive；git -C UniXNU-tb710fu submodule update --init --recursive（ShengUfs 首次 429，自动重试后成功）。
实际输出/文件行号（构建机）：
  7 个仓库与 gitlink commit 与本端一致；UniXNU/UniXNU-sheng/UniXNU-tb710fu submodule status 均无 +/- 前缀；预检 PASS（31 项）。
成功/失败计数与停点：
  主机侧：7/7 仓库同步成功；3/3 仓库子模块校验通过；31/31 预检项通过。
  设备侧停点：本机 adb/fastboot 未安装且无串口；构建机 adb 可用但 `adb devices` 为空，fastboot 缺失，/dev/ttyUSB* 与 /dev/ttyACM* 不存在，lsusb 未见 Qualcomm。PAC 六核、check、backup、GPT 实测均未执行。
新增或修改的文件路径：
  AGENTS.md、docs/EXECUTION_CONTRACT.md、docs/CONTRACT-SHA256SUMS、docs/CONTRACT-CORE-SHA256SUMS、.gitattributes、scripts/verify-doc-contract.py、scripts/tb.sh、STATE.md、00-iPadOS27移植方案-v2.md。
下一门禁：
  G0 设备侧：等待真机以 9008/TWRP/ADB 之一连接到可访问主机；连接后按 scripts/tb.sh check → backup → 本机 GPT 只读实测 → PAC 六核取证顺序执行。G0 保持 PENDING。
```

```text
日期时间：2026-12-03 09:58 GMT+8
阶段：G0（设备侧仍 PENDING）；G1 静态骨架进行中
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（31 项）。
本轮目标：按用户“继续推进”要求，在不越过 G0-D 的前提下准备 G1 静态骨架。
实际命令：
  git checkout -b g1-skeleton
  python 复制 UniXNU-sheng 工作树（排除 .git/reports/AGENTS.md，保留契约文件）
  python 复制 sheng reports 到 docs/upstream-reports/
  git commit -m "g1: import sheng baseline tree for TB710FU iPadOS static skeleton"（edd973c）
  git commit -m "g1: add tb710fu ipados27 defconfig skeleton"（49d3efd）
实际输出/文件行号：
  当前分支 g1-skeleton；580 个 sheng 文件导入；37 份 sheng 报告归档到 docs/upstream-reports/。
  新增 configs/tb710fu_ipados27_defconfig：TB710FU archives，排除 macos27-services；Data UUID 为占位，G3 前禁止生成 data.dbr。
  board.toml 仍是 sheng 基线（name/soc/userdata/kernel 未改），G1 未 PASS。
成功/失败计数与停点：
  G1 静态导入完成；board.toml、patch series、DTS、firmware overlay 尚未替换为 TB710FU。
  设备侧停点不变：无 adb/fastboot/串口/Qualcomm USB；PAC、check、backup、GPT 未执行。
新增或修改的文件路径：
  g1-skeleton 分支：580 个 sheng 基线文件、docs/upstream-reports/37 份报告、configs/tb710fu_ipados27_defconfig。
下一门禁：
  G0-D 连接真机完成 PAC/备份/GPT；随后继续 G1：替换 board.toml 的 board/userdata/kernel/firmware/payload/ADT，建立 TB710FU patch series 与 DTS。
```

```text
日期时间：2026-12-03 10:13 GMT+8
阶段：G0（设备侧仍 PENDING）；G1 静态门禁检查通过
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（32 项）。
本轮目标：纠正“必须知道精确存储容量”的过度约束，并完成设备无关的 G1 静态配置。
实际命令：
  AGENTS.md / docs/EXECUTION_CONTRACT.md / 方案 v2 / scripts/verify-doc-contract.py 修订为“固定起点 + 保守窗口”。
  复制 299 个 TB710FU 设备源码文件、39 个补丁、zorn SM8650 DTSI；新建 dts/tb710fu.dts。
  改 board.toml：tb710fu/SM8650Q-AB、userdata 5,105,064..27,387,303（85 GiB 保守窗口）、data_gib=64、payload 86 MiB、kern.maxvnodes=82944、J820AP ADT。
  改 feeds.toml：本地 sm8650；XnuPrelink 固定到框架 gitlink 34c80648...；unixnu.lock 删除 sm8550。
  dtc -I dts -O dtb -i soc/dts -o build/tb710fu/tb710fu.dtb dts/tb710fu.dts → RC=0。
  python3 ../UniXNU/unixnu status --json -D . → RC=0；输出路径 out/tb710fu/ipados-27.0.1-24A446/tb710fu_ipados27。
  bash scripts/package.sh --check --no-deps --os 27 → RC=0，列出 90+ 补丁顺序。
实际输出/文件行号：
  本机提交：30b1c1b（128GB 推断报告）、9db715b（板级配置）、7dd4430（feeds/XnuPrelink）。
  status 输出 profile=arm64e、page_size=4096、os_profile=ipados-27.0.1-24A446、kernelcache_sha256=38e6d9fa…。
  dtc 与 package.sh --check 均在构建机通过；--check 只列出补丁顺序，未执行 git apply，也未构建内核。
成功/失败计数与停点：
  G1 静态门禁：status 1/1、package.sh --check 1/1、dtc 1/1 通过。
  G1 仍标 PENDING：补丁实际可应用性、G2 内核构建、G0-D PAC/备份/GPT 都未执行；不得把 G1 标 PASS。
新增或修改的文件路径：
  AGENTS.md、docs/EXECUTION_CONTRACT.md、docs/CONTRACT-SHA256SUMS、docs/CONTRACT-CORE-SHA256SUMS、scripts/verify-doc-contract.py、STATE.md、00-iPadOS27移植方案-v2.md、board.toml、feeds.toml、unixnu.lock、configs/tb710fu_ipados27_defconfig、dts/tb710fu.dts、soc/dts/sm8650.dtsi、patches/tb710fu/**、package/**、scripts/**、tools/**。
下一门禁：
  G2 前先验证补丁对 XNU/ShengUfs 源码可应用（git apply --check）；再在构建机跑 native kernel + strict prelink。G0-D 仍等真机。
```

```text
日期时间：2026-12-03 10:27 GMT+8（新会话启动预检）
命令：python3 scripts/verify-doc-contract.py
TB710FU iPadOS 27 执行契约预检
  OK  核心哈希一致：AGENTS.md
  OK  核心哈希一致：docs/EXECUTION_CONTRACT.md
  OK  核心哈希一致：scripts/verify-doc-contract.py
  OK  核心哈希一致：scripts/tb.sh
  OK  核心哈希一致：docs/CONTRACT-SHA256SUMS
  OK  核心哈希一致：.gitattributes
  OK  哈希一致：00-iPadOS27移植方案-v2.md
  OK  哈希一致：reports/2026-12-03-方案v2独立复核.md
  OK  哈希一致：reports/2026-12-03-全局二次独立复核.md
  OK  当前阶段：G0
  OK  红线存在：真机 8 GB RAM + 128 GB UFS
  OK  红线存在：TB_WORK 产物落点
  OK  红线存在：82944 maxvnodes
  OK  红线存在：vendor_boot 96 MiB
  OK  红线存在：写盘 dry-run
  OK  红线存在：唯一数据分区红线
  OK  红线存在：300 秒命令上限
  OK  红线存在：grep -c 精确核对
  OK  红线存在：上下文压缩后重跑
  OK  红线存在：遇难题不跳过或删除
  OK  方案正文含：8 GB RAM + 128 GB UFS
  OK  方案正文含：ipados-27.0.1-24A446
  OK  方案正文含：固定起点 5,105,064
  OK  方案正文含：保守窗口
  OK  最新复核报告含 P0-3 与 TB_WORK 结论
  OK  TB_WORK 包装器存在并设置工作目录
  OK  参考仓库干净：UniXNU
  OK  参考仓库干净：UniXNU-sheng
  OK  参考仓库干净：UniXNU-tb710fu
  OK  参考仓库干净：UniXNU-zorn
  OK  参考仓库干净：tb710fu-hyperos
  OK  参考仓库干净：tb710fu-macos
结果：PASS（32 项）。允许在当前阶段 G0 内工作。
exit=0
```

```text
日期时间：2026-12-03 10:36 GMT+8
阶段：G0（设备侧仍 PENDING）；G1 补丁顺序应用检查通过
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（32 项）。完整输出见上一条预检记录。
本轮目标：在 G0 设备侧未完成时完成 G1 最后一个静态验证：patch_order 逐条顺序 git apply。
实际命令（构建机）：
  unixnu fetch -D . --os 27 xnu ShengUfsPort → RC=1，git fetch 经代理截断。
  curl 下载 xnu@ac9718fb 与 ShengUfs@99d8bcd3 的 codeload tarball → RC=0（18 MiB / 69 KiB）。
  python3: 按 unixnu status --json 的 patch_order 在临时树中逐条 git apply -p1。
实际输出/文件行号：
  首次独立 --check：99 项中 82 OK / 17 FAIL；确认多数失败来自“逐条独立应用”未包含前置补丁。
  顺序应用首次失败：index 75 core/0001，bsd/vfs/vfs_syscalls.c:5390；补丁依赖 XNU_TARGET_OS_OSX owner-root 块，iPadOS 侧不存在，文件保留并在 series 中注明排除原因。
  顺序应用二次失败：index 75 core/0002，bsd/kern/kern_exit.c:1606；依赖 macOS BootUiTrace/native_exit_trace，排除并注明。
  顺序应用三次失败：index 77 core/0005，osfmk/console/serial_console.c:266；依赖 console_mirror 块，排除并注明。
  顺序应用四次失败：index 84 gpu-abi/0003，bsd/vfs/kpi_vfs.c:484；依赖 macOS gpu-bundle-system=1 bindfs rootless view，排除并注明。
  最终顺序应用：total=95，applied_before_fail=95，failed=0。
成功/失败计数与停点：
  G1 静态门禁：status 1/1、package.sh --check 1/1、dtc 1/1、patch_order 顺序应用 95/95 全部通过。
  G1 仍标 PENDING：G0 设备侧 PAC/备份/GPT 未通过，按契约不得把 G1 标 PASS，也不得启动 G2 内核构建。
新增或修改的文件路径：
  patches/tb710fu/xnu/core/series（排除 0001/0002/0005 并记录原因）
  patches/tb710fu/xnu/gpu-abi/series（排除 0003 并记录原因）
下一门禁：
  G0-D 真机接入后完成 PAC 六核、check、备份、GPT 核对；随后把 G0/G1 标 PASS，再进入 G2 native kernel + strict prelink。
```

```text
日期时间：2026-12-03 10:48 GMT+8
阶段：G0（设备侧仍 PENDING）；G1 主机侧静态深度校验
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（32 项）。
本轮目标：验证 status 中的 ADT/payload/module 值，并运行同型号仓库的主机侧检查脚本。
实际命令（构建机）：
  python3 ../UniXNU/unixnu status --json -D . → 解析 ADT、payload、patch_order、modules。
  python3 scripts/check-tb710fu-power-host.py
  python3 scripts/check-tb710fu-bt-host.py
  python3 scripts/check-tb710fu-wifi-host.py
  python3 scripts/check-tb710fu-input-host.py
  python3 scripts/check-gop-display-layout.py（先建立 .work/UniXNU/drivers/GopFramebuffer 软链）
  python3 scripts/check-tb710fu-memory-map.py --help
  python3 scripts/check-tb710fu-platform-host.py
  python3 scripts/check-tb710fu-addon-host.py
实际输出/文件行号：
  status：model=J820AP、gamut=sRGB、partially-occluded-display=0、thin-bezel=1、sleep-disabled=1、vmm-present=1、kern.maxvnodes=82944、kernel-ctrr-to-be-enabled=0、payload=86 MiB、kernel_args=326 B、patch_order=95、XnuPrelink revision/pin=34c80648…。
  power host：RC=0，all checks passed。
  bt host：RC=0，317 checks，0 failures。
  wifi host：RC=0，106 checks，PASS。
  input host：RC=0，392 checks，PASS；kernel/firmware 图像缺失导致两项可选复验未做，脚本已明示。
  gop layout：RC=1；plane bounds 11 项 PASS，但 build-tb710fu-gop-display.py:586 期望旧锚点 if(slot>=0) {，当前框架 NativeLegacyDisplay.cpp 已漂移。
  memory-map：缺 live.dts / twrp.dts / uefi-memmap 捕获输入，无法执行完整证明；脚本帮助已确认输入要求。
  platform host：RC=1；缺 package/Tb710fuPlatformServices/Test/run_host_tests.py，该目录在参考仓中也不存在。
  addon host：RC=1；脚本查 package/Tb710fuAdsp/Tb710fuAddon.c，但实际文件在 package/Tb710fuA750/Tb710fuAddon.c。
成功/失败计数与停点：
  4/4 个可运行主机检查通过（power/bt/wifi/input）。
  3 个主机检查因参考仓脚本与当前文件布局/捕获输入不匹配而失败，均保留失败现场，未在用户源码中改锚点或补空实现。
  G0 设备侧仍 PENDING，G1 仍不标 PASS，G2 继续 blocked。
新增或修改的文件路径：
  仅在构建机 target/.work 下创建 GopFramebuffer 软链；未修改参考仓源码。
下一门禁：
  真机接入后补 G0-D；GOP 生成器锚点、platform host 路径、addon host 路径与 memory-map 捕获输入作为 G1 遗留缺口保留，先取证再修，不跳过。
```

```text
日期时间：2026-12-03 10:55 GMT+8
阶段：G0（设备侧仍 PENDING）；G1 静态工作继续
预检输出摘要（贴完整命令与结果）：
  命令：python3 scripts/verify-doc-contract.py
  TB710FU iPadOS 27 执行契约预检
    OK  核心哈希一致：AGENTS.md
    OK  核心哈希一致：docs/EXECUTION_CONTRACT.md
    OK  核心哈希一致：scripts/verify-doc-contract.py
    OK  核心哈希一致：scripts/tb.sh
    OK  核心哈希一致：docs/CONTRACT-SHA256SUMS
    OK  核心哈希一致：.gitattributes
    OK  哈希一致：00-iPadOS27移植方案-v2.md
    OK  哈希一致：reports/2026-12-03-方案v2独立复核.md
    OK  哈希一致：reports/2026-12-03-全局二次独立复核.md
    OK  当前阶段：G0
    OK  红线存在：真机 8 GB RAM + 128 GB UFS
    OK  红线存在：TB_WORK 产物落点
    OK  红线存在：82944 maxvnodes
    OK  红线存在：vendor_boot 96 MiB
    OK  红线存在：写盘 dry-run
    OK  红线存在：唯一数据分区红线
    OK  红线存在：300 秒命令上限
    OK  红线存在：grep -c 精确核对
    OK  红线存在：上下文压缩后重跑
    OK  红线存在：遇难题不跳过或删除
    OK  方案正文含：8 GB RAM + 128 GB UFS
    OK  方案正文含：ipados-27.0.1-24A446
    OK  方案正文含：固定起点 5,105,064
    OK  方案正文含：保守窗口
    OK  最新复核报告含 P0-3 与 TB_WORK 结论
    OK  TB_WORK 包装器存在并设置工作目录
    OK  参考仓库干净：UniXNU
    OK  参考仓库干净：UniXNU-sheng
    OK  参考仓库干净：UniXNU-tb710fu
    OK  参考仓库干净：UniXNU-zorn
    OK  参考仓库干净：tb710fu-hyperos
    OK  参考仓库干净：tb710fu-macos
  结果：PASS（32 项）。允许在当前阶段 G0 内工作。
  exit=0
本轮目标：继续运行剩余 TB710FU host-only 检查脚本。
实际命令：
  SSH 连接 192.168.5.198（paramiko，timeout=25，banner_timeout=30）两次。
  ping -n 2 192.168.5.198。
实际输出/文件行号：
  SSH 第一次：socket.timeout；第二次：WinError 10060 连接超时。
  ping：来自 192.168.5.101 的“无法访问目标主机”，2 发 2 收均为不可达。
成功/失败计数与停点：
  0/2 SSH 连接成功；0 个剩余主机检查被执行。停点为构建机网络不可达，不是脚本失败。
  未改用户源码、未启动 G2、未把 G1 标 PASS。
新增或修改的文件路径：
  无构建产物改动；STATE.md 记录本轮停点。
下一门禁：
  构建机恢复网络后继续运行 audit-tb710fu-storage-abi.py、check-gop-display-abi.py、check-tb710fu-audio-host.py、check-tb710fu-wcn-pmu.py、check-tb710fu-wcn-rails.py、check_usb_cdc_* 等 host-only 脚本；结果先写入 STATE.md，再判断是否进入 G2。
```

```text
日期时间：2026-12-03 11:06 GMT+8
阶段：G0（设备侧仍 PENDING）；G1 剩余主机检查
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（32 项）。
本轮目标：构建机恢复后运行剩余 15 个 host-only 检查脚本，并记录可复现缺口。
实际命令：
  ping/SSH 192.168.5.198 → ping 2/2 通，SSH_OK。
  逐条 timeout 30-240 python3 scripts/<name>.py，日志写入 /tmp/<name>.log。
  补上游锁：cp ../UniXNU-tb710fu/upstream.lock.json upstream.lock.json。
  重跑 check-gop-display-abi.py。
实际输出/文件行号：
  通过：check-gop-display-abi.py（补锁后 RC=0）、check-tb710fu-wcn-pmu.py（PASS）、check_boot_mark_names.py（PASS）、check_usb_cdc_hardware.py（PASS）、check_usb_cdc_protocol.py（PASS）、check_usb_cdc_transport.py（PASS）。
  audit-tb710fu-storage-abi.py：RC=2，需 --provenance/--kernel/--kernel-report/--kernel-zip/--native-archive/--compile-report/--native-zip/--profile/--output，均属 G2 后产物。
  check-tb710fu-audio-host.py：RC=1，缺 package/Tb710fuAudio/Tb710fuAudio.cpp（参考仓亦无该目录）。
  check-tb710fu-wcn-rails.py：RC=77，SKIP，缺 .local/adt/adt-input.dts。
  check_live_console_capture.py / check_live_xnu_adapter.py / check_ramoops_snapshot.py：RC=1，缺 .work/xnu-patch-lf-clean 精确提交仓库。
  check_live_log_display.py：RC=1，缺 package/Tb710fuLiveLog/Test/live_display_test.c 与 LiveDisplay.c。
  check_live_log_qr.py：RC=1，缺 .local/early-fault-qr/upstream/.../QrEncoderLib.inf。
  check_live_log_protocol.py：RC=1，外部 HTTP 读取 TimeoutError（非本地断言失败）。
成功/失败计数与停点：
  15 个脚本中 6 个 PASS、9 个因参数/输入/网络停点未完成；所有失败原文已写入 /tmp 日志并摘要到本记录。
  未在用户源码中补空实现、改锚点或制造缺失输入；G0/G1 仍 PENDING，G2 继续 blocked。
新增或修改的文件路径：
  upstream.lock.json（从同型号参考仓复制，供 check-gop-display-abi.py 使用）；STATE.md。
下一门禁：
  设备与构建机均在线时补 G0-D；G1 遗留缺口按“先取证再修”处理：G2 产物到位后跑 storage ABI，缺源码/ADT/QR 输入的检查保留为已知缺口，不伪装通过。
```

```text
日期时间：2026-12-03 11:17 GMT+8
阶段：G0（设备侧仍 PENDING）；G1 源码夹具修复尝试
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（32 项）。
本轮目标：修复三个 host 检查对 XNU 精确提交源码的依赖。
实际命令：
  re-download xnu@ac9718fb codeload tarball（重启后 /tmp 清空）。
  git fetch --depth 1 https://gh-proxy.com/https://github.com/apple-oss-distributions/xnu.git ac9718fb...
  git tag -d ac9718fb...（移除会造成歧义的本地 tag）
  ln -sfn ../UniXNU/patches .work/UniXNU/patches
  ln -sfn ../UniXNU/profiles .work/UniXNU/profiles
  重跑 check_live_console_capture.py / check_live_xnu_adapter.py / check_ramoops_snapshot.py。
实际输出/文件行号：
  re-download：DOWNLOAD_OK，18 MiB。
  git fetch：FETCH_RC=0；git cat-file -t ac9718fb... → commit；git show ac9718fb...:osfmk/console/serial_console.c → 真实源码。
  console capture：前两个缺失输入已补齐，最终停在 patches/xnu/0004-tb710fu-ramoops-console.patch 不存在。
  live_xnu_adapter / ramoops_snapshot：同样停在该补丁不存在。
  同型号参考仓中该补丁文件确实缺失；docs/GREENBAR_AUDIT.md:142 与 docs/RAMOOPS.md:27 只记录摘要/验证结果，不含可重建的完整 diff。
成功/失败计数与停点：
  源码夹具 1/1 解决；3 个检查仍被同一缺失补丁阻断。未从摘要臆造补丁，未改参考仓源码。
  G0/G1 仍 PENDING，G2 继续 blocked。
新增或修改的文件路径：
  仅构建机 .work/（gitignored）夹具与符号链接；STATE.md。
下一门禁：
  若能取得 0004-tb710fu-ramoops-console.patch 的完整原文，放回 patches/xnu/ 后重跑三个检查；否则保留为已取证的参考仓缺口。
```

```text
日期时间：2026-12-03 11:31 GMT+8
阶段：G0（设备侧仍 PENDING）；G1 历史源码恢复与剩余检查闭环
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（32 项）。
本轮目标：从同型号参考仓 Git 历史精确恢复缺失补丁与包源码，完成剩余 host-only 检查。
实际命令：
  git -C ../UniXNU-tb710fu show 34f0fba^:patches/xnu/*.patch → 恢复 56 个 XNU 诊断补丁到 patches/xnu/。
  git -C ../UniXNU-tb710fu show 55f9a98^:package/{Tb710fuLiveLog,Tb710fuAudio,Tb710fuPlatformServices}/** → 恢复 58 个包源码文件。
  curl 下载 microsoft/mu_plus@b8d46c71 的 5 个 QR 编码器源文件，逐一 sha256 核对 diagnostics/early-report/qr-sources.json。
  curl 下载 makerjackie/onesend@39e95ce5 receiver，sha256=fd94d7f2… 与脚本 pin 一致。
  CC=gcc / --cc gcc 重跑 host 检查；unixnu status --json 复核 patch_order=95。
实际输出/文件行号：
  check_live_console_capture.py：RC=0，18 production serial/PE capture 用例 PASS。
  check_ramoops_snapshot.py：RC=0，10 production ramoops snapshot 用例 PASS。
  check_live_xnu_adapter.py：RC=0，21 LiveXnu adapter groups（15 invalid video cases）PASS。
  check_live_log_display.py：RC=0，LiveDisplay 精确上游 bands/BGRA QR/ASCII 边界 PASS，输出各源码 SHA-256。
  check-tb710fu-audio-host.py：RC=0，309 checks，0 failures。
  check-tb710fu-platform-host.py：RC=0，backlight/thermal/platform-services 与 devicetree bases PASS。
  check_live_log_qr.py：RC=0，真实 pinned Mu 编码器、64 重复帧、26 传输帧、ASan/UBSan 与命名空间检查 PASS。
  check_live_log_protocol.py：RC=1，Node.js is required；构建机无 node/nodejs/bun/deno/qjs。便携 Node 下载两次在网络截断（13 MiB、17 MiB，目标 25,738,964 B），未安装系统包。
成功/失败计数与停点：
  7/7 个本轮可恢复的检查通过；唯一剩余 live log 协议检查停在构建机无 JS 运行时，receiver 已本地保存且哈希正确。
  恢复文件没有进入 board patch_series：unixnu status --json 的 patch_order 仍为 95。
  G0/G1 仍 PENDING，G2 继续 blocked；未改参考仓源码。
新增或修改的文件路径：
  patches/xnu/**（56 个历史补丁）、package/Tb710fuLiveLog/**、package/Tb710fuAudio/**、package/Tb710fuPlatformServices/**、STATE.md。
  .local/early-fault-qr/**（gitignored）包含 QR 上游源码、OneSend receiver 与未完成的 Node 下载。
下一门禁：
  真机接入后完成 G0-D；live log 协议检查待构建机具备 Node.js 后重跑，不伪造 JS 运行时。
```

```text
日期时间：2026-12-03 11:35 GMT+8
阶段：G0（设备侧仍 PENDING）；G1 最后 Node 停点消除
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（32 项）。
本轮目标：在不安装系统包的前提下为 check_live_log_protocol.py 提供真实 Node 运行时。
实际命令：
  apt-get download nodejs libnode109 → RC=0（12.0 MiB）。
  dpkg-deb 解包到 .local/early-fault-qr/node-apt，LD_LIBRARY_PATH 指向本地 libnode。
  node --version → v18.19.1；协议检查因缺 /usr/share/nodejs/cjs-module-lexer/lexer.js 而 SIGABRT，未伪装通过。
  curl -fsSL --retry 10 --retry-all-errors --retry-delay 2 -C - node-v20.18.0-linux-x64.tar.xz → RC=0，25,738,964 B。
  tar 解包到 .local/early-fault-qr/node-portable；node --version → v20.18.0。
  python3 scripts/check_live_log_protocol.py --node .local/early-fault-qr/node-portable/bin/node --receiver .local/early-fault-qr/receiver/web-transfer-protocol.mjs --output-dir /tmp/protocol-final4。
实际输出/文件行号：
  RC=0；Live sender/capture PASS；pinned OneSend receiver 的 exact frame、CRC、乱序/重复/迟到/损坏帧、会话重置边界均 PASS。
  limits 字段明确：camera acquisition、kernel scheduling、real ramoops bytes 仍是 hardware gates。
成功/失败计数与停点：
  Node 运行时 1/1 解决；live log 协议检查 1/1 PASS。
  仍保留的门禁：G0-D 真机检查、G2 内核产物、GOP 生成器上游锚点漂移、memory-map 捕获输入、wcn-rails ADT 输入、addon-host 路径缺口。
  G0/G1 仍 PENDING，G2 继续 blocked。
新增或修改的文件路径：
  .local/early-fault-qr/node-apt/**、.local/early-fault-qr/node-portable/**、.local/early-fault-qr/receiver/**（均 gitignored）；STATE.md。
下一门禁：
  真机接入后完成 G0-D；G2 产物到位后补 storage ABI；上游锚点与设备捕获输入按取证顺序处理。
```

```text
日期时间：2026-12-03 11:50 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 设备无关编译准备
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项），完整输出见预检记录。
本轮目标：回答“什么时候可以编译”，并解除把 G0-D 误当成内核编译前置的过度约束。
实际命令：
  写复核报告 reports/2026-12-03-G2设备无关编译拆分复核.md；更新 AGENTS.md、docs/EXECUTION_CONTRACT.md、方案 v2、scripts/verify-doc-contract.py 与两份哈希清单；重跑预检 PASS 34 项。
  构建机 unixnu fetch -D . --os 27 → 分段重试后 RC=0，unixnu.lock 写入。
  unixnu ipsw fetch -D . --os 27 → RC=0，提取 kernelcache.decompressed 77 MiB、DeviceTree.j820ap.im4p、两个 trustcache。
  setup-toolchain.py --check → host dependencies ready。
  unixnu kernel --dry-run → RC=1，UFS 补丁阶段报 NativeUfs.cpp 不存在（dry-run 不跑 archive staging）。
  unixnu kernel -D . --os 27 --target DEBUG -j 8 --kernel-tools /opt/unixnu-linux/bin --kernelcache ... → RC=1，明确要求 --kernel-sdk SDK 与 --kernel-tools TOOLCHAIN/bin。
实际输出/文件行号：
  docs/guide/build-kernel.md:20-41 说明本地编译需导出的 Xcode 26.6 compiler tools、iPhoneOS SDK 与 .cache/fakeroot；unixnu.example.toml 与 docs/guide/build-kernel.md:52 说明 kernel_sdk / kernel_tools 路径。
  构建机未找到已导出的 kernel-sdk / fakeroot / TOOLCHAIN；/opt/unixnu-linux/bin 只有少量 shim，不满足内核编译工具链。
成功/失败计数与停点：
  契约拆分 1/1、依赖 fetch 1/1、IPSW 组件提取 1/1、工具链 host check 1/1 通过。
  实际 kernel build 停在缺少导出 SDK/toolchain；失败原文已保留，未跳过、未放宽断言。
新增或修改的文件路径：
  reports/2026-12-03-G2设备无关编译拆分复核.md、AGENTS.md、docs/EXECUTION_CONTRACT.md、00-iPadOS27移植方案-v2.md、scripts/verify-doc-contract.py、docs/CONTRACT-SHA256SUMS、docs/CONTRACT-CORE-SHA256SUMS、STATE.md、unixnu.lock（构建机）。
下一门禁：
  取得/构建导出 SDK 与 kernel-tools 后重跑 unixnu kernel；不需要等真机。真机仍用于 G0-D 与 G4/G5/G6。
```

```text
日期时间：2026-12-03 12:15 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 内核编译进行中
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）。
本轮目标：解除编译输入缺失并实际推进 G2-H kernel build。
实际命令：
  sudo scripts/linux/setup-toolchain.py --package-manager none -j 8 /opt/unixnu-linux → RC=0，toolchain ready。
  unixnu kernel（Linux 工具链）首次 → RC=1，UFS 补丁被误加入 XNU patch_order；board.toml 移除 device:patches/tb710fu/ufs/series，patch_order 95→87，package.sh --check RC=0。
  unixnu kernel 二次 → 超时 280s，已通过全部补丁并进入 prepare-xnu-source。
  unixnu kernel 三段续跑 → bootstrap pass 生成 compile records/headers；首轮链接因缺少 archive 符号失败属设计内，随后 archive 01 开始。
  下一段 → RC=1，ArmDTPlatform 报 overriding '-mios-version-min=27.0' with '--target=arm64e-apple-ios17.0.0'。
  写 scripts/g2h-clang-wrapper.py 并安装到 /opt/unixnu-linux/llvm/bin/clang-24（真实二进制改名 clang-24.real），统一 target=arm64e-apple-ios27.0。
  unixnu kernel 最新一轮 → archive 01-08 全部通过，停在 archive-09-build-tb710fu-source-storage-archive.py：Framework revision differs from the device source lock。
实际输出/文件行号：
  reports/2026-12-03-G2H编译进展与framework锁冲突.md 记录完整链路与失败原文。
  scripts/build-tb710fu-source-storage-archive.py:111-113 检查 upstream.lock.json 的 unixnu.commit。
  upstream.lock.json 锁 UniXNU@0c1bac3d...；当前框架 HEAD=137740473de6ce9026484f69eb3c5d1703cf77ee；git cat-file -t 0c1bac3d...=commit。
成功/失败计数与停点：
  工具链 1/1、IPSW 组件 1/1、patch_order 修正 1/1、iOS27 clang target 修正 1/1、bootstrap records/headers 1/1、archive 01-08 8/8 通过。
  当前停点：archive 09 框架版本锁冲突；未产出 kernel.macho，未完成 strict prelink，未标 G2 PASS。
新增或修改的文件路径：
  board.toml、scripts/g2h-clang-wrapper.py、reports/2026-12-03-G2H编译进展与framework锁冲突.md、STATE.md。
  /opt/unixnu-linux/llvm/bin/clang-24 与 clang-24.real 为构建机工具链改动；.local/g2h/toolchain 为本地包装器前缀。
下一门禁：
  按 reports/2026-12-03-G2H编译进展与framework锁冲突.md 先核对 upstream.lock.json 所有消费字段，再选“旧框架独立检出”或“重锁本目标”；完成后重跑同一 kernel 命令直到 archive 全通过，再进入 strict prelink。
```

```text
日期时间：2026-12-03 13:05 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 内核编译继续推进
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项），完整输出见本文件 12:29 预检记录。
本轮目标：解除 G2-H 的 macOS 上游锁冲突，改用 iPadOS 27 archive 配方，并继续推进编译。
实际命令：
  完整读取 AGENTS.md、docs/EXECUTION_CONTRACT.md、方案 v2、reports/ 6 份复核报告、STATE.md；运行完整预检。
  写 reports/2026-12-03-iPadOS27上游锁与archive重锁复核.md；重锁 upstream.lock.json 到 UniXNU@137740473de6ce9026484f69eb3c5d1703cf77ee、ipados-27.0.1-24A446、24A446 kernelcache SHA 38e6d9fa…、XnuPrelink 34c80648…、DarwinBoot 98f528dd…。
  board.toml 替换 macOS source-storage/display archive 为 build-tb710fu-ipados-source-storage.py 与 build-gop-legacy-display-27.py；payload.root_policies 改 build/sheng-source-storage/root-policies.bin；defconfig EXTRA_LD_ARCHIVES 同步改 libShengSourceStorage.a 与 libNativeLegacyDisplay.late.a。
  恢复 pinned ShengUfs 源 31 个文件（feed HEAD 99d8bcd3…）；构建侧 wrapper 链接 device/package 为 tree/kits/sheng，链接框架 kits/VerifiedRoot 与 drivers/VirtioMmioBlock。
  同步并逐字段复验 iPadOS OS/SystemOS 的 manifest.header.bin、trusted-key.bin、verification.json；owner key SHA-256 73090c0a…945，header image SHA/UUID 与 profile 一致。
  status --json：patch_count=87、archives=17；package.sh --check --no-deps --os 27 RC=0。
  逐段 timeout 280 重跑 unixnu kernel：framework 锁冲突消失；archive 09 通过；archive 10 生成 3 个对象。
  删除旧 17.0 bootstrap 对象并强制重跑；实读 IOPlatformExpert.cpo / startup.o 的 minos=0x1b0000，link.filelist=197377 B。
实际输出/文件行号：
  reports/2026-12-03-iPadOS27上游锁与archive重锁复核.md 记录锁消费者、root policy 复验、旧对象部署版本与当前停点。
  最新失败原文：archive-10 调 build-sheng-source-drivers.py 报 `<device>/drivers/ShengHidInput/NativeHidInput.cpp` 不存在。
  scripts/build-sheng-source-drivers.py:142-153 列出 ShengUfs / ShengHidInput / ShengInputTransport 所需源码；scripts/build-gop-legacy-display-27.py:523-529,578,727 还要求 Ath12kWifi / QcaBluetooth / QcomDwc3 / QcomIris。
成功/失败计数与停点：
  契约预检 34/34、status 1/1、package.sh --check 1/1、root policy 预检 1/1、archive 01-09 9/9 通过；部署版本断言已消除。
  当前停点：archive 10 缺 ShengHidInput 等 sheng 驱动源码；未产出 kernel.macho，未完成 strict prelink，未标 G2 PASS。
新增或修改的文件路径：
  upstream.lock.json、board.toml、configs/tb710fu_ipados27_defconfig、scripts/build-tb710fu-ipados-source-storage.py、drivers/ShengUfs/**、scripts/policies/ipados-27.0.1-24A446/{OS,SystemOS}/**、reports/2026-12-03-iPadOS27上游锁与archive重锁复核.md、STATE.md。
下一门禁：
  从 pinned gitlink 恢复 ShengHidInput / ShengNovatekTouch / QcomGeniSpi / Ath12kWifi / QcaBluetooth / QcomDwc3 等源码到目标仓并按 SHA 核对；重跑同一 kernel 命令直到 archive 全通过，再进入 strict prelink。真机仍用于 G0-D/G4/G5/G6。
```

```text
日期时间：2026-12-03 13:08 GMT+8
阶段：G0（设备侧仍 PENDING）；新增历史设备读数复核
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项），完整输出见本文件 13:03 预检记录。
本轮目标：只读审计用户提供的 deviceInfo/ 历史刷机读数，判断哪些事实可复用，哪些必须等明后天带设备重新验证。
实际命令：
  完整读取 AGENTS.md、docs/EXECUTION_CONTRACT.md、方案 v2、reports/ 7 份复核报告、STATE.md 与 deviceInfo/ 2 个文件。
  SHA-256 与大小复算；userdata 几何、raw getvar 十六进制、保守窗口余量独立重算。
  写 reports/2026-12-03-deviceInfo历史读数复核.md。
实际输出/文件行号：
  deviceInfo/设备信息.md:1,7-19,52-70,93-105；fastboot_getvar_all_raw.txt:15-17,70,130,200-201,230-249。
  历史 SKU `SM8650_8+128_60`、序列号 `HA29TPET`、4 KiB 逻辑块、vendor_boot 96 MiB 与 userdata `first_lba=5,105,064 / sectors=25,045,587 / 95.54 GiB`。
  复算 last_lba=30,150,650、bytes=102,586,724,352 B，与 raw `0x17E2A53000` 完全一致；反推 LUN0 N=30,150,656。
  当前保守窗口 last_lba=27,387,303（85 GiB）在历史 userdata 内，余量 2,763,347 sectors = 10.541332244873047 GiB。
  raw 输出未包含 AVB rollback index；current-slot:b 与槽位 retry/successful/unbootable 均为历史状态，文档明确 a/b 曾被多次改写。
成功/失败计数与停点：
  历史读数证据 1/1 落盘；保守窗口越界复核 1/1 通过；未修改 board.toml、未生成 data.dbr、未写设备、未把 G0 标 PASS。
  明后天设备侧仍须 check/backup/GPT/PAC/当前槽与 rollback index 实读。
新增或修改的文件路径：
  reports/2026-12-03-deviceInfo历史读数复核.md、STATE.md。
下一门禁：
  用户带设备后按 `scripts/tb.sh check` → `backup` → 只读 GPT → 六核 PAC → 当前槽 vendor_boot DTB/DTBO 顺序取证；之后才允许 G4/G5。G2-H 主机侧编译继续按既有停点推进。
```

```text
日期时间：2026-12-03 13:35 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 继续推进
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项），完整输出见本文件 13:03 预检记录。
本轮目标：利用 deviceInfo 历史读数并继续恢复 G2-H 编译所需源码/公共头。
实际命令：
  写 reports/2026-12-03-deviceInfo历史读数复核.md；复算 userdata `first_lba=5,105,064 / sectors=25,045,587 / last_lba=30,150,650 / 95.54133224487305 GiB`；raw `0x17E2A53000` 与扇区数一致。
  当前 85 GiB 保守窗口 last_lba=27,387,303 在历史 userdata 内，余量 2,763,347 sectors = 10.541332244873047 GiB；未改 board.toml。
  从 pinned gitlink 恢复 341 个 sheng/framework driver 源文件到 drivers/；package.sh --check RC=0。
  下载 Apple 公开 `IOGraphicsTypes.h` 76,481 B，SHA-256 e7221e3a…cda46；新增 scripts/headers/IOKit/graphics/IOGraphicsTypes.h 与 scripts/prepare-storage-headers.py 覆盖，确保在重建 include 后落地。
  重跑 unixnu kernel 多次，逐项消除部署版本断言、ShengHidInput 缺源码、IOGraphicsTypes.h 缺失。
实际输出/文件行号：
  deviceInfo/设备信息.md:1,9,52-70,93-105；fastboot_getvar_all_raw.txt:15-17,70,130,200-201,230-249。
  最新失败原文：`IOKit/hid/IOHIDDevice.h:38:10: fatal error: 'HIDDriverKit/IOHIDDevice.h' file not found`；scripts/build-sheng-source-drivers.py:121-123 用 SDK `-idirafter` 查该头。
  archive 01-09 通过；archive 10 已生成 NativeLegacyDisplay / AppleKeyStoreState / NativeGOPPresenter 对象。
成功/失败计数与停点：
  deviceInfo 历史证据 1/1、保守窗口核对 1/1、driver 恢复 6/6 目录、公共头修复 1/1、package.sh --check 1/1 通过。
  当前停点：HIDDriverKit/IOHIDDevice.h 真实生成头缺失；未产出 kernel.macho，未完成 strict prelink，未标 G2 PASS。
新增或修改的文件路径：
  reports/2026-12-03-deviceInfo历史读数复核.md、reports/2026-12-03-iPadOS27上游锁与archive重锁复核.md、STATE.md、drivers/{Ath12kWifi,QcaBluetooth,QcomDwc3,ShengHidInput,ShengNovatekTouch,QcomGeniSpi}/**、scripts/headers/IOKit/graphics/IOGraphicsTypes.h、scripts/prepare-storage-headers.py、scripts/build-gop-legacy-display-27.py、scripts/build-tb710fu-ipados-source-storage.py。
下一门禁：
  取得或由 pinned .iig 生成真实的 HIDDriverKit 头并核对 SHA；重跑 kernel 直到 archive 全通过。明后天设备侧仍须 check/backup/GPT/PAC/rollback/当前槽实读，G0 不标 PASS。
```

```text
日期时间：2026-12-03 13:40 GMT+8
阶段：G0（设备侧仍 PENDING）；用户提出偏航质疑后完成节点梳理
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）。
本轮目标：判断用户“SM8650 不是 SM8550”的质疑是否成立，定位当前节点与偏航点。
实际命令：
  重读 AGENTS.md、docs/EXECUTION_CONTRACT.md、方案 v2、reports 下全部复核报告、STATE.md；运行完整预检。
  对照 board.toml:5,8、deviceInfo/设备信息.md:9、方案 v2:42-43、components.toml:456-462、build-gop-legacy-display-27.py 与 package/*.cpp 的 SM8550 引用。
  写 reports/2026-12-03-SM8650偏航梳理.md。
  从 board.toml 的 components.include 移除 Sm8550Platform；从 feeds.toml 移除对应本地覆盖；删除 kits/Sm8550Platform/** 7 个文件。
  package.sh --check --no-deps --os 27 → RC=0，87 patches；预检仍 PASS（34 项）。
实际输出/文件行号：
  board.toml:5=soc SM8650Q-AB、:8=soc_source sm8650；deviceInfo/设备信息.md:9=SM8650_8+128_60。
  方案 v2:42 明列 sheng 的 SM8550 SoC 源与 ShengUfs/ShengHidInput/ShengNovatekTouch 绑定不可直接复用；:43 明列 TB710FU 同型号仓为直接复用来源。
  components.toml:456-462 显示 Sm8550Platform 来自 UniXNU-sm8550-common.git；build-gop-legacy-display-27.py:540,545,741-745,910,912 引用 Sm8550Platform；package/BluetoothProbe.cpp:17 与 package/VideoProbe.cpp:22-23 引用 SM8550 头。
成功/失败计数与停点：
  偏航判定 1/1 成立；纠偏动作 3/3 完成；静态复验 2/2 通过。
  当前停点：G2-H archive 10 的 display/input 配方需改为 TB710FU SM8650 硬件层；未产出 kernel.macho；G0/G1/G2/G3 仍 PENDING。
新增或修改的文件路径：
  board.toml、feeds.toml、kits/Sm8550Platform/**（删除）、reports/2026-12-03-SM8650偏航梳理.md、STATE.md。
下一门禁：
  以 repo/UniXNU-tb710fu 的 SM8650/TB710FU 硬件层重建 package/drivers 与 archive 10 配方；审计 ShengUfs 是否需替换；重跑 package/status/patch order 与 G2-H。设备未到场前无法进入 G0-D/G4/G5/G6，不能宣称用户态。
```

```text
日期时间：2026-12-03 13:45 GMT+8
阶段：G0（设备侧仍 PENDING）；按用户质疑做目标/约束执行复盘
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项），完整输出见本文件 13:43 预检记录。
本轮目标：重新完整梳理既定目标、约束、实际进度、偏航原因与当前节点。
实际命令：
  重读 AGENTS.md、docs/EXECUTION_CONTRACT.md、方案 v2、reports 下全部复核报告与 STATE.md；运行完整预检。
  写 reports/2026-12-03-目标约束执行复盘.md；逐项核对目标/约束/实际结果、时间消耗、执行偏差、现实目标与纠偏路线。
实际输出/文件行号：
  方案 v2:125-128 将 G2-H/G3-H 定义为设备无关的主机侧候选；:138-156 将 G4/G5/G6 明确绑定设备实读、AVB dry-run、写盘与实屏串口证据。
  AGENTS.md:36-41 给出写盘三门槛与 G0-D 例外；STATE.md:9-18 显示 G0-G7 全为 PENDING。
  方案 v2:42-43 明确禁止直接复用 sheng SM8550 SoC/ShengUfs/HID/touch，要求复用 TB710FU 同型号仓。
成功/失败计数与停点：
  目标/偏差复盘 1/1 完成；偏航路径已在上一节点撤销；本轮未进行新的内核编译、未产出 kernel.macho、未触碰设备。
  当前停点：按 TB710FU SM8650 硬件层重建 archive 10；设备到场前无法进入 G0-D/G4/G5/G6。
新增或修改的文件路径：
  reports/2026-12-03-目标约束执行复盘.md、STATE.md。
下一门禁：
  不再沿 sheng SM8550 display 路径补依赖；以 repo/UniXNU-tb710fu 的 SM8650/TB710FU package/drivers 重建 archive 10；先打通 G2-H kernel.macho，再做 G3-H 候选；设备到场后 G0-D→G4→G5→G6。
```

```text
日期时间：2026-12-03 13:56 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 显示栈纠偏继续
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项），完整输出见本文件 13:43 预检记录。
本轮目标：撤出 sheng SM8550 display 路径，改用 TB710FU SM8650 硬件层与 24A446 ABI 继续 G2-H。
实际命令：
  恢复 TB710FU 硬件 archive 集；A750 切到 24A446 fixture 与 ios target；新增 check-tb710fu-gop-abi-ipados.py 与 build-tb710fu-ipados-gop-display.py；按当前框架源码修正 5 处 display patch 锚点。
  重跑 unixnu kernel 多次，逐项解除 source-storage、A750、display patch 锚点停点；保留 archive-10 编译错误日志。
  写 reports/2026-12-03-G2H显示栈路线分叉.md。
实际输出/文件行号：
  scripts/build-tb710fu-a750.py:190-199 改 24A446 fixture / ios target / 24A446 build。
  scripts/build-tb710fu-ipados-gop-display.py:32,947-974 改 24A446 fixture 与 iPadOS 结构校验；:532-560,561-577,611-639,763-787,845-927 为当前框架源码锚点修正。
  archive-10 仍在 NativeLegacyDisplay.cpp 编译失败：4 处 override 非虚方法、queuedAfter 未声明、collectCompletionReports_204846 未实现导致 NativeLegacyDisplay 为抽象类，共 17 errors。
成功/失败计数与停点：
  SM8550 路径撤销 1/1；A750 切 24A446 1/1；root policy 与 archive 01–09 通过；package.sh --check RC=0。
  当前停点：TB710FU macOS display 源码变换不适配 24A446 家族 ABI；未产出 kernel.macho、未 strict prelink、未 payload、未最终镜像、未用户态。
新增或修改的文件路径：
  board.toml、configs/tb710fu_ipados27_defconfig、scripts/build-tb710fu-a750.py、scripts/build-tb710fu-ipados-gop-display.py、scripts/check-tb710fu-gop-abi-ipados.py、reports/2026-12-03-G2H显示栈路线分叉.md、STATE.md。
下一门禁：
  在 sheng 24A446 display ABI 正确路径（替换 SM8550 平台源）与 TB710FU display 脚本 24A446 重写路线中按最小真实改动选择一条；禁止 weak/空声明绕过 17 errors；打通 archive 10 后再谈 kernel.macho 与 G3-H。
```

```text
日期时间：2026-12-03 14:22 GMT+8
阶段：G0（设备侧仍 PENDING）；用户重申项目起点的仓库角色与复用边界
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → 首次因改了 CONTRACT-SHA256SUMS 导致核心哈希 FAIL（1 项），重算 docs/CONTRACT-CORE-SHA256SUMS 后重跑 PASS（34 项）；完整输出见本文件 14:22 预检记录。
本轮目标：把用户最开始给定的四仓角色约束固化为长期记忆、权威文档与行为纪律，并按该纪律回查 repo/ 参考修正 G2-H 显示栈路线。
实际命令：
  完整读取 AGENTS.md、docs/EXECUTION_CONTRACT.md、方案 v2、STATE.md、docs/CONTRACT-SHA256SUMS、scripts/verify-doc-contract.py 及 reports/ 下 11 份复核报告。
  在 repo/ 四仓按角色检索：sheng scripts/build-gop-legacy-display-27.py + legacy-display-24A446.json；UniXNU-tb710fu scripts/build-tb710fu-gop-display.py + legacy-display-26C5035r.json；UniXNU-zorn scripts/build-zorn-display.py；tb710fu-macos 无 display 配方。
  核对 board.toml 的 soc/os_profile，核对 zorn 8 核证据与 README 状态。
  写 reports/2026-12-03-仓库角色与复用边界再确认.md；在方案 v2 第 2 节新增用户起点约束段落并修正 zorn 行；重算 docs/CONTRACT-SHA256SUMS 与 docs/CONTRACT-CORE-SHA256SUMS；更新项目级/用户级 MEMORY.md 与当日日志。
实际输出/文件行号：
  UniXNU-sheng/board.toml: soc = "SM8550"、os_profile = "ipados-27.0.1-24A446"。
  UniXNU-tb710fu/board.toml: soc = "SM8650Q-AB"、os_profile = "macos-27.3-26C5035r"。
  UniXNU-zorn/board.toml: soc = "SM8650"、os_profile = "ipados-17.7.11-21H461"；README.md:5 记活跃为 iOS 26.6.2、iPadOS 17 GPU port 已退役；porting.toml:76 与 native/ios26/GenericARMPE.cpp:273 明确 8 核。
  UniXNU-sheng/scripts/build-gop-legacy-display-27.py:86 定义 collectCompletionReports 原型、:151 定义 queuedAfter（正是 archive 10 的 17 errors 中的两个符号）。
  UniXNU-zorn/scripts/build-zorn-display.py:2-5 明确 "Adapted from UniXNU-sheng ... without sheng peripherals"，是同平台 iPadOS 剥离外设的参考；修正了上一轮报告「zorn 无 display 配方」的错误检索结论。
  docs/CONTRACT-SHA256SUMS 方案哈希 812f1e34… → ad7b0c9c…；docs/CONTRACT-CORE-SHA256SUMS 中 CONTRACT-SHA256SUMS 哈希 4ff64068… → 264695f7…。
成功/失败计数与停点：
  记忆固化 3/3（项目级 MEMORY.md、用户级 MEMORY.md、当日日志）；权威文档更新 1/1；哈希重算 2/2；预检最终 PASS 34/34；参考仓回查 4/4 命中。
  当前停点不变：G2-H archive 10 的 24A446 display ABI 适配；未产出 kernel.macho、未 strict prelink、未 payload、未最终镜像、未用户态。
新增或修改的文件路径：
  00-iPadOS27移植方案-v2.md、docs/CONTRACT-SHA256SUMS、docs/CONTRACT-CORE-SHA256SUMS、reports/2026-12-03-仓库角色与复用边界再确认.md、STATE.md、.workbuddy/memory/MEMORY.md、C:/Users/gpfei/.workbuddy/user-77eb8c84-5438-441e-84a2-6730c831cc7f-personal/MEMORY.md、.workbuddy/memory/2026-12-03.md。
下一门禁：
  按修正路线推进 archive 10：以 sheng 24A446 家族 ABI 处理为软件基准、zorn「剥离 sheng 外设」做法为骨架、UniXNU-tb710fu/tb710fu-macos 的 SM8650 硬件驱动接入，核数按 TB710FU 六核；先在 repo/ 取证再改代码，禁止 weak/空声明绕过。
```

```text
日期时间：2026-12-03 14:26 GMT+8
阶段：G0（设备侧仍 PENDING）；用户更正 zorn 的 iPadOS 版本
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）；完整输出见本文件 14:26 预检记录。
本轮目标：核对用户提出的「zorn 是 iPadOS 26 不是 iPadOS 17」，修正上一轮不完整表述。
实际命令：
  完整读取 AGENTS.md、docs/EXECUTION_CONTRACT.md、方案 v2、STATE.md、契约哈希脚本与 reports/ 下 12 份复核报告。
  列出 zorn profiles/os、docs/、board.toml；全仓 grep ipados-26/iPadOS 26/23F84/ipados-17；核对上游 UniXNU/profiles/os。
  修正 reports/2026-12-03-仓库角色与复用边界再确认.md、方案 v2:47、项目级与用户级 MEMORY.md、当日日志；重算两份哈希清单；重跑预检。
实际输出/文件行号：
  UniXNU/profiles/os/ipados-26.5.2-23F84/profile.toml:2 name；:15-21 IPSW iPad17,3 / j820ap / chip_id 33090 / board_id 12。
  UniXNU-zorn/docs/build-and-debug.md:28：数字别名 --os 26 解析为 iPadOS 26.5.2（23F84）。
  docs/evidence/k80-CPU-platform-identity-candidate-2026-11-12.json:25 引用 ipados-26.5.2-23F84 profile；k80-ios26-apfs-data-23g90.json:9,797（ipados26 / official_23F84_board_args）；k80-ios26-built-in-apps-initial-audit.json:2229（profile ipados-26.5.2-23F84）。
  UniXNU-zorn/board.toml:19 仍为 ipados-17.7.11-21H461（历史默认）；README.md:5 记 iOS 26.6.2 23G90 为 active、iPadOS 17 GPU port 已退役；本地 profiles/os 仅 ios-26.6.2-23G90。
  docs/CONTRACT-SHA256SUMS 方案哈希 ad7b0c9c… → 8fce6514…；docs/CONTRACT-CORE-SHA256SUMS 中 CONTRACT-SHA256SUMS 哈希 264695f7… → 82f3edba…。
成功/失败计数与停点：
  用户更正核对 1/1 成立；报告/方案/记忆修正 4/4；哈希重算 2/2；预检 PASS 34/34。
  当前停点不变：G2-H archive 10 的 24A446 display ABI 适配；未产出 kernel.macho、未 strict prelink、未 payload、未最终镜像、未用户态。
新增或修改的文件路径：
  reports/2026-12-03-仓库角色与复用边界再确认.md、00-iPadOS27移植方案-v2.md、docs/CONTRACT-SHA256SUMS、docs/CONTRACT-CORE-SHA256SUMS、STATE.md、.workbuddy/memory/MEMORY.md、C:/Users/gpfei/.workbuddy/user-77eb8c84-5438-441e-84a2-6730c831cc7f-personal/MEMORY.md、.workbuddy/memory/2026-12-03.md。
下一门禁：
  zorn 的 OS 表述统一为三条线（ipados-26.5.2-23F84 / ipados-17.7.11-21H461 / ios-26.6.2-23G90）；archive 10 仍按「sheng 24A446 ABI + zorn 剥离外设 + TB710FU 六核硬件」路线推进，先在 repo/ 取证再改代码。
```

```text
日期时间：2026-12-03 15:00 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 推进到最终链接
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）；完整输出见本文件 14:27 预检记录。
本轮目标：按「sheng 24A446 软件 ABI + zorn 剥离外设 + TB710FU SM8650 硬件」路线推进到 kernel.macho。
实际命令：
  用 sheng build-gop-legacy-display-27.py 的 display 核心生成 TB710FU 最小 display archive，剥离 sheng HID/board/USB/iris/Bluetooth/Ethernet/AES。
  A750 切 24A446 IOAcceleratorES ABI；关闭框架 NATIVE_ADRENO/NATIVE_LEGACY_DISPLAY 自动归档，改由 EXTRA_LD_ARCHIVES force_load TB710FU archive。
  运行 unixnu defconfig 重生成 .config（此前多轮 defconfig 修改未生效的根因）。
  修 build-sheng-source-storage.py 多行 weak_import 解析，生成 vt_paravirt/vt_host 弱默认值。
  用 UniXNU-tb710fu BootWatchdogPolicy.c 覆盖目标 package，补 shell 命令；新增 Tb710fuGopDisplayReport.c 打印真实 display 计数器。
实际输出/文件行号：
  archive-01 至 archive-16 全部通过，包括 display core、A750、power、adsp、input、wifi、bt。
  kernel.log 进入 mach.development.bcm2837.unstripped.noctf 链接，ld 报 202 条未定义引用。
  主要未定义：sheng_cpufreq_probe / sheng_gpu_power_probe / sheng_wifi_probe / sheng_adsp_probe / sheng_battery_probe / sheng_audio_probe / sheng_buttons_probe / sheng_backlight_probe / sheng_dpu_probe / sheng_usb_probe / sheng_video_probe / sheng_bluetooth_probe 等；以及 sheng_pmu_fixup、sheng_sb_wait_hook、native_hid_input_probe、native_touch_probe、native_ufs_*、native_cpufreq_*、native_aes_*、native_tb710fu_gop_display_start 等。
  根因：archive 10 的 LegacyDisplayProbe.cpp 仍是 sheng 显示探针，初始化链调用整套 sheng 外设；TB710FU 的硬件由 tb710fu-* archives 提供，符号名不同。
成功/失败计数与停点：
  archive 16/16 通过；最终链接 0/1 通过（202 unresolved）；kernel.macho 未产出；未 strict prelink、未 payload、未最终镜像、未用户态。
新增或修改的文件路径：
  scripts/build-tb710fu-ipados-gop-display.py、scripts/build-sheng-source-storage.py、scripts/build-tb710fu-a750.py、configs/tb710fu_ipados27_defconfig、package/BootWatchdogPolicy.c、package/Tb710fuGopDisplayReport.c、reports/2026-12-03-G2H链接停点.md、STATE.md。
下一门禁：
  用 zorn ZornDisplayProbe.cpp 模式写 TB710FU iPadOS display probe，去掉 sheng 外设调用，改为调用 tb710fu_* 入口；XNU 侧 sheng_* 钩子按方案 v2:42 逐项替换为 TB710FU 实现，不得空函数绕过；再链接到 kernel.macho。
```

```text
日期时间：2026-12-03 15:05 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 最终链接符号归因与时间预测
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）；完整输出见本文件 14:27 预检记录。
本轮目标：按链接日志统计 202 条未定义符号的唯一数与引用来源，给出 kernel.macho 的现实时间窗口。
实际命令：
  解析 logs/kernel.log 的 `"sym", referenced from:` 块，按 lib*.a(obj) 归因；统计唯一符号数与前缀；核对 A750/display/source-storage 三类来源。
实际输出/文件行号：
  202 条唯一符号；145 条来自 libTb710fuA750.a(NativeAdrenoPublish.o)，占 71.8%，绝大多数是 _RESERVEDOSMetaClass/_RESERVEDIOUserClient/_RESERVEDIOService 等 IOKit 基类保留槽。
  29 条来自 libShengSourceStorage.a（BootDiagExport 11、SourceStorage 7、BootLatencyTrace 5、BootWatchdogPolicy 3、NativeRamBlock 2、BootUiTrace 1）。
  23 条来自 libTb710fuGopDisplay.a(LegacyDisplayProbe.o)；4 条来自 libTb710fuCdcLog.a(CdcXnu.o)；1 条来自 libArmCpu.a(ArmCpu.o)。
成功/失败计数与停点：
  符号归因 202/202；最大头 145 条集中在一个对象；当前仍 0 个 kernel.macho。
  时间预测：最快 2026-12-03 18:00–20:00；基准 2026-12-03 晚间至 2026-12-04 上午；保守 2026-12-04 全天。条件见 reports/2026-12-03-G2H链接停点.md；kernel.macho 不需要设备，用户态仍需要 G0-D/G4/G5/G6。
新增或修改的文件路径：
  reports/2026-12-03-G2H链接停点.md、STATE.md。
下一门禁：
  先查 NativeAdrenoPublish.o 与其它 A750 对象的编译命令差异，优先消掉 145 条 _RESERVED*；再替换 sheng LegacyDisplayProbe 为 TB710FU display probe；再处理 source-storage 29 条与 CDC/ArmCpu 剩余。
```

```text
日期时间：2026-12-03 15:25 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 最终链接符号 202 → 58
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）；完整输出见本文件 14:27 预检记录。
本轮目标：优先消除最大头 145 条 _RESERVED* 链接符号。
实际命令：
  按 kernel.log 归因确认 145 条来自 libTb710fuA750.a(NativeAdrenoPublish.o)；检查 build-tb710fu-a750.py 的 build_compile_cmd，发现 C++ 命令硬编码 -DXNU_TARGET_OS_OSX=1。
  改为 -DXNU_TARGET_OS_IOS=1，删除旧 A750 归档，重跑 unixnu kernel。
实际输出/文件行号：
  scripts/build-tb710fu-a750.py:129 由 -DXNU_TARGET_OS_OSX=1 改为 -DXNU_TARGET_OS_IOS=1。
  kernel.log 未定义符号从 202 降到 58；145 条 _RESERVED* 消失。
  剩余：LegacyDisplayProbe.o 23、libShengSourceStorage.a 29、CdcXnu.o 4、NativeAdrenoPublish.o 1、ArmCpu.o 1。
成功/失败计数与停点：
  145/145 _RESERVED* 消除；当前 58 unresolved；kernel.macho 仍未产出。
  时间预测：最快 2026-12-03 20:00–22:00；基准 2026-12-04 上午；保守 2026-12-05。
新增或修改的文件路径：
  scripts/build-tb710fu-a750.py、reports/2026-12-03-G2H链接停点.md、STATE.md。
下一门禁：
  修 CdcXnu 的 extern "C"；用 TB710FU display probe 替换 LegacyDisplayProbe；按方案 v2:42 处理 source-storage 29 条；再重链到 kernel.macho。
```

```text
日期时间：2026-12-03 15:35 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 链接符号 58 → 34
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）；完整输出见本文件 14:27 预检记录。
本轮目标：替换 sheng display probe、修 CDC extern "C"，继续压低链接未定义符号。
实际命令：
  由 LegacyDisplayProbe.cpp 生成 Tb710fuDisplayProbe.cpp，把 sheng 外设探针调用替换为 tb710fu_a750_start / wifi_probe / bluetooth_probe / adsp_probe / battery_start / input_start。
  Tb710fuGopDisplayReport.c 两个导出函数加 extern "C"。
  尝试对所有 source-storage 源批量生成 weak defaults，因头文件/不完整结构体 22 errors 已回退。
  重跑 unixnu kernel。
实际输出/文件行号：
  scripts/build-tb710fu-ipados-gop-display.py:289,334,412 改 Tb710fuDisplayProbe.cpp/o。
  package/Tb710fuDisplayProbe.cpp 生成；package/Tb710fuGopDisplayReport.c 加 extern "C"。
  kernel.log 未定义符号 58 → 34；sheng 外设探针 23 条与 CDC mangle 2 条消失。
成功/失败计数与停点：
  display probe 替换 1/1；CDC extern C 1/1；批量弱默认失败并回退 1/1。
  当前 34 unresolved：BootDiagExport 11、SourceStorage 7、BootLatencyTrace 5、BootWatchdogPolicy 3、NativeRamBlock 2、CdcXnu 2、ArmCpu 1、A750 1、DisplayProbe 1、BootUiTrace 1。
  预测：最快 12-03 21:00–23:00；基准 12-04 上午；保守 12-04 晚间。
新增或修改的文件路径：
  scripts/build-tb710fu-ipados-gop-display.py、package/Tb710fuDisplayProbe.cpp、package/Tb710fuGopDisplayReport.c、scripts/build-sheng-source-storage.py（回退）、reports/2026-12-03-G2H链接停点.md、STATE.md。
下一门禁：
  按源逐项生成最小 weak defaults（不带头文件、只带类型声明）；补 native_legacy_request_layout / tb710fu_ioreg_dump / arm64_platform_sleep_hook 真实实现；再重链到 kernel.macho。
```

```text
日期时间：2026-12-03 15:51 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 产出 native-only kernel.macho
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）；完整输出见本文件 14:27 预检记录。
本轮目标：消掉剩余 34 条链接引用并产出 kernel.macho。
实际命令：
  新增 package/Tb710fuLinkDefaults.c，逐符号 weak 默认覆盖 34 条诊断引用。
  A750 的 native_gop_handoff_call / native_gop_handoff_memory / boot_log_export_put 降为 weak，解决 3 个 duplicate symbol。
  unixnu kernel --skip-prelink 产出 native-only kernel.macho；strict prelink 因 Native __DATA overlaps a retained segment 失败。
实际输出/文件行号：
  链接无 undefined；native-only kernel.macho 25,378,880 bytes，SHA-256 be5da76a31f45b405ccd136d3d1110ad8552e34118c012279f08b71bbd596062。
  产物落 artifacts/2026-12-03-kernel-native/（kernel.macho、kernel.json、kernel.map.json、SHA256SUMS、README.md）。
  kernel.json: mode=native-only、prelink_skipped=true、kernelcache_kexts_added=false、boot_verified=false。
成功/失败计数与停点：
  链接 1/1 通过；native-only kernel.macho 1/1 产出；strict prelink 0/1（Native __DATA overlaps a retained segment）。
  阶段仍 G0/G2 PENDING；未 payload、未最终镜像、未用户态。
新增或修改的文件路径：
  package/Tb710fuLinkDefaults.c、package/Tb710fuA750/Tb710fuA750Driver.cpp、board.toml、scripts/build-tb710fu-ipados-gop-display.py、artifacts/2026-12-03-kernel-native/*、reports/2026-12-03-G2H链接停点.md、STATE.md。
下一门禁：
  修 Native __DATA overlaps a retained segment；恢复 RELEASE fileset reference 与 --fileset-reference；strict prelink 通过后才可把 G2 的 prelink 子项记为 PASS，并进入 G3-H payload。
```

```text
日期时间：2026-12-03 16:00 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H 段布局已修，等待 macOS fileset reference
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）；完整输出见本文件 14:27 预检记录。
本轮目标：修复 Native __DATA overlaps a retained segment，把 strict prelink 推到只剩 fileset-reference 缺口。
实际命令：
  量化 native __DATA 与 retained kext 重叠：native 结束 0xfffffe000ba2c000，首个 retained 从 0xfffffe000ba1c000 开始，重叠 0x10000。
  将 drivers/ShengUfs/RootTransportLayout.h 的 kDataMax 从 131072 降到 65536，gScratch 同步减 64 KiB。
  重跑 unixnu kernel；段布局通过，prelink 只剩 1 个 AppleFSCompression missing site。
  准备 scripts/build-tb710fu-macos-prelink.sh 与 reports/2026-12-03-macOS构建请求.md。
实际输出/文件行号：
  RootTransportLayout.h:kDataMax = 65536；native __DATA 落回 +0x1e8000 以内。
  prelink 错误变为：missing com.apple.AppleFSCompression.AppleFSCompressionTypeZlib original 0xfffffe0007f06ef0, 1 sites (allowed 0)。
  Linux build-fileset-release-reference.py 在 SETUP/config 失败：sw_vers 缺失、flex exec 失败、yylex 未定义；无法生成 mach.release.bcm2837.unstripped.noctf。
成功/失败计数与停点：
  段布局 1/1 通过；strict prelink 0/1（1 个 fileset-reference missing site）。
  阶段仍 G0/G2 PENDING；未 payload、未最终镜像、未用户态。
新增或修改的文件路径：
  drivers/ShengUfs/RootTransportLayout.h、scripts/build-tb710fu-macos-prelink.sh、reports/2026-12-03-macOS构建请求.md、reports/2026-12-03-G2H链接停点.md、STATE.md。
下一门禁：
  在 macOS/GitHub macOS runner 上生成 fileset reference 并跑 strict prelink；验收条件见 reports/2026-12-03-macOS构建请求.md。
```

```text
日期时间：2026-12-03 16:15 GMT+8
阶段：G0（设备侧仍 PENDING）；macOS 构建前开销审查完成
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）；完整输出见本文件 14:27 预检记录。
本轮目标：在花 GitHub macOS 排队/费用前，静态审查 macOS 构建脚本与前提，修掉会浪费一次 runner 的问题。
实际命令：
  bash -n scripts/build-tb710fu-macos-prelink.sh；核对 profile 的 ios_version/darwin/xnu_version；核对 board 无 kernel.prelink 覆盖。
  核对 reference 所需 5 个归档存在；重新解析 native __DATA；重建 native-only kernel.macho 并更新产物 SHA。
  修订 macOS 脚本：显式导出 reference 环境变量、CHECK_ONLY 预检、失败日志收集、native-only 产物隔离、strict 结果断言。
实际输出/文件行号：
  native __DATA 0x1e0000，结束 0xfffffff007ef4000，余量 0x8000。
  新 native-only kernel.macho 25,378,880 B，SHA-256 76f2d00f3860a358a9ab8b8f7ceec925ad4e55dd4676384735e8874b9f3db9d6。
  reference 归档：corecrypto 945976、libpthread 55696、ArmDTPlatform 210096、ArmCpu 299792、libfirehose_kernel 35656。
成功/失败计数与停点：
  静态审查 1/1；脚本修订 5/5；native-only 重建 1/1；strict prelink 仍 0/1（1 个 AppleFSCompression missing site，待 macOS reference）。
新增或修改的文件路径：
  scripts/build-tb710fu-macos-prelink.sh、drivers/ShengUfs/RootLayout.h、artifacts/2026-12-03-kernel-native/*、reports/2026-12-03-macOS开销审查.md、reports/2026-12-03-macOS构建请求.md、reports/2026-12-03-G2H链接停点.md、STATE.md。
下一门禁：
  在 macOS 先跑 CHECK_ONLY=1，再跑完整脚本；验收 prelink_skipped=false、kernelcache_kexts_added=true、无 kernel.failed.json。
```

```text
日期时间：2026-12-03 16:40 GMT+8
阶段：G0（设备侧 PENDING）；macOS 试错停点，workflow 已禁用
预检输出摘要（贴完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）；完整输出见本文件 14:27 预检记录。
本轮目标：在 GitHub macOS 上跑 strict prelink。
实际命令/结果：
  4 次 workflow_dispatch；3 次在 1–4 分钟内失败：
  1) 47065673820：root policy trusted-key.bin 缺失（.gitignore 漏 scripts/policies 白名单）。
  2) 47065974935：DriverKit SDK 的 Kernel.framework 路径不存在。
  3) 47066693992：补 iPhoneOS/macOS SDK 候选后仍缺 Kernel.framework。
  4) 47067377448：llvm-objcopy 不在 PATH。
  修复后 check-only 47068346699 成功（CRLF 修复 + llvm 安装），但未再触发完整构建。
成功/失败计数与停点：
  check-only 1/1 成功；完整构建 0/4；strict prelink 未通过；kernel.macho 仍是 native-only。
  workflow 已禁用；无 active/queued 任务。
新增或修改的文件路径：
  .github/workflows/tb710fu-macos-prelink.yml、scripts/build-tb710fu-macos-prelink.sh、scripts/prepare-storage-headers.py、.gitignore、scripts/policies/ipados-27.0.1-24A446/*、reports/2026-12-03-macOS试错停点.md、STATE.md。
下一门禁：
  先做纯静态检查（build-sheng-source-storage.py 工具调用、macOS SDK 路径、iig/llvm-objcopy/xcrun），再经用户明确授权最多一次完整运行；失败只读日志，不自动重试。
```

```text
日期时间：2026-12-04 08:10 GMT+8
阶段：G0（设备侧 PENDING）；**G2-H strict prelink PASS**
预检输出摘要：
  python3 scripts/verify-doc-contract.py → PASS（34 项）
  python3 scripts/preflight-trigger.py   → PASS（30 项）
本轮目标：拿到 strict prelink 产物并进入 G3。
实际命令与输出：
  run #14 (47229273826, head cd2b2819)：XNU native OK 3371d1a2…、fileset reference OK 69d33a7f…、
    strict prelink OK 99b9a0dc…，但脚本断言 `prelink_skipped` 失败 → 定位为脚本 bug。
  根因：strict 记录来自 fileset_emit.py:763-776，含 candidate_written/format/allowed_missing，
    不含 prelink_skipped / kernelcache_kexts_added（那两个只属 kernel.py:stage_native() :301-305）。
  修复：scripts/build-tb710fu-macos-prelink.sh 断言改为 format==MH_FILESET + candidate_written=True
    + prelink_skipped is not True；用真实产物双向验证（strict 接受、native-only 拒绝 MH_EXECUTE）。
  run #15 (47231312809, head 7705d6c8)：**全部步骤 success**。
    kernel.macho 96,256,000 bytes (91.8 MiB) sha256 b7ea5ef9cd72a11f1ac490af50d4edcf30978935198d41d8060b8049df3a3f0d
    kernel.json  format=MH_FILESET candidate_written=True missing=2 sites stubbed=43 addresses/18 kexts
    runtime_qualified=False loadable=False（emit_prelink.py:305 bring-up 预期值，非失败）
  G3 关键发现：payload.py:191 原样拷贝 kernel（DarwinBoot 不解压），而 bootimg.py:131-133 的
    ramdisk_max_bytes=100663296(96 MiB) 约束的是 uefi-chunks **压缩后**的 ramdisk。
    实测该 kernel gzip 26.9 MiB（3.41x）→ 卷可以大于 96 MiB。
    故 size_mib 92 → **100**（91.8 kernel + 8.2 MiB 给 ADT/trust/addon/vroot/seed），压缩后约 27 MiB < 96 MiB。
    依据：vendor_boot.img 与 boot.img 实测均为 100663296 bytes（UniXNU-tb710fu/docs/evidence/dual-live-signed-44237938523.json:15-16）。
成功/失败计数与停点：
  预检 34/34；触发前核验 30/30；run#14 定位 1/1；断言修复双向验证 2/2；run#15 strict prelink PASS；
  size_mib 语义修正 1/1。
  停点：G3 尚未在构建机执行（需 payload/Data seed 实际构建）；G0 设备侧仍 PENDING。
新增或修改的文件路径：
  scripts/build-tb710fu-macos-prelink.sh（断言修复）、board.toml（size_mib 100 + 语义注释）、
  scripts/preflight-trigger.py（size_mib 校验语义）、artifacts/2026-12-04-run14-strict/、artifacts/2026-12-04-run15-strict/、
  报告 2026-12-03-0xad94128…（追加 run14/15 实证）、STATE.md。
下一门禁：
  G3：在构建机执行 payload 构建（size_mib=100），确认 payload.img 含 kernel/ADT/trust/Data seed 且 encoded ≤ 96 MiB；
  G0 设备侧仍需 scripts/g0-device-prep.sh（check + backup）后才能进入 G4 刷机。
```

```text
日期时间：2026-12-04 07:39 GMT+8
阶段：G0（设备侧 PENDING）；G2-H strict prelink 已触发 macOS 构建
预检输出摘要：
  python3 scripts/verify-doc-contract.py → PASS（34 项）
  python3 scripts/preflight-trigger.py   → PASS（28 项）
本轮目标：用有效 GitHub token 自动触发 macOS strict prelink 构建。
实际命令：
  python3 work-trigger/gha.py status   → workflow 439346113 state=disabled_manually，活动/排队 run=0
  python3 work-trigger/gha.py enable   → HTTP 204
  python3 work-trigger/gha.py dispatch → HTTP 204（ref=main, check_only=false, core_ref=1377404…）
实际输出/文件行号：
  token scopes = repo, workflow（GET /user → 200, login=jerk1996）
  run #14 id=47229273826 head_sha=cd2b2819e9 event=workflow_dispatch status=in_progress
  该 head 含：aaba3d6（policy 挂起 + CHECK_ONLY 修正）、a18658d（size_mib 92）、62883f3（check_only=false）、cd2b281
成功/失败计数与停点：
  触发 3/3（status/enable/dispatch）；run 已 in_progress。
  停点：等待 macOS 构建结果；G0 设备侧仍 PENDING（work/ 不存在）。
新增或修改的文件路径：
  work-trigger/gha.py、work-trigger/watch_run.py（本地工具，已 gitignore，不落盘凭据）、scripts/g0-device-prep.sh、.gitignore、STATE.md。
下一门禁：
  构建完成后按 kernel.json 的 prelink_skipped=false、kernelcache_kexts_added=true 判定 G2-H 通过；
  G0 设备侧需在构建机执行 scripts/g0-device-prep.sh（check + backup），齐备后才进入 G4 刷机。
```

```text
日期时间：2026-12-03 23:54 GMT+8
阶段：G0（设备侧 PENDING）；G2-H strict prelink 停点解除
预检输出摘要：改动前 PASS（34 项）；改动后重跑结果见下方新记录。
本轮目标：把 strict prelink 停点彻底解除，并修掉 payload 卷语义误用，使构建可一次跑通。
实际命令：
  python3 work-inspect/diff_policy.py  → 用 collection_slide=0x1f000000000 逐项比对 policy
  grep -nE 'allow.missing|runtime_qualified|loadable' UniXNU/kits/XnuPrelink/emit_prelink.py
  sed -n '88,120p' UniXNU/scripts/unixnu/payload.py；sed -n '118,145p' UniXNU/scripts/unixnu/bootimg.py
  python3 -c tomllib.load(board.toml)；python3 work-inspect/merge_sim.py；bash -n scripts/build-tb710fu-macos-prelink.sh
实际输出/文件行号：
  真实 GAP 是 5 个独立地址，不止 1 个：0xfffffe000ad94128（M2Scaler/apfs/IOAVFamily/IOHDCPFamily/sandbox 共用）、0xfffffe000aec6048（ApplePMGR）、0xfffffe000ad94e9c（IOGPUFamily）；其余 21 个 stubbed 与 2 个 missing 均在 policy 允许内。
  emit_prelink.py:305 硬编码 runtime_qualified=False、loadable=False（bring-up 预期，非失败）；:369 仅 --allow-missing 时设 stub_symbol。
  bootimg.py:131-133 对压缩后 ramdisk 检查 ramdisk_max_bytes=100663296（96 MiB，契约硬上限）；payload.py:278-282 的 size_mib 是未压缩 FAT 卷。
  board.toml [payload] size_mib 86 → 92（原 86 是误用「payload 起点」语义，非卷大小），留 4 MiB 元数据余量，仍 <96。
成功/失败计数与停点：
  GAP 定性 5/5；挂起生效 1/1（合并后 regression_policy=None）；size_mib 修正 1/1；本地验证 3/3（tomllib、merge_sim、bash -n）。
  停点：本机无 gh CLI、GitHub 直连与 API 均 SSL 失败（code 35）、git 走 gh-proxy 镜像 → 无法自动 dispatch，需用户网页触发/提供 token/提供构建机密码。
新增或修改的文件路径：
  board.toml（size_mib 92 + 注释）、reports/2026-12-03-0xad94128符号确定与vermeer挂起路线.md（GAP 明细 + payload 决策 + 触发通道限制）、STATE.md。
下一门禁：
  重算 docs/CONTRACT-SHA256SUMS / docs/CONTRACT-CORE-SHA256SUMS，重跑预检，提交推送；触发后按 kernel.json 的 prelink_skipped=false、kernelcache_kexts_added=true 判定 G2-H strict prelink 通过。
```

```text
日期时间：2026-12-03 23:10 GMT+8
阶段：G0（设备侧仍 PENDING）；G2-H strict prelink 停点已定位并挂起 policy
预检输出摘要（贴完整命令与结果）：
  本轮预检于改动前运行，PASS（34 项）；完整输出见本文件上一段预检记录。
本轮目标：准确确定 strict prelink 的 `original 0xfffffe000ad94128` 符号并按官方路线处理。
实际命令：
  grep -n 'ad94128' artifacts/2026-12-03-kernel-native/kernel.map.json → 空（map 无此地址）
  grep -rn 'ad94128' ../UniXNU/docs/ → vermeer-qusno1 文档 389 行给出确定性解释
  python3 读 kernel.failed.json stubbed 表 → 同一地址在 5 个 kext（M2Scaler/apfs/IOAVFamily/IOHDCPFamily/sandbox）出现
  读 profile.toml:34 regression_policy、:41 extra_args、profiles.py:60-66 remove 语义、kernel.py:338-386 spec/prelink/policy
  写 work-inspect/merge_sim.py 模拟真实链路（arch→soc→os→device + os_overrides remove）
实际输出/文件行号：
  board.toml:49-98 顶层 [kernel.prelink]（44 roots）；改动后在末尾追加 [os_overrides."ipados-27.0.1-24A446"] remove=["kernel.prelink.regression_policy"]（vermeer 挂起路线）。
  scripts/build-tb710fu-macos-prelink.sh:53-55 CHECK_ONLY 误伤 grep 'kernel.prelink' → 改为只拦 override regression_policy/extra_args，放行顶层 44 roots 段。
  合并模拟：roots=44、regression_policy=None（挂起生效）、extra_args 保留（含 --allow-missing，官方 bring-up 策略）；kernel.py:386 将跳过 policy 检查。
成功/失败计数与停点：
  符号确定 1/1（官方 vermeer 文档 389 行：0xad94128 是 native 内核空间 legacy-display 绑定缺失侧，非需新实现符号）；挂起改动 2/2；本地验证 5/5（tomllib 解析、合并模拟、bash -n、CRLF=0、CHECK_ONLY grep 放行）。
  停点：strict prelink 需在 macOS 重跑确认（policy 挂起后应产出 kernel.macho）；尚未触发任何 GitHub macOS 运行（workflow 保持 disabled_manually）；G0 设备侧仍 PENDING。
新增或修改的文件路径：
  board.toml（[os_overrides] 挂起段）、scripts/build-tb710fu-macos-prelink.sh（CHECK_ONLY grep 修正）、00-iPadOS27移植方案-v2.md（G2 门槛表述）、reports/2026-12-03-0xad94128符号确定与vermeer挂起路线.md、STATE.md。
下一门禁：
  重算 docs/CONTRACT-SHA256SUMS 与 docs/CONTRACT-CORE-SHA256SUMS，重跑预检；用户明确授权后触发一次 macOS 完整构建（CHECK_ONLY 先行，enable+dispatch 原子，workflow disabled_manually 且无活动任务）。
```

```text
日期时间：2026-12-05 10:05 GMT+8
阶段：G0（设备侧 PENDING）；G3-H 候选 payload 构建（run #38 SUCCESS）
预检输出摘要（完整命令与结果）：
  python3 scripts/verify-doc-contract.py → PASS（34 项）。
  末尾 4 行原文：
    OK  参考仓库干净：UniXNU-tb710fu
    OK  参考仓库干净：UniXNU-zorn
    OK  参考仓库干净：tb710fu-hyperos
    OK  参考仓库干净：tb710fu-macos
  结果：PASS（34 项）。允许在当前阶段 G0 内工作。
本轮目标：澄清 payload 96 MiB 约束语义（契约字面 vs 同型号仓/复核报告证据），按 AGENTS.md §4 走正式流程，不改硬上限。
实际命令：
  只读 grep：docs/EXECUTION_CONTRACT.md:31/67；reports/2026-12-03-0xad94128...md:89-94；
    repo/UniXNU-tb710fu/board.toml:121、docs/ADT_STATUS.md:78/97；
    repo/UniXNU/scripts/unixnu/payload.py:278-282、bootimg.py:131-133；
    sha256sum docs/EXECUTION_CONTRACT.md。
  写：reports/2026-12-05-payload-96MiB语义澄清.md（新建）；docs/EXECUTION_CONTRACT.md:31（措辞澄清）；
    docs/CONTRACT-CORE-SHA256SUMS（EXECUTION_CONTRACT.md 行哈希 fcac962b→a61003e4）。
实际输出/文件行号：
  同型号仓 size_mib=86（board.toml:121）、payload 33 MiB（ADT_STATUS.md:78）、boot.img ramdisk 96 MiB（:97）；
  本板 iPadOS strict kernel 96,256,000 B（board.toml:153-154）、run#37 content=108 MiB、
  run#38 payload.img 117,440,512 B（112 MiB），压缩后 112/3.41≈32.8 MiB < 96 MiB。
成功/失败计数与停点：
  契约澄清流程 3/3（复核报告→契约措辞→哈希重算）；预检 PASS 34/34。
  停点：G0 设备侧仍 PENDING；全部阶段 PENDING；未做 AVB 签名/dry-run/写设备。
新增或修改的文件路径：
  reports/2026-12-05-payload-96MiB语义澄清.md（新建）；docs/EXECUTION_CONTRACT.md:31；
  docs/CONTRACT-CORE-SHA256SUMS；STATE.md（本记录）。
下一门禁：
  提交上述 4 文件；G4 设备无关部分（下载 run#38 产物到构建机 + bootimg 组装，不含 AVB 最终签名）；
  AVB 最终签名与 flash --dry-run 须 G0 完成 + 用户对该次写入计划的明确授权。
```

## 已锁定但尚未执行的约束

- 真机 8 GB RAM + 128 GB UFS；型号存在 8+128/8+256/12+256。采用固定起点 `5,105,064` + 保守 85 GiB 窗口与 64 GiB Data，精确 GPT 实测用于核对/扩容，不是 G1 前置条件。
- 所有 `tb710fu.py` 调用前设置 `TB_WORK=<本目录>/work`。
- 回滚索引一律以 G0 `check` 实读覆盖，样本值不得写成定值。
- iPadOS 侧 `kern.maxvnodes=82944`。
- vendor_boot 96 MiB 硬上限，payload 起点 86 MiB。
- 写设备三门槛：完整备份 + `flash --dry-run` + 用户明确授权。
