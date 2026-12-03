#!/usr/bin/env python3
"""Prepare pinned public headers for storage, IOKit graphics and HIDDriverKit.

The device script overrides the framework copy in the resolved tree. It keeps
the pinned-source checks and generated-include replacement intact, and adds
the genuine Apple public inputs this Linux host needs:
  * IOKit/graphics/IOGraphicsTypes.h, included by IOHIDTypes.h;
  * HIDDriverKit headers generated from the pinned IOHIDFamily .iig sources.

The generated HIDDriverKit implementation files stay in the build tree and are
hashed into headers.json; no declaration is hand-written or stubbed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LEGACY_REVISION = 'e45fbe30a7879e0b16e26dddb78538f1b00e0bff'
IOHID_REVISION = 'e31e90a24c27ad6cbe981650d12a1a4124065b03'
GRAPHICS_SOURCE = ROOT / 'scripts/headers/IOKit/graphics/IOGraphicsTypes.h'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pinned_source(source, revision):
    """Require the explicit source commit and unmodified tracked inputs."""
    actual = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    if len(revision) != 40 or actual != revision:
        raise SystemExit(f'{source}: expected full commit {revision}, found {actual}')
    dirty = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=all'], text=True)
    if dirty:
        raise SystemExit(f'{source}: source checkout must be clean')
    return actual


def prepare_hiddriverkit(include, out):
    """Generate HIDDriverKit headers from the profile's pinned IOHIDFamily feed."""
    source = ROOT / 'refer/IOHIDFamily'
    revision = os.environ.get('UNIXNU_IOHIDFAMILY_COMMIT', IOHID_REVISION)
    pinned_source(source, revision)
    destination = include / 'HIDDriverKit'
    destination.mkdir(parents=True, exist_ok=True)
    for path in sorted((source / 'IOHIDFamily').glob('*.h')):
        shutil.copyfile(path, destination / path.name)
    sdk = Path(subprocess.check_output(['xcrun', '--sdk', 'driverkit', '--show-sdk-path'], text=True).strip())
    # Kernel.framework is not part of every DriverKit SDK. Xcode keeps the
    # kernel headers in the iPhoneOS or macOS SDK; accept all known layouts.
    candidates = [
        sdk / 'System/DriverKit/System/Library/Frameworks/Kernel.framework/Versions/A/Headers',
        sdk / 'System/Library/Frameworks/Kernel.framework/Versions/A/Headers',
        sdk / 'System/Library/Frameworks/Kernel.framework/Headers',
    ]
    for sdk_name in ('iphoneos', 'macosx'):
        try:
            other = Path(subprocess.check_output(['xcrun', '--sdk', sdk_name, '--show-sdk-path'],
                                                  text=True).strip())
        except subprocess.CalledProcessError:
            continue
        candidates += [
            other / 'System/Library/Frameworks/Kernel.framework/Versions/A/Headers',
            other / 'System/Library/Frameworks/Kernel.framework/Headers',
        ]
    kernel_headers = next((path for path in candidates if path.is_dir()), None)
    kernel_includes = [kernel_headers] if kernel_headers else []
    if not kernel_includes:
        # Xcode 26.6's DriverKit SDK has no Kernel.framework. The bootstrap
        # pass exports the same kernel headers into EXPORT_HDRS; use those
        # include roots rather than failing the archive build.
        exported = ROOT / 'build/xnu/ios-obj/EXPORT_HDRS'
        kernel_includes = [exported / name for name in ('iokit', 'osfmk', 'bsd', 'libkern')
                           if (exported / name).is_dir()]
    if not kernel_includes:
        raise SystemExit('Kernel headers missing; checked SDKs and ' +
                         str(ROOT / 'build/xnu/ios-obj/EXPORT_HDRS'))
    generated = out / 'hid-driverkit-generated'
    generated.mkdir(parents=True, exist_ok=True)
    records = {}
    for definition in sorted((source / 'HIDDriverKit').glob('*.iig')):
        stem = definition.stem
        header = destination / (stem + '.h')
        implementation = generated / (stem + '.iig.cpp')
        includes = [str(include)] + [str(path) for path in kernel_includes]
        command = ['xcrun', 'iig', '--def', str(definition), '--header', str(header),
                   '--impl', str(implementation), '--']
        for path in includes:
            command += ['-I', path]
        command += ['-x', 'c++', '-std=gnu++17', '-fno-exceptions', '-fno-rtti',
                    '-D__IIG=1', '-DPLATFORM_DriverKit=1', '-isysroot', str(sdk),
                    '-iframework', str(sdk / 'System/DriverKit/System/Library/Frameworks'),
                    '-idirafter', str(sdk / 'System/DriverKit/usr/include')]
        (generated / (stem + '.command.json')).write_text(json.dumps(command, indent=2) + '\n')
        result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (generated / (stem + '.log')).write_text(result.stdout)
        if result.returncode:
            raise SystemExit(f'{stem}: iig generation failed\n{result.stdout[-5000:]}')
        records[stem] = {'header_sha256': sha(header), 'implementation_sha256': sha(implementation),
                         'definition_sha256': sha(definition)}
    return {'source': str(source.resolve()), 'source_revision': revision, 'sdk': str(sdk),
            'generated': records}


def prepare(source, revision, out):
    pinned_source(source, revision)
    sdk = Path(subprocess.check_output(['xcrun', '--sdk', 'macosx', '--show-sdk-path'], text=True).strip())
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='headers-', dir=out) as temporary:
        include = Path(temporary) / 'include'
        headers = include / 'IOKit/storage'
        headers.mkdir(parents=True)
        copied = {}
        for path in sorted(source.glob('*.h')):
            target = headers / path.name
            shutil.copyfile(path, target)
            copied[path.name] = hashlib.sha256(target.read_bytes()).hexdigest()
        if not copied:
            raise SystemExit(f'{source}: no public IOStorageFamily headers')
        target = include / 'TargetConditionals.h'
        shutil.copyfile(sdk / 'usr/include/TargetConditionals.h', target)
        if not GRAPHICS_SOURCE.is_file():
            raise SystemExit(f'Apple public header missing: {GRAPHICS_SOURCE}')
        graphics = include / 'IOKit/graphics/IOGraphicsTypes.h'
        graphics.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(GRAPHICS_SOURCE, graphics)
        hid = prepare_hiddriverkit(include, out)
        report = dict(source=str(source.resolve()), source_revision=revision, headers=copied,
                      sdk=str(sdk), target_conditionals_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                      graphics_types_sha256=hashlib.sha256(graphics.read_bytes()).hexdigest(),
                      hiddriverkit=hid, qualification=False)
        # Only replace this builder's generated include tree after all inputs validate.
        if (out / 'include').exists():
            shutil.rmtree(out / 'include')
        shutil.move(str(include), out / 'include')
    (out / 'headers.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'refer/IOStorageFamily')
    parser.add_argument('--revision', default=os.environ.get('UNIXNU_IOSTORAGEFAMILY_COMMIT', LEGACY_REVISION))
    parser.add_argument('--output', type=Path, default=ROOT / 'build/storage-abi')
    args = parser.parse_args()
    report = prepare(args.source.resolve(), args.revision, args.output.resolve())
    print(f'PASS: {len(report["headers"])} public IOStorageFamily headers prepared at {report["source_revision"]}')


if __name__ == '__main__':
    main()
