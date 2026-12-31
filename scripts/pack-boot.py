# SPDX-License-Identifier: GPL-2.0-only
"""Build a TB-9707F Android v2 boot image and its matching ABL overlay table."""
import argparse
import gzip
import hashlib
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

PAGE = 4096


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


def aligned(size):
    return (size + PAGE - 1) // PAGE * PAGE


def pad(data):
    return data.ljust(aligned(len(data)), b'\0')


def prop(path, node, name, fmt='s'):
    return subprocess.check_output(['fdtget', '-t', fmt, path, node, name], text=True).strip()


def check_trees(base, overlay, work):
    for path in (base, overlay):
        data = path.read_bytes()
        require(data[:8] == struct.pack('>II', 0xd00dfeed, len(data)), 'Invalid FDT size or magic')
        require(prop(path, '/', 'model') == 'Lenovo Legion Y700 - TB-9707F', 'Wrong model')
        require(prop(path, '/', 'compatible') == 'lenovo,tb9707f qcom,sm8250', 'Wrong compatible')
    require(prop(base, '/memory', 'reg', 'x') == '0 0 0 0', 'Expected ABL memory placeholder')
    require(prop(base, '/__symbols__', 'soc') == '/soc', 'Missing soc symbol')
    require(prop(overlay, '/', 'qcom,board-id', 'x') == '10008 0', 'Wrong overlay board ID')
    merged = work / 'merged.dtb'
    subprocess.run(['fdtoverlay', '-i', base, '-o', merged, overlay], check=True)
    prop(merged, '/soc', 'lenovo,abl-dtbo-applied', 'x')


def make_table(args, work):
    table = args.dtbo_template.read_bytes()
    magic, total, *layout = struct.unpack_from('>8I', table)
    require(magic == 0xd7b7ab1e and layout == [32, 32, 1, 32, PAGE, 0], 'Expected one v0 entry')
    size, offset = struct.unpack_from('>II', table, 32)
    require(offset == PAGE and 0 < size <= total - PAGE and total <= len(table), 'Invalid entry')
    old = work / 'old.dtbo'
    old.write_bytes(table[offset:offset + size])
    require(prop(old, '/', 'qcom,board-id', 'x') == '10008 0', 'Wrong template board ID')
    blob = args.overlay.read_bytes()
    result = pad(bytearray(table[:64])) + pad(blob)
    require(len(result) <= 25165824, 'DTBO exceeds partition')
    struct.pack_into('>I', result, 4, len(result))
    struct.pack_into('>I', result, 32, len(blob))
    return result


def make_boot(args):
    with args.boot_template.open('rb') as template:
        head = bytearray(template.read(PAGE))
    require(len(head) == PAGE and head[:8] == b'ANDROID!', 'Invalid boot template')
    second, _, _, page, version = struct.unpack_from('<5I', head, 24)
    recovery, offset, header, _, address = struct.unpack_from('<IQIIQ', head, 1632)
    require((second, page, version) == (0, PAGE, 2), 'Expected boot v2 without second stage')
    require((recovery, offset, header, address) == (0, 0, 1660, 0x1f00000), 'Unsupported v2 layout')
    with args.image.open('rb', buffering=0) as image:
        require(image.read(60)[56:] == b'ARM\x64', 'Expected raw arm64 Image')
        image.seek(0)
        kernel = subprocess.check_output(['gzip', '-n', '-9', '-c'], stdin=image)
    ramdisk = args.ramdisk.read_bytes()
    require(gzip.decompress(ramdisk), 'Empty initramfs')
    dtb = args.base.read_bytes()
    cmdline = b'androidboot.hardware=qcom androidboot.usbcontroller=a600000.dwc3'
    if args.armada:
        cmdline += b' fbcon=rotate:1 msm.eviction_can_block=N'
    head[64:576] = cmdline.ljust(512, b'\0')
    head[608:1632] = bytes(1024)
    struct.pack_into('<I', head, 8, len(kernel))
    struct.pack_into('<I', head, 16, len(ramdisk))
    struct.pack_into('<I', head, 1648, len(dtb))
    image_id = hashlib.sha1()
    for part in (kernel, ramdisk, b'', b'', dtb):
        image_id.update(part)
        image_id.update(struct.pack('<I', len(part)))
    head[576:608] = image_id.digest().ljust(32, b'\0')
    result = head + pad(kernel) + pad(ramdisk) + pad(dtb)
    require(len(result) <= 100663296, 'Boot exceeds partition')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--armada', action='store_true',
                        help='Use landscape fbcon and nonblocking MSM eviction for Armada')
    for name in ('boot_template', 'dtbo_template', 'image', 'ramdisk', 'base', 'overlay', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    require(not args.output.exists(), 'Choose a new output directory for the pair')
    with TemporaryDirectory(dir=args.output.parent) as directory:
        work = Path(directory)
        check_trees(args.base, args.overlay, work)
        pair = work / 'pair'
        pair.mkdir()
        (pair / 'dtbo.img').write_bytes(make_table(args, work))
        (pair / 'boot.img').write_bytes(make_boot(args))
        pair.rename(args.output)


if __name__ == '__main__':
    main()
