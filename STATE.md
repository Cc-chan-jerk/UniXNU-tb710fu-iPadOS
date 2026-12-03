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

## 证据日志

```text
日期时间：
阶段：
预检输出摘要（贴完整命令与结果）：
本轮目标：
实际命令：
实际输出/文件行号：
成功/失败计数与停点：
新增或修改的文件路径：
下一门禁：
```

## 已锁定但尚未执行的约束

- 真机 8 GB RAM + 128 GB UFS；本机 UFS 几何未实测前禁止写 `board.toml`。
- 所有 `tb710fu.py` 调用前设置 `TB_WORK=<本目录>/work`。
- 回滚索引一律以 G0 `check` 实读覆盖，样本值不得写成定值。
- iPadOS 侧 `kern.maxvnodes=82944`。
- vendor_boot 96 MiB 硬上限，payload 起点 86 MiB。
- 写设备三门槛：完整备份 + `flash --dry-run` + 用户明确授权。
