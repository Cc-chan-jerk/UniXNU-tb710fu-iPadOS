# kernel.macho（macOS native pass 产物）

- 来源：GitHub Actions run `47070719867`，macOS 26.7.2 + Xcode 26.6。
- 文件：`kernel.macho.native-only`，26,023,352 bytes。
- SHA-256：`b19d24a747b5af4a81264eb010cd2a4bd861432eba5690f9fdfb4b720e8d6258`
- 含义：这是 macOS 上完成 XNU native link 后的产物；RELEASE fileset reference 未生成，strict prelink 未通过。
- 不是 strict prelink 产物，不是可刷机镜像，G2 仍 PENDING。
- `lto-build.log` 是失败 reference 的完整日志：第二次链接只剩 `_arm64_platform_sleep_hook`。
