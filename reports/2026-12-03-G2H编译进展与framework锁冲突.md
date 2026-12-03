# G2-H 编译进展与 framework 锁冲突

## 结论

G2-H 设备无关内核编译已经真正启动并推进到第 9 个 archive；前 8 个 archive 已通过。当前停在 `build-tb710fu-source-storage-archive.py` 的框架版本锁冲突，不是真机问题，也不是源码编译失败。

## 已排除的伪前置

- 不需要等真机：`reports/2026-12-03-G2设备无关编译拆分复核.md` 已拆分 G2-H。
- 不需要下载完整 11.65 GiB IPSW：`unixnu ipsw fetch` 用 range 提取了 77 MiB kernelcache 与三个小组件。
- 不需要导出的 Apple macOS SDK/toolchain：`setup-toolchain.py --package-manager none` 在构建机生成 Linux 工具链，`host dependencies ready`，`toolchain ready in /opt/unixnu-linux`。
- `board.toml` 的 `patch_series` 曾错误包含 `device:patches/tb710fu/ufs/series`，导致框架把 UFS 补丁应用到 XNU 树并报 `NativeUfs.cpp` 不存在。已移除；UFS 补丁由 `build-tb710fu-ufs-adapter.py` 在 `refer/ShengUfsPort` 上应用。`status --json` 的 `patch_order` 从 95 降为 87，`package.sh --check` 通过。
- Linux 工具链的 `DARWIN_TRIPLE` 硬编码为 `arm64-apple-ios17.0`，与 iPadOS 27 的 `-mios-version-min=27.0` 冲突，clang-24 在 `-Werror` 下拒绝。已用构建侧 `scripts/g2h-clang-wrapper.py` 统一替换 target 为 `arm64e-apple-ios27.0`，未改参考仓源码或断言。

## 当前失败现场

命令：

```sh
UNIXNU_TOOLCHAIN=/opt/unixnu-linux \
UNIXNU_G2H_REAL_CLANG=/opt/unixnu-linux/llvm/bin/clang-24.real \
python3 ../UniXNU/unixnu kernel -D . --os 27 --target DEBUG -j 8 \
  --kernelcache ../UniXNU/out/ipsw/24A446/kernelcache.decompressed
```

输出：

```text
== kernel: archive-08-build-tb710fu-cdc-log
== kernel: archive-09-build-tb710fu-source-storage-archive
Framework revision differs from the device source lock
```

证据：

- `scripts/build-tb710fu-source-storage-archive.py:111-113` 读取 `upstream.lock.json` 并比较 `git rev-parse HEAD` 与 `lock['unixnu']['commit']`。
- `upstream.lock.json` 来自同型号 macOS 仓，锁定 `UniXNU@0c1bac3d51a3009dca1708b15a5198f4b43d057a`。
- 当前框架 `UniXNU` HEAD 是 `137740473de6ce9026484f69eb3c5d1703cf77ee`。
- `git cat-file -t 0c1bac3d...` 返回 `commit`，旧提交在本地可用。

## 下一步取证方向

1. 在同目录 `.local/g2h/` 建旧框架检出的独立副本，或为本 iPadOS 27 目标重新生成 `upstream.lock.json`；必须先核对所有读取 `lock['unixnu']['commit']`、`lock['xnu_commit']`、`lock['os_profile']`、`lock['kernelcache_sha256']` 的脚本，不能只改一个字段。
2. 重跑同一 `unixnu kernel` 命令，确认 archive 09 及后续 archive 全部通过。
3. 再执行 strict prelink 与 ABI 审计，产出 `kernel.macho` 后才可讨论 G2-H 子检查通过。

当前不能把第 8 个 archive 通过说成内核编译通过，也不能把 G2 标 PASS。
