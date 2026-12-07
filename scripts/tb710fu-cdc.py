#!/usr/bin/env python3
"""Host side of the TB710FU CDC recovery verbs (logdump / flash).

The kernel side is package/Tb710fuUsbCdc/CdcXnu.c:
  logdump [blocks]                -> text header, raw SHLOG001 bytes, text trailer
  flash <vendor_boot_a|vbmeta_a> <bytes> <crc32>
                                  -> text ready, raw image over bulk OUT, text result

Both streams are verified with zlib.crc32 (the kernel uses the same reflected
polynomial). Logdump writes the 32 MiB window to a file for read-sheng-log.py.
Flash never reboots by itself: flash both partitions, inspect the result, then
run `reboot`.
"""
import argparse
import re
import sys
import time
import zlib
from pathlib import Path

import serial

DEFAULT_PORT = '/dev/ttyACM0'
FLASH_CHUNK = 16 * 1024


def open_port(port):
    ser = serial.Serial(port, 115200, timeout=0.2, write_timeout=120, exclusive=True)
    ser.dtr = True
    ser.rts = True
    time.sleep(0.2)
    ser.reset_input_buffer()
    return ser


def read_line(ser, deadline):
    buf = bytearray()
    while time.monotonic() < deadline:
        char = ser.read(1)
        if not char:
            continue
        buf += char
        if char == b'\n':
            return bytes(buf)
    raise TimeoutError('timed out waiting for a line')


def read_exact(ser, size, deadline):
    out = bytearray()
    while len(out) < size:
        if time.monotonic() >= deadline:
            raise TimeoutError(f'timed out after {len(out)}/{size} bytes')
        chunk = ser.read(min(65536, size - len(out)))
        if chunk:
            out += chunk
    return bytes(out)


def wait_for(ser, needle, timeout, fail_markers=()):
    deadline = time.monotonic() + timeout
    while True:
        line = read_line(ser, deadline).decode('utf-8', 'replace').rstrip('\r\n')
        print('kernel:', line, file=sys.stderr)
        if needle in line:
            return line
        if any(marker in line for marker in fail_markers):
            raise RuntimeError(line)


def logdump(port, output, blocks):
    ser = open_port(port)
    try:
        command = 'logdump' if blocks is None else f'logdump {blocks}'
        ser.write((command + '\n').encode())
        header = wait_for(ser, 'LOGDUMP: begin bytes=', 60,
                          ('LOGDUMP: fail', 'LOGDUMP: unavailable',
                           'LOGDUMP: blocks must', 'LOGDUMP: buffer'))
        match = re.search(r'LOGDUMP: begin bytes=(\d+)', header)
        if not match:
            raise RuntimeError(f'bad header: {header}')
        size = int(match.group(1))
        print(f'reading {size} bytes', file=sys.stderr)
        data = read_exact(ser, size, time.monotonic() + 300)
        trailer = wait_for(ser, 'LOGDUMP: end', 60, ('LOGDUMP: fail',))
        match = re.search(r'crc=([0-9a-fA-F]{8}).*dropped=(\d+)', trailer)
        if not match:
            raise RuntimeError(f'bad trailer: {trailer}')
        crc, dropped = int(match.group(1), 16), int(match.group(2))
        actual = zlib.crc32(data) & 0xffffffff
        if actual != crc:
            raise RuntimeError(f'crc mismatch: host {actual:08x} kernel {crc:08x}')
        if dropped:
            raise RuntimeError(f'kernel log ring dropped {dropped} bytes')
        Path(output).write_bytes(data)
        print(f'wrote {output} ({len(data)} bytes, crc {crc:08x})')
    finally:
        ser.close()


def flash(port, name, image):
    data = Path(image).read_bytes()
    crc = zlib.crc32(data) & 0xffffffff
    ser = open_port(port)
    try:
        ser.write(f'flash {name} {len(data)} {crc:08x}\n'.encode())
        wait_for(ser, 'FLASH: ready', 60,
                 ('FLASH: fail', 'FLASH: usage', 'FLASH: open', 'FLASH: size',
                  'FLASH: unavailable', 'FLASH: buffer'))
        offset = 0
        next_report = 0
        while offset < len(data):
            end = min(offset + FLASH_CHUNK, len(data))
            ser.write(data[offset:end])
            ser.flush()
            offset = end
            if offset >= next_report:
                print(f'sent {offset}/{len(data)}', file=sys.stderr)
                next_report += 8 * 1024 * 1024
        result = wait_for(ser, 'FLASH: ok', 300,
                          ('FLASH: fail', 'FLASH: usage', 'FLASH: open',
                           'FLASH: size', 'FLASH: unavailable', 'FLASH: buffer'))
        print(result)
    finally:
        ser.close()


def reboot(port):
    ser = open_port(port)
    try:
        ser.write(b'reboot\n')
        ser.flush()
        time.sleep(0.5)
    finally:
        ser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default=DEFAULT_PORT)
    sub = parser.add_subparsers(dest='command', required=True)

    dump = sub.add_parser('logdump', help='read the persistent SHLOG001 window')
    dump.add_argument('-o', '--output', default='/tmp/tb710fu-log.img')
    dump.add_argument('--blocks', type=int, default=None, help='1..8192 (default: all)')

    write = sub.add_parser('flash', help='write a signed boot partition image')
    write.add_argument('name', choices=('vendor_boot_a', 'vbmeta_a'))
    write.add_argument('image')

    sub.add_parser('reboot', help='reset the device after flashing')

    args = parser.parse_args()
    if args.command == 'logdump':
        logdump(args.port, args.output, args.blocks)
    elif args.command == 'flash':
        flash(args.port, args.name, args.image)
    else:
        reboot(args.port)


if __name__ == '__main__':
    main()
