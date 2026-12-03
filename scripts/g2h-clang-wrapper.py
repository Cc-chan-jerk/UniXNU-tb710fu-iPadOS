#!/usr/bin/env python3
"""Build-side clang wrapper for G2-H on Linux.

UniXNU's Linux kernel environment hardcodes DARWIN_TRIPLE=arm64-apple-ios17.0,
while the iPadOS 27 profile compiles with -mios-version-min=27.0. The archive
builders replay compile records that contain the older target, and clang-24
treats the override as -Werror. This wrapper drops any incoming -target option
and selects the profile's ios27 target once. It calls the real clang-24 built
by scripts/linux/setup-toolchain.py; it does not change XNU sources or assertions.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.environ.get("UNIXNU_G2H_REAL_CLANG", "/opt/unixnu-linux/llvm/bin/clang-24.real")
TARGET = "arm64e-apple-ios27.0"


def main() -> None:
    args = []
    skip_next = False
    for arg in sys.argv[1:]:
        if skip_next:
            skip_next = False
            continue
        if arg in ("-target", "--target"):
            skip_next = True
            continue
        if arg.startswith("--target=") or arg.startswith("-target="):
            continue
        args.append(arg)
    mode = ["--driver-mode=g++"] if os.path.basename(sys.argv[0]).endswith("++") else []
    os.execv(REAL, [REAL] + mode + ["-target", TARGET] + args)


if __name__ == "__main__":
    main()
