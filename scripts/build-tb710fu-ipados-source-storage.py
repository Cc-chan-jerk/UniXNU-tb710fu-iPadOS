#!/usr/bin/env python3
"""Run the framework's iPadOS source-storage recipe with the device inputs.

The framework recipe defaults both --tree and --device to its own resolved-tree
root when invoked by `unixnu build kernel`. That misses package/BootLog.c and
other device-owned sources. This wrapper binds --tree to the resolved tree and
--device to the UNIXNU_DEVICE path that kernel.py supplies, then forwards the
remaining arguments unchanged. It also links the device package as tree/kits/sheng
and links the framework's VerifiedRoot and VirtioMmioBlock interface directories
into the resolved tree, because the following display and source-storage recipes
read those paths. It does not replace any assertion, policy check, or source file.
"""
import os
import subprocess
import sys
from pathlib import Path

def main() -> None:
    tree = Path.cwd().resolve()
    device_raw = os.environ.get("UNIXNU_DEVICE")
    if not device_raw:
        raise SystemExit("UNIXNU_DEVICE is not set; run through unixnu build kernel")
    device = Path(device_raw).resolve()
    recipe = tree / "scripts" / "build-sheng-source-storage.py"
    if not recipe.is_file():
        raise SystemExit(f"framework recipe missing: {recipe}")
    catalog = tree / "components.toml"
    if not catalog.is_symlink():
        raise SystemExit("Expected the fixed framework catalog link in the resolved tree")
    framework = catalog.resolve().parent
    device_kits = tree / "kits/sheng"
    if not device_kits.exists() and not device_kits.is_symlink():
        device_kits.parent.mkdir(parents=True, exist_ok=True)
        device_kits.symlink_to(device / "package", target_is_directory=True)
    for relative in ("kits/VerifiedRoot", "drivers/VirtioMmioBlock"):
        source = framework / relative
        destination = tree / relative
        if not source.is_dir():
            raise SystemExit(f"framework interface missing: {source}")
        if destination.exists() or destination.is_symlink():
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.symlink_to(source, target_is_directory=True)
    command = [sys.executable, str(recipe), "--tree", str(tree), "--device", str(device), *sys.argv[1:]]
    raise SystemExit(subprocess.run(command, check=False).returncode)

if __name__ == "__main__":
    main()
