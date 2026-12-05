#!/bin/bash
# G3 payload build on a local Mac — bypasses GitHub-hosted macOS runner capacity.
#
# This is a 1:1 transcription of .github/workflows/tb710fu-macos-package.yml
# (steps: Fetch kernelcache, Download strict kernel, Build runtime and payload).
# Board state: commit fb5865fa (gpu_addon=false, no Adreno/SM8550 components).
#
# Requirements:
#   - macOS 26 with Xcode 26.6 (iOS 27 SDK). Check:
#       ls -d /Applications/Xcode_26.6.app/Contents/Developer
#   - Homebrew tools: brew install dtc llvm lld cmake mtools bison flex m4 blacktop/tap/ipsw
#   - `gh` CLI authenticated (for release + run artifact download)
#   - Python 3.14 (other 3.x may work; workflow pins 3.14)
#
# Credentials: export GITHUB_TOKEN=... in your shell before running. This script
# never writes the token to disk. It only reads it from the environment.
#
# Usage (from this repo root, with this repo and UniXNU as siblings):
#   GITHUB_TOKEN=<your-token> ./scripts/run-g3-local-mac.sh
#
# Output: UniXNU/out/tb710fu/ipados-27.0.1-24A446/tb710fu_ipados27/payload/payload.img
# Verified locally on the Linux builder (all steps before hdiutil): contract PASS 34,
# unixnu defconfig / status / tree exit 0, no Sm8550Platform or AdrenoMetal in tree.

set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
DEVICE="$(cd "$HERE/.." && pwd)"
BASE="$(cd "$DEVICE/.." && pwd)"
CORE="${CORE:-$BASE/UniXNU}"

: "${GITHUB_TOKEN:?Set GITHUB_TOKEN in the environment; never store it in a file}"
# board.toml:225 sets unique_chip_id="required"; payload.py:184 refuses to build
# without the real device's 8-hex platform seed. Never guess this value.
: "${UNIXNU_UNIQUE_CHIP_ID:?Set UNIXNU_UNIQUE_CHIP_ID to the 8-hex platform seed of this device}"
# devicetree.py:314 accepts 0 < seed < 2^64: 1..16 hex digits, optional 0x.
if ! printf '%s' "$UNIXNU_UNIQUE_CHIP_ID" | grep -Eiq '^(0x)?[0-9a-f]+$' \
   || [ "${UNIXNU_UNIQUE_CHIP_ID#0x}" = "0" ]; then
  echo "UNIXNU_UNIQUE_CHIP_ID must be a nonzero u64 hex seed" >&2
  exit 1
fi
export GH_TOKEN="$GITHUB_TOKEN"

OS_PROFILE=27
JOBS=8
KERNEL_RUN_ID="${KERNEL_RUN_ID:-47240305191}"
STRICT_REPO="${STRICT_REPO:-jerk-gpf/UniXNU-tb710fu-iPadOS}"

echo "== device: $DEVICE"
echo "== core:   $CORE"
echo "== repo:   $STRICT_REPO"
echo "== kernel run: $KERNEL_RUN_ID"

# Mirror the workflow's toolchain environment.
export DEVELOPER_DIR=/Applications/Xcode_26.6.app/Contents/Developer
export PATH="$(brew --prefix llvm)/bin:$(brew --prefix lld)/bin:$(brew --prefix bison)/bin:$PATH"

# Fail fast, naming the missing tool, before a long build (sheng package.yml:60-70).
ok=1
for t in xcodebuild make cmake dtc mformat mcopy ipsw sw_vers flex m4 hdiutil; do
  command -v "$t" >/dev/null || { echo "missing tool: $t"; ok=0; }
done
for t in llvm-objcopy llvm-nm llvm-size ld.lld lld-link llvm-lib llvm-rc; do
  [ -f "$(brew --prefix llvm)/bin/$t" ] || [ -f "$(brew --prefix lld)/bin/$t" ] \
    || { echo "missing tool: $t"; ok=0; }
done
[ "$ok" = 1 ] || exit 1
echo "== host tools OK"

TMP="$(mktemp -d /tmp/g3-local.XXXXXX)"
trap 'echo "== tmp kept at $TMP on failure"' ERR

