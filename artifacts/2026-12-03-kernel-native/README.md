# kernel.macho（native-only 候选，16:10 重建）

- 产出时间：2026-12-03 16:10 GMT+8
- 来源：构建机 192.168.5.198，`unixnu kernel --skip-prelink`
- 属性：MH_EXECUTE、native-only、未添加 kernelcache kext、未 prelink、未真机验证
- 大小：25,378,880 bytes
- SHA-256：76f2d00f3860a358a9ab8b8f7ceec925ad4e55dd4676384735e8874b9f3db9d6
- 依据：`kernel.json` 明确 `prelink_skipped: true`、`kernelcache_kexts_added: false`、`boot_verified: false`

## 布局余量

- `kDataMax` 已从 131072 降到 65536；`RootLayout.h` 的 `gScratch` 进一步降到 32768。
- native `__DATA` 现在是 `0x1e0000`，结束于 `0xfffffff007ef4000`；原 `__DATA` 可用到 `+0x1e8000`，仍留 `0x8000`（32 KiB）余量。
- 这样 macOS 上即使编译器/对齐略有变化，也不会重新触发 `Native __DATA overlaps a retained segment`。

## 这不是 G2 PASS

strict prelink 仍未通过，但已不是段布局问题。当前只剩：

```text
unixnu: prelink regression: missing com.apple.AppleFSCompression.AppleFSCompressionTypeZlib
original 0xfffffe0007f06ef0, 1 sites (allowed 0)
```

原因是没有 RELEASE fileset reference。Linux 生成失败：`build-fileset-release-reference.py` 在 `SETUP/config` 阶段缺 `sw_vers`、`flex` 的 `yylex`。需要在 macOS/GitHub macOS runner 上生成 reference，再跑 strict prelink。

## 下一步

1. 在 macOS 上先跑 `CHECK_ONLY=1 scripts/build-tb710fu-macos-prelink.sh`，只做工具/路径/配置检查。
2. 检查通过后跑完整脚本，生成 `mach.release.bcm2837.unstripped.noctf` 并 strict prelink。
3. 验收：`kernel.json` 的 `prelink_skipped=false`、`kernelcache_kexts_added=true`，且 `kernel.failed.json` 不存在。
