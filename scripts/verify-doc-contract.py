#!/usr/bin/env python3
"""Verify the on-disk execution contract for the TB710FU iPadOS 27 port.

Read-only. Run this at the start of every agent session and after every
context compression. A failure means: fix the documents, do not write code,
do not build, do not touch the device.
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs" / "CONTRACT-SHA256SUMS"
CORE_MANIFEST = ROOT / "docs" / "CONTRACT-CORE-SHA256SUMS"
TB_WRAPPER = ROOT / "scripts" / "tb.sh"
REFERENCE_REPOS = [
    "UniXNU", "UniXNU-sheng", "UniXNU-tb710fu",
    "UniXNU-zorn", "tb710fu-hyperos", "tb710fu-macos",
]
STATE = ROOT / "STATE.md"
AGENTS = ROOT / "AGENTS.md"
CONTRACT = ROOT / "docs" / "EXECUTION_CONTRACT.md"
PLAN = ROOT / "00-iPadOS27移植方案-v2.md"
REVIEWS = [
    ROOT / "reports" / "2026-12-03-方案v2独立复核.md",
    ROOT / "reports" / "2026-12-03-全局二次独立复核.md",
]

GATES = [f"G{i}" for i in range(8)]


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []
    checks: list[str] = []

    required = [AGENTS, CONTRACT, STATE, MANIFEST, CORE_MANIFEST, TB_WRAPPER, PLAN, *REVIEWS]
    for p in required:
        if not p.is_file():
            errors.append(f"缺少必需文件：{p.relative_to(ROOT)}")
    if errors:
        for e in errors:
            fail(e)
        return 1

    # 0. Core contract files are hashed too, so redlines cannot be weakened silently.
    for line in read(CORE_MANIFEST).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            errors.append(f"核心清单格式错误：{line!r}")
            continue
        want, rel = parts
        target = ROOT / rel
        if not target.is_file():
            errors.append(f"核心清单指向的文件不存在：{rel}")
            continue
        got = sha256(target)
        if got != want:
            errors.append(f"核心契约文件已变更，需重算哈希并复核：{rel}")
        else:
            checks.append(f"核心哈希一致：{rel}")

    # 1. Document hashes.
    for line in read(MANIFEST).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            errors.append(f"哈希清单格式错误：{line!r}")
            continue
        want, rel = parts
        if not re.fullmatch(r"[0-9a-f]{64}", want):
            errors.append(f"哈希值格式错误：{rel}")
            continue
        target = ROOT / rel
        if not target.is_file():
            errors.append(f"清单指向的文件不存在：{rel}")
            continue
        got = sha256(target)
        if got != want:
            errors.append(f"文档已变更，需重算哈希并复核：{rel}（期望 {want[:12]}，实际 {got[:12]}）")
        else:
            checks.append(f"哈希一致：{rel}")
    if not checks:
        errors.append("哈希清单为空")

    # 2. State file: exactly one current stage, all gates present.
    state = read(STATE)
    m = re.search(r"^当前阶段：\s*(G[0-7])\s*$", state, re.M)
    if not m:
        errors.append("STATE.md 缺少合法的“当前阶段：G0..G7”行")
        current = None
    else:
        current = m.group(1)
        checks.append(f"当前阶段：{current}")

    found = re.findall(
        r"^\|\s*(G[0-7])\s*\|\s*(PENDING|PASS)\s*\|\s*([^|]*?)\s*\|", state, re.M
    )
    seen = {gate: (status, evidence) for gate, status, evidence in found}
    for gate in GATES:
        if gate not in seen:
            errors.append(f"STATE.md 缺少门禁 {gate} 的状态行")
    if current:
        idx = GATES.index(current)
        for gate in GATES[:idx]:
            status, evidence = seen.get(gate, ("", ""))
            if status != "PASS":
                errors.append(f"当前阶段是 {current}，但前置门禁 {gate} 未标 PASS")
                continue
            if not evidence or evidence.strip() in {"—", "-", "TBD", "无"}:
                errors.append(f"门禁 {gate} 标 PASS 但证据路径为空")
                continue
            for raw in evidence.split(","):
                rel = raw.strip().strip("`")
                if not rel:
                    continue
                ev = ROOT / rel
                if not ev.exists():
                    errors.append(f"门禁 {gate} 的证据路径不存在：{rel}")
                elif ev.is_file() and ev.stat().st_size == 0:
                    errors.append(f"门禁 {gate} 的证据文件为空：{rel}")
        status, _ = seen.get(current, ("", ""))
        if status == "PASS":
            errors.append(f"当前阶段 {current} 已标 PASS，应先把 STATE.md 的当前阶段推进到下一阶段")

    # 3. Contract redlines must survive edits.
    agents_text = read(AGENTS)
    contract_text = read(CONTRACT)
    redlines = {
        "真机 8 GB RAM + 128 GB UFS": "8 GB RAM + 128 GB UFS",
        "TB_WORK 产物落点": "TB_WORK",
        "82944 maxvnodes": "82944",
        "vendor_boot 96 MiB": "96 MiB",
        "写盘 dry-run": "flash --dry-run",
        "唯一数据分区红线": "唯一数据分区",
        "300 秒命令上限": "300 秒",
        "grep -c 精确核对": "grep -c",
        "上下文压缩后重跑": "上下文压缩",
        "遇难题不跳过或删除": "遇到难题不准跳过或删除",
        "设备无关编译拆分": "设备无关编译",
    }
    for label, needle in redlines.items():
        if needle not in agents_text and needle not in contract_text:
            errors.append(f"契约红线缺失：{label}（关键词 {needle!r}）")
        else:
            checks.append(f"红线存在：{label}")

    # 4. Document bodies still contain the 128 GB correction.
    plan_text = read(PLAN)
    for needle in ["8 GB RAM + 128 GB UFS", "ipados-27.0.1-24A446", "固定起点 5,105,064", "保守窗口", "设备无关编译"]:
        if needle not in plan_text:
            errors.append(f"方案正文缺少关键约束：{needle!r}")
        else:
            checks.append(f"方案正文含：{needle}")
    latest_review = read(REVIEWS[-1])
    if "P0-3" not in latest_review or "TB_WORK" not in latest_review:
        errors.append("最新复核报告缺少 P0-3 或 TB_WORK 结论")
    else:
        checks.append("最新复核报告含 P0-3 与 TB_WORK 结论")

    # 5. TB_WORK wrapper must bind the tool call site, not just mention the variable.
    wrapper = read(TB_WRAPPER)
    if "TB_WORK" not in wrapper or "exec" not in wrapper:
        errors.append("scripts/tb.sh 必须设置 TB_WORK 并 exec 工具")
    else:
        checks.append("TB_WORK 包装器存在并设置工作目录")

    # 6. Reference repositories must stay clean (read-only check).
    for name in REFERENCE_REPOS:
        repo = ROOT.parent / name
        if not repo.is_dir():
            errors.append(f"参考仓库不存在：{name}")
            continue
        try:
            proc = subprocess.run(
                ["git", "-C", str(repo), "status", "--porcelain"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors.append(f"无法检查参考仓库 {name}：{exc}")
            continue
        if proc.returncode != 0:
            errors.append(f"参考仓库 {name} git status 失败：{proc.stderr.strip()[:120]}")
        elif proc.stdout.strip():
            errors.append(f"参考仓库 {name} 有未提交改动")
        else:
            checks.append(f"参考仓库干净：{name}")

    print("TB710FU iPadOS 27 执行契约预检")
    for c in checks:
        print(f"  OK  {c}")
    if errors:
        for e in errors:
            fail(e)
        print(f"结果：FAIL（{len(errors)} 项）。只修文档/STATE，禁止改码、构建或写设备。")
        return 1
    print(f"结果：PASS（{len(checks)} 项）。允许在当前阶段 {current} 内工作。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