# Step: Fetch kernelcache (release prelink-inputs-24A446).
gh release download prelink-inputs-24A446 --repo "$STRICT_REPO" \
  --pattern kernelcache.decompressed --dir "$TMP"
KERNELCACHE="$TMP/kernelcache.decompressed"
shasum -a 256 "$KERNELCACHE"

# Step: Download the strict-prelink kernel (artifact from run $KERNEL_RUN_ID).
gh run download "$KERNEL_RUN_ID" --repo "$STRICT_REPO" \
  --name tb710fu-macos-prelink --dir "$TMP/prelink"
STRICT_KERNEL="$(find "$TMP/prelink" -name kernel.macho -not -name '*.native-only' | head -1)"
KJ="$(find "$TMP/prelink" -name kernel.json -not -name '*.native-only' | head -1)"
[ -n "$STRICT_KERNEL" ] || { echo "no kernel.macho in the artifact" >&2; exit 1; }
[ -n "$KJ" ] || { echo "no kernel.json in the artifact" >&2; exit 1; }
python3 "$DEVICE/scripts/check-strict-record.py" "$KJ"
shasum -a 256 "$STRICT_KERNEL"   # expect 33c16fac35138e93cbb532e17b0f2cd0e3cb420b2a4aae2b03aa7a5305791f43

# Step: Build runtime and payload (G3).
cd "$DEVICE"
# Empty NGPUADD2 base (stored as base64 because .gitignore excludes *.bin).
python3 - <<PY
import base64
src = "$DEVICE/package/empty-gpuaddon.b64"
dst = "$TMP/empty-gpuaddon.bin"
data = base64.b64decode(open(src).read())
assert data[:8] == b'NGPUADD2' and len(data) == 24, (data[:8], len(data))
open(dst, 'wb').write(data)
PY
ARGS=(--os "$OS_PROFILE" -D . -j "$JOBS" --kernel "$STRICT_KERNEL" \
      --kernelcache "$KERNELCACHE" --skip-prelink --init-data \
      --gpu-addon "$TMP/empty-gpuaddon.bin")

python3 "$CORE/unixnu" ipsw fetch KernelCache DeviceTree StaticTrustCache \
  "Cryptex1,SystemTrustCache" OS --os "$OS_PROFILE" -D .
# build-wifi-userspace needs the locked Ath12k sources under deps/ (gitignored).
bash drivers/Ath12kWifi/tools/fetch-sources.sh
python3 drivers/Ath12kWifi/tools/fetch-sources.py --check
# firmware_tools stage Video and Keyboard firmware from .cache/firmware.
python3 scripts/extract-files.py --section Video
python3 scripts/extract-files.py --section Keyboard
python3 scripts/extract-files.py --check --section Video
python3 scripts/extract-files.py --check --section Keyboard
python3 "$CORE/unixnu" defconfig tb710fu_ipados27_defconfig -D . --os "$OS_PROFILE"
# panic_screen needs Font.h (GLYPH_FONT) at the path patch-xnu-entry-probe.py:196
# falls back to when no --uefi is given. Stage the same-model caihong font there.
TREE="$CORE/out/tb710fu/ipados-27.0.1-24A446/tb710fu_ipados27/tree"
FONT_DIR="$TREE/uefi-sheng/Silicon/Silicium/SiliciumPkg/Library/FrameBufferSerialPortLib"
mkdir -p "$FONT_DIR"
cp "$DEVICE/diagnostics/fbconsole/Font.h" "$FONT_DIR/Font.h"
grep -q '#define GLYPH_FONT' "$FONT_DIR/Font.h" || { echo "Font.h lacks GLYPH_FONT" >&2; exit 1; }
python3 "$CORE/unixnu" build kernel runtime payload "${ARGS[@]}"

OUT="$CORE/out/tb710fu/ipados-27.0.1-24A446/tb710fu_ipados27"
echo "== payload: $OUT/payload/payload.img"
ls -l "$OUT/payload/payload.img" "$OUT/payload/payload.json"
trap - ERR
echo "== DONE. Temporary directory: $TMP (remove it after copying the payload)"
