# run #15 strict prelink 通过（G2-H）

- run: 47231312809，head `7705d6c8`，event workflow_dispatch，结论 **success**
- kernel.macho: 96,256,000 bytes (91.8 MiB)
  sha256 `b7ea5ef9cd72a11f1ac490af50d4edcf30978935198d41d8060b8049df3a3f0d`
- kernel.json: sha256 `9630ae39b6fad4a5da98a7a734987d54e8aed9a60a40f0393bdb3cff32b3a529`
  format=MH_FILESET, candidate_written=True, allow_missing=True
  runtime_qualified=False, loadable=False（emit_prelink.py:305 bring-up 预期值）
  missing=2 sites, stubbed=43 addresses / 18 kexts
- 大二进制（kernel.macho 91.8 MiB）未入库；本目录保存记录与日志。

## 与 run #14 的差异

#14 strict prelink 本身成功（`99b9a0dc…`），失败在脚本断言 `prelink_skipped`（strict 记录不含该字段）。
#15 修复断言后全绿。
