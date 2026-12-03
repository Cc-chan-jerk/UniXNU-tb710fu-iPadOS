#!/bin/bash
# Build the strict-prelink kernel.macho for TB710FU iPadOS 27 on macOS.
#
# Linux cannot finish this step: the XNU RELEASE fileset reference needs the
# macOS host tools (sw_vers, flex, m4) and the Xcode iPhoneOS SDK. This script
# must run on a macOS machine or a GitHub macOS runner.
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT=$(pwd)
CORE=${CORE:-../UniXNU}
KERNELCACHE=${KERNELCACHE:-$CORE/out/ipsw/24A446/kernelcache.decompressed}
CONFIG=${CONFIG:-tb710fu_ipados27_defconfig}
OS=${OS:-27}
OUT="$CORE/out/tb710fu/ipados-27.0.1-24A446/tb710fu_ipados27"
TREE="$OUT/tree"

for tool in sw_vers xcrun flex m4 python3; do
    command -v "$tool" >/dev/null || { echo "missing macOS host tool: $tool" >&2; exit 1; }
done
[ -f "$KERNELCACHE" ] || { echo "kernelcache not found: $KERNELCACHE" >&2; exit 1; }

echo "== configuration =="
python3 "$CORE/unixnu" defconfig "$CONFIG" -D . --os "$OS"

# First pass: build the native kernel and leave the XNU compile records and
# fakeroot SDK that build-fileset-release-reference.py consumes.
echo "== native pass =="
python3 "$CORE/unixnu" kernel -D . --os "$OS" --target DEBUG -j "${JOBS:-8}" \
    --kernelcache "$KERNELCACHE" --skip-prelink

echo "== fileset reference =="
(cd "$TREE" && python3 scripts/build-fileset-release-reference.py --tree . --lto)
REF="$TREE/build/xnu/fileset-reference/mach.release.bcm2837.unstripped.noctf"
[ -s "$REF" ] || { echo "fileset reference not produced: $REF" >&2; exit 1; }
shasum -a 256 "$REF"

# The device profile carries --fileset-reference and --allow-missing. Do not
# override extra_args here: strict matching must use the reference.
echo "== strict prelink =="
python3 "$CORE/unixnu" kernel -D . --os "$OS" --target DEBUG -j "${JOBS:-8}" \
    --kernelcache "$KERNELCACHE"

STAMP=$(date +%Y%m%d-%H%M%S)
DEST="$ROOT/artifacts/macos-prelink-$STAMP"
mkdir -p "$DEST"
cp "$OUT/kernel/kernel.macho" "$OUT/kernel/kernel.json" "$OUT/kernel/kernel.map.json" "$DEST/"
cp "$OUT/logs/prelink.log" "$DEST/" 2>/dev/null || true
cp "$OUT/kernel/kernel.failed.json" "$DEST/" 2>/dev/null || true
(cd "$DEST" && shasum -a 256 kernel.macho kernel.json kernel.map.json > SHA256SUMS)

echo "== result =="
cat "$DEST/kernel.json"
echo "artifacts: $DEST"
