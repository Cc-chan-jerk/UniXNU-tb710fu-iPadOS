# kernel.macho（native-only 候选）

- 产出时间：2026-12-03 15:51 GMT+8
- 来源：构建机 192.168.5.198，`unixnu kernel --skip-prelink`
- 属性：MH_EXECUTE、native-only、未添加 kernelcache kext、未 prelink、未真机验证
- 大小：25,378,880 bytes
- SHA-256：be5da76a31f45b405ccd136d3d1110ad8552e34118c012279f08b71bbd596062
- 依据：`kernel.json` 明确 `prelink_skipped: true`、`kernelcache_kexts_added: false`、`boot_verified: false`

## 这不是 G2 PASS

strict prelink 仍在 `emit_prelink.py` 的段布局阶段失败：

```text
ValueError: Native __DATA overlaps a retained segment
```

同时 Linux 构建机无法生成 RELEASE fileset reference（缺 `sw_vers` / `flex` 主机工具），因此当前 prelink 使用 `--allow-missing` 且没有 `--fileset-reference`。这只能作为主机侧候选，不能当成预链接通过、真机启动或用户态。

## 下一步

1. 修 `Native __DATA overlaps a retained segment`：核对 native 段大小与 retained 段布局，优先缩减诊断对象或调整段布局。
2. 生成 RELEASE fileset reference（补主机 `sw_vers`/`flex`/`m4` 或改用 macOS 构建机），恢复 `--fileset-reference`。
3. 通过 strict prelink 后重新产出 `kernel.macho`，再进入 G3-H payload。
