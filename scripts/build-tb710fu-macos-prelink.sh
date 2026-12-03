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
STAMP=$(date +%Y%m%d-%H%M%S)
DEST="$ROOT/artifacts/macos-prelink-$STAMP"

# The reference build is launched directly, not through unixnu's archive
# wrapper, so these profile values must be explicit. They match
# profiles/os/ipados-27.0.1-24A446/profile.toml.
export UNIXNU_IOS_VERSION=${UNIXNU_IOS_VERSION:-27.0}
export UNIXNU_XNU_DARWIN=${UNIXNU_XNU_DARWIN:-25.5.0}
export UNIXNU_XNU_VERSION=${UNIXNU_XNU_VERSION:-12377.121.6}
export UNIXNU_XNU_TARGET=${UNIXNU_XNU_TARGET:-ios}

for tool in sw_vers xcrun flex m4 llvm-objcopy llvm-nm llvm-size llvm-readelf ld.lld python3; do
    command -v "$tool" >/dev/null || { echo "missing macOS host tool: $tool" >&2; exit 1; }
done
[ -f "$KERNELCACHE" ] || { echo "kernelcache not found: $KERNELCACHE" >&2; exit 1; }
mkdir -p "$DEST"

if [ "${CHECK_ONLY:-0}" = "1" ]; then
    echo "== CHECK_ONLY: no build, no prelink =="
    sw_vers
    xcodebuild -version
    xcrun --sdk iphoneos --show-sdk-version
    for xctool in clang ar nm iig; do
        xcrun --find "$xctool" >/dev/null || { echo "CHECK_ONLY xcrun tool missing: $xctool" >&2; exit 1; }
    done
    brew --prefix llvm
    brew --prefix lld
    make --version | head -1
    flex --version
    m4 --version | head -1
    python3 --version
    python3 -c 'import sys; assert sys.version_info >= (3, 11), "python3 >= 3.11 required"'
    python3 -c 'import tomllib, hashlib; assert hasattr(hashlib, "file_digest")'
    shasum -a 256 "$KERNELCACHE"
    grep -q 'fileset-reference' "$CORE/profiles/os/ipados-27.0.1-24A446/profile.toml" \
        || { echo "CHECK_ONLY profile lacks --fileset-reference" >&2; exit 1; }
    # The board must keep its own [kernel.prelink] roots (the 24A446 policy is
    # written against 44 roots) and must NOT override the profile's regression
    # policy or extra_args. The policy is suspended via [os_overrides] remove
    # (vermeer route), not by overriding it here.
    if grep -Eq '^\[os_overrides\..*kernel\.prelink\]|regression_policy\s*=|extra_args\s*=' board.toml; then
        echo "CHECK_ONLY board.toml still overrides regression_policy/extra_args" >&2; exit 1
    fi
    if [ -d "$TREE" ]; then
        for f in \
            "$TREE/scripts/build-fileset-release-reference.py" \
            "$TREE/build/corecrypto-2023/libcorecrypto_kernel_noasm-namespaced.a" \
            "$TREE/build/libpthread-kernel/libpthread_kernel.a" \
            "$TREE/build/armdt-platform/libArmDTPlatform.a" \
            "$TREE/build/armcpu/libArmCpu.a" \
            "$TREE/.cache/fakeroot/usr/local/lib/kernel/libfirehose_kernel.a"; do
            [ -e "$f" ] || { echo "CHECK_ONLY missing: $f" >&2; exit 1; }
        done
        echo "CHECK_ONLY: tree archives present"
    else
        echo "CHECK_ONLY: tree not built yet; tree archive checks skipped (native pass will create them)"
    fi
    echo "CHECK_ONLY PASS: tools, kernelcache, profile and board are ready"
    exit 0
fi

# Always keep the previous candidate and, on failure, the diagnostic logs.
# A failed strict prelink must not look like a freshly produced kernel.macho.
collect() {
    [ -f "$OUT/kernel/kernel.macho" ] && cp "$OUT/kernel/kernel.macho" "$DEST/kernel.macho" || true
    [ -f "$OUT/kernel/kernel.json" ] && cp "$OUT/kernel/kernel.json" "$DEST/kernel.json" || true
    [ -f "$OUT/kernel/kernel.map.json" ] && cp "$OUT/kernel/kernel.map.json" "$DEST/kernel.map.json" || true
    [ -f "$OUT/kernel/kernel.failed.json" ] && cp "$OUT/kernel/kernel.failed.json" "$DEST/kernel.failed.json" || true
    [ -f "$OUT/logs/prelink.log" ] && cp "$OUT/logs/prelink.log" "$DEST/prelink.log" || true
    [ -d "$TREE/build/xnu/fileset-reference" ] && cp "$TREE"/build/xnu/fileset-reference/lto-*/lto-build.log "$DEST"/ 2>/dev/null || true
    (cd "$DEST" && for f in kernel.macho kernel.json kernel.map.json; do [ -f "$f" ] && shasum -a 256 "$f"; done > SHA256SUMS) || true
}
trap 'rc=$?; collect; exit $rc' EXIT

