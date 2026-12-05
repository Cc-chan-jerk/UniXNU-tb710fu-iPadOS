# 执行契约 · TB710FU iPadOS 27

本文件把 `AGENTS.md` 的红线展开成可执行流程。智能体的输出必须能被另一智能体在**只有本目录文件**的情况下复现；不能依赖压缩前的对话记忆。

---

## 1. 启动与复现

每次启动执行：

```sh
cd <本目录>
python3 scripts/verify-doc-contract.py
```

预检检查：权威文档存在、SHA-256 与 `docs/CONTRACT-SHA256SUMS` 一致、`STATE.md` 阶段合法、契约红线仍写在文档中。预检输出必须原样记录到 `STATE.md` 的“预检记录”段。

**上下文压缩后、换智能体后、跨天后，一律重新执行。** 禁止把上一轮对话里的结论当作已验证事实。

---

## 2. 阶段门禁

`STATE.md` 中维护唯一当前阶段。只允许做当前阶段的事：

| 阶段 | 允许动作 | 进入下一阶段的条件 |
|---|---|---|
| G0 | 只读检查、 PAC 六核核验、备份、本机 GPT 实测、子模块初始化；设备侧未完成时允许 G1 静态骨架、G2-H 设备无关编译（kernel native build、strict prelink、ABI 审计）与 G3-H 候选 payload/trust cache 构建，但 `[userdata]` 使用保守窗口、禁止生成最终 `data.dbr`、禁止 AVB 最终签名与分区写入 | PAC 六核通过；备份有 sha256 与芯片序列号；本机 userdata LBA 已记录并覆盖参考值；子模块 gitlink 已核对 |
| G1 | 克隆/新建 board.toml、defconfig、patch series、ADT 差异清单 | `package.sh --check --os 27` 通过；`status --json` 与预期一致；ADT 含 sRGB、无刘海、无 CTRR、`vmm-present=1`、`kern.maxvnodes=82944` |
| G2 | 内核 native build、strict prelink、ABI 审计 | kernel.macho 产出且 manifest 匹配；prelink regression 全绿；不靠 `--allow-missing` 放行新增缺口 |
| G3 | Data seed、payload、runtime、trust cache | seed UUID/SHA 锁定并离线备份；`data_gib×2^30 + root 镜像 + 1 GiB 日志区 ≤ 本机 userdata 字节数`；**编码后 ramdisk ≤ 96 MiB**（`bootimg.py:131-133 ramdisk_max_bytes`）。未压缩 FAT 卷 `size_mib` 按 kernel 实际体积取值，本板 iPadOS strict kernel 91.8 MiB → `size_mib=112`；两者区分见 `reports/2026-12-05-payload-96MiB语义澄清.md` |
| G4 | UEFI、boot/vendor_boot、AVB 签名、`flash --dry-run` | dry-run 全绿；写入目标仅当前槽；索引以 G0 实读为准且不抬高；`TB_WORK` 指向本目录 |
| G5 | 9008 写入与阶段 1–6 bring-up | 每步有同轮串口/帧缓冲/镜像 SHA 证据；root 挂载、launchd 启动、Data 可写可保留 |
| G6 | iPadOS 用户态验收 | SpringBoard/backboardd、主屏、AppSync 跨重启、多点触控、GPU 合成均有同轮实屏+串口证据 |
| G7 | 回归、产物同步、收尾 | 中间产物清理；`restore --dry-run` 通过；所有产物回本目录并核对 SHA-256 |

**硬规则**：上一阶段未标 `PASS`，不得执行下一阶段的任何命令。阶段状态只允许在拿到证据后由 `PENDING` 改为 `PASS`，不得直接跳标。

**G0-D 例外**：G0 设备侧未完成时，G2-H/G3-H 的纯主机侧构建按 G0 允许动作执行，不视为进入下一阶段；可在证据日志中记“子检查通过”，但 G0/G1/G2/G3 的阶段状态仍为 `PENDING`。依据见 `reports/2026-12-03-G2设备无关编译拆分复核.md`。

---

## 3. 真机硬件与容量

