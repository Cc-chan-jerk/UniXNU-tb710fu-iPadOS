#!/usr/bin/env python3
"""Run the framework's iPadOS source-storage recipe with the device inputs.

The framework recipe defaults both --tree and --device to its own resolved-tree
root when invoked by `unixnu build kernel`. That misses package/BootLog.c and
other device-owned sources. This wrapper binds --tree to the resolved tree and
--device to the UNIXNU_DEVICE path that kernel.py supplies, then forwards the
remaining arguments unchanged. It does not replace any assertion, policy check,
or source file.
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
    command = [sys.executable, str(recipe), "--tree", str(tree), "--device", str(device), *sys.argv[1:]]
    raise SystemExit(subprocess.run(command, check=False).returncode)

if __name__ == "__main__":
    main()