# Preserve the native-only candidate before the strict run overwrites it.
[ -f "$OUT/kernel/kernel.macho" ] && cp "$OUT/kernel/kernel.macho" "$DEST/kernel.macho.previous" || true
[ -f "$OUT/kernel/kernel.json" ] && cp "$OUT/kernel/kernel.json" "$DEST/kernel.json.previous" || true

echo "== configuration =="
python3 "$CORE/unixnu" defconfig "$CONFIG" -D . --os "$OS"

# First pass: build the native kernel and leave the XNU compile records and
# fakeroot SDK that build-fileset-release-reference.py consumes.
echo "== native pass =="
python3 "$CORE/unixnu" kernel -D . --os "$OS" --target DEBUG -j "${JOBS:-8}" \
    --kernelcache "$KERNELCACHE" --skip-prelink

echo "== fileset reference =="
[ -d "$TREE/build/xnu/ios-obj/EXPORT_HDRS/iokit" ] || {
    echo "native pass did not produce EXPORT_HDRS/iokit" >&2; exit 1;
}
[ -d "$TREE/refer/IOHIDFamily/HIDDriverKit" ] || {
    echo "IOHIDFamily/HIDDriverKit is missing" >&2; exit 1;
}
# Do not let an old native-only candidate masquerade as the strict result.
for name in kernel.macho kernel.json kernel.map.json; do
    if [ -f "$OUT/kernel/$name" ]; then
        mv "$OUT/kernel/$name" "$DEST/$name.native-only"
    fi
done
rm -f "$OUT/kernel/kernel.failed.json"
(cd "$TREE" && python3 scripts/build-fileset-release-reference.py --tree . --lto)
REF="$TREE/build/xnu/fileset-reference/mach.release.bcm2837.unstripped.noctf"
[ -s "$REF" ] || { echo "fileset reference not produced: $REF" >&2; exit 1; }
shasum -a 256 "$REF"

# The device profile carries --fileset-reference and --allow-missing. Do not
# override extra_args here: strict matching must use the reference.
echo "== strict prelink =="
set +e
python3 "$CORE/unixnu" kernel -D . --os "$OS" --target DEBUG -j "${JOBS:-8}" \
    --kernelcache "$KERNELCACHE"
rc=$?
set -e
collect

if [ "$rc" -ne 0 ]; then
    echo "strict prelink failed; diagnostics in $DEST" >&2
    exit "$rc"
fi
if [ -f "$OUT/kernel/kernel.failed.json" ]; then
    echo "strict prelink wrote kernel.failed.json; treating as failure" >&2
    exit 1
fi
python3 - "$OUT/kernel/kernel.json" <<'PY'
import json, sys
record = json.load(open(sys.argv[1]))
# A strict prelink record comes from kits/XnuPrelink/fileset_emit.py:write_candidate
# (:763-776): it carries candidate_written/allow_missing/stubbed, and it does NOT
# carry prelink_skipped or kernelcache_kexts_added -- those two belong to
# kernel.py:stage_native() (:301-305), the native-only path. Assert on the fields
# the strict path actually writes, plus its format, so a native-only record still
# fails loudly.
if record.get('format') != 'MH_FILESET':
    raise SystemExit(f'kernel.json is not a fileset record: format={record.get("format")!r}')
if record.get('candidate_written') is not True:
    raise SystemExit('kernel.json is not a strict prelink record: candidate_written')
if record.get('prelink_skipped') is True:
    raise SystemExit('kernel.json is the native-only record: prelink_skipped')
missing = sum(sum(t.values()) for t in (record.get('missing') or {}).values())
stubbed = sum(len(t) for t in (record.get('stubbed') or {}).values())
print(f'kernel.json: strict prelink OK  missing_sites={missing}  stubbed_functions={stubbed}  '
      f'allow_missing={record.get("allow_missing")}')
PY

echo "== result =="
cat "$DEST/kernel.json"
echo "artifacts: $DEST"