- 用户真机：**8 GB RAM + 128 GB UFS**。该型号存在 8+128、8+256、12+256 三种 SKU；移植不能只服务单一容量。
- 参考仓 `USERDATA_BUILD.md:45-55` 的 `5105064..61390842 / 214.71 GiB` 是 256 GB 样本；`01` 文档与 `tb710fu-hyperos/docs/boot-chain.md:5` 的“256 GB”同样是样本，不是用户设备事实。
- 原厂刷机规则已证明 userdata 起点固定为 `5,105,064`，结束位为 `NUM_DISK_SECTORS-6`。因此允许 G1/G2/G3 使用“固定起点 + 保守窗口”，例如 64 GiB Data；验收式：`data_gib×2^30 + OS/SystemOS 镜像 + 1 GiB 日志区 ≤ 实际 userdata 字节数`。
- 精确 GPT 实测用于核对窗口是否越界、核对实际可用容量和后续扩容，不是 G1 的前置条件；未实测前禁止把窗口设到 `NUM_DISK_SECTORS-6` 的边界值。
- 8 GiB 内存图、`owned_memory_size=0x140000000`、4 KiB 页、PAC 六核检查与 NAND 容量无关，继续有效。

---

## 4. 工具链与产物落点

- `tb710fu.py` 系列工具默认把 `work/` 写在 `tb710fu-hyperos/`。所有调用必须经包装器：

```sh
scripts/tb.sh check
scripts/tb.sh backup
scripts/tb.sh flash --dry-run
```

- `scripts/tb.sh` 强制 `export TB_WORK="<本目录>/work"` 后 `exec python3 ../tb710fu-hyperos/tools/tb710fu.py "$@"`。禁止直接调用 `python3 tools/tb710fu.py ...`。
- `check` 写 `work/device/latest.json`，`backup` 写 `work/backup/`，`flash` 读 `work/flash/<serial>.json` 与 `work/out/*/manifest.json`。三者必须在同一个 `TB_WORK` 下，禁止混用。
- `doctor.py` 会拒绝 Windows 盘上的 WORK；工具链只在构建机 Linux 文件系统运行。
- 本机只做源码阅读、方案审核与产物归档；不在本机跑刷机工具。
- `vendor_boot` 承载上限 **96 MiB**，payload 起点 **86 MiB**；禁止把 sheng 的 176 MiB 作为默认值。

---

## 5. 写入与回滚

写入前三道门槛缺一不可：

1. `tb710fu.py backup` 完成，备份有 sha256、芯片序列号，并另存一份到不同盘；
2. `tb710fu.py flash --dry-run` 通过，写入计划只含当前槽启动链与约定分区；
3. 用户对该次写入计划的明确授权。

回滚顺序：`restore` 优先；`restore-stock` 仅在 `restore` 失效时使用，且同样遵守三道门槛。

---

## 6. 反幻觉检查表

每次给出结论前逐项自问，任一项为“否”即停止汇报、回读文档：

- [ ] 本轮预检已运行，输出已记录？
- [ ] 当前阶段与 `STATE.md` 一致？
- [ ] 每个事实都有 `文件:行号` 或命令输出？
- [ ] 数值来自重新计算或实读，而不是上一轮对话？
- [ ] 没有把样本值当成用户真机值？
- [ ] 没有把编译/预链接结果说成硬件或用户态结果？
- [ ] 没有修改参考仓库或把产物写到其他目录？
- [ ] 代码改动已完整精读，并用 `grep -c` 核对关键指标？
- [ ] 未使用 weak 存根、空实现或静默跳过断言？
- [ ] 遇到难题时没有删除代码、跳过步骤、注释断言或改门禁状态？

## 6.1 失败处理硬规则

遇到编译失败、预链接回归、测试不过、设备停点或任何未解释现象时：

1. 保留失败现场：完整命令、完整输出、相关文件与行号、镜像/文档 SHA-256。
2. 每次只改一个变量，定位真实根因；禁止用删除代码、跳过步骤、注释断言、造空实现、放宽门禁来让流程“过”。
3. 处理完成后，重跑同一验证并确认通过，再把证据写入 `STATE.md`。
4. 只有在根因处理并通过验证后，才允许继续下一阶段或下一步。
5. 若当前知识不足，停止并写出已排除项与下一步取证方案；不得用“先跳过，后面再补”推进。

禁止表述：“先注释掉”“先删掉这段”“临时跳过”“应该不影响”“后面再补”。

---

## 7. 证据记录模板

向 `STATE.md` 追加时必须使用以下格式：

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

禁止用“已完成”“基本通过”“大概率没问题”作为证据。
