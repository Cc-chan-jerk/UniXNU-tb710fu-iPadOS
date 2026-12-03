# deviceInfo 历史刷机读数复核（2026-12-03 13:02）

## 结论

`deviceInfo/` 有用，但只能作为**2026-10-29 历史快照**：它能核对 8+128 SKU、4 KiB 逻辑块、精确 userdata 几何、设备序列号与启动链哈希；不能替代明后天连设备后的 G0-D 实读，也不能据此把 G0 标 PASS 或执行任何写盘动作。

## 文件与 SHA-256

```text
deviceInfo/设备信息.md                 4140 B  f1087119d44d602fb7b069fc1265f2fb76ba809a980ad5a472d43c641b6e5523
deviceInfo/fastboot_getvar_all_raw.txt 11079 B c6e5efbc2e1803ecaa8be45cef9d48533917b1d10a9d942d024467b91dbcc0aa
```

## 可直接复用的事实

| 项 | 值 | 证据 |
|---|---|---|
| 采集时间 | 2026-10-29 23:11:54 | `deviceInfo/设备信息.md:1` |
| 型号 | `TB710FU` | `设备信息.md:7`、`fastboot_getvar_all_raw.txt:241` |
| 产品 | `topaz_prc_wifi` | `设备信息.md:8`、`raw:245` |
| 硬件 SKU | `SM8650_8+128_60` | `设备信息.md:9`、`raw:242` |
| 序列号 | `HA29TPET` | `设备信息.md:10`、`raw:244` |
| pserialno | `8SSP69A6R833HA6057R00M9` | `设备信息.md:11`、`raw:243` |
| UFS 类型 | `SMP UFS` | `设备信息.md:19`、`raw:17` |
| 逻辑块 | `0x1000` = 4096 B | `raw:15-16` |
| 锁状态 | `unlocked:no`、`secure:yes` | `设备信息.md:16-17`、`raw:8,239` |
| 非 userspace fastboot | `is-userspace:no` | `设备信息.md:18`、`raw:248` |
| vendor_boot 上限 | `0x6000000` = 96 MiB（a/b 两槽一致） | `raw:70,130` |

## userdata 几何（历史单次实读，复算通过）

`设备信息.md:69` 记录 LUN0 `userdata`：

```text
first_lba  = 5,105,064
sectors    = 25,045,587
size       = 95.54 GiB
```

`fastboot_getvar_all_raw.txt:200-201` 另有：

```text
partition-type:userdata:f2fs
partition-size:userdata: 0x17E2A53000
```

复算：

```text
last_lba = 5,105,064 + 25,045,587 - 1 = 30,150,650
bytes    = 25,045,587 × 4096 = 102,586,724,352 B = 95.54133224487305 GiB
0x17E2A53000 = 102,586,724,352 B（与扇区数完全一致）
```

这比此前 `reports/2026-12-03-128GB-GPT推断.md:49-60` 的“按 256 GB 样本减半”估算 `97.619 GiB` 更精确：该估算约多算 `2.08 GiB`，因为 128 GB SKU 的实际可用扇区不是 256 GB 样本的一半。历史读数证明固定起点 `5,105,064` 正确，且 `NUM_DISK_SECTORS-6 = 30,150,650`，反推 LUN0 总扇区 `N = 30,150,656`。

## 对当前保守窗口的验证

当前 `board.toml` 采用固定起点 `5,105,064` + 85 GiB 保守窗口：

```text
last_lba            = 27,387,303
window sectors      = 22,282,240
window bytes        = 91,259,502,592 B = 85 GiB
Data                = 64 GiB
root/log 预留       = 21 GiB
```

与历史 userdata 对比：

```text
历史 last_lba       = 30,150,650
保守窗口 last_lba   = 27,387,303
余量 sectors        = 2,763,347
余量                = 10.541332244873047 GiB
```

因此即便按这台 128 GB 设备的历史 GPT，85 GiB 窗口也在 userdata 内，且还有约 10.54 GiB 余量；当前无需改 `board.toml`。精确末位 `30,150,650` 只作为明后天重新实测后的核对/扩容候选，不写入当前配置和任何 flash 计划。

## 不能复用的历史状态

- `current-slot:b` 只是一次快照；`设备信息.md:15` 明确写“本次会话中 a / b 都出现过，槽位状态被多次改写”。`raw:230-238` 的 retry-count / successful / unbootable 也是当时状态，不能当当前活动槽。
- `设备信息.md:38-50` 的 A 槽启动链 sha256 前 16 位可用于核对旧备份，不能证明当前槽内容。
- `设备信息.md:28-36` 记录当时无法进入系统/recovery/fastbootd、启动失败回落 fastboot；这是过去故障现象，不是当前设备状态。
- `fastboot getvar all` 原始输出**未包含 AVB rollback index**。方案样本值仍必须以明后天 `scripts/tb.sh check` 的实读 `work/device/latest.json` 覆盖，且不得抬高。
- `设备信息.md:93-105` 指向 `D://TB710FU//...` 的 34 个分区备份、GPT 转储、原厂包与交接说明；这些文件不在当前工作区，不能假定已迁移或仍一致。

## 明后天带设备后的最小复核清单

1. `scripts/tb.sh check`：实读当前槽、ABL 类型、回滚索引、设备档案与唯一序列号，写入 `work/device/latest.json`。
2. 完整只读 `backup`，记录 SHA-256 与芯片序列号，并另存一份到不同盘。
3. 只读 GPT：记录 LUN0 总扇区 `N` 与 `userdata` 起止 LBA，核对是否为 `5,105,064..30,150,650`；若一致则覆盖参考样本，若不一致则按实测重算。
4. 按六核逐核做 PAC 检查；再解析当前活动槽 `vendor_boot` 的 DTB/DTBO。
5. 核对 `data_gib × 2^30 + OS/SystemOS 镜像 + 1 GiB 日志区 ≤ 实测 userdata 字节数`，之后才允许生成最终 `data.dbr`、AVB 签名与 `flash --dry-run`。

## 阶段影响

本复核只新增历史证据，不把 G0 标 PASS；当前的 `[userdata]` 保守窗口、`data_gib=64`、G2-H 编译状态均不变。真机仍用于 G0-D、G4 签名/dry-run、G5/G6 验收。
