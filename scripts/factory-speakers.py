# SPDX-License-Identifier: GPL-2.0-only
"""Install calibration from this tablet's unmounted ext4 persist partition."""
import argparse
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile


def calibration(source):
    def value(name):
        raw = subprocess.check_output(
            ['debugfs', '-R', 'cat /audio/' + name, source])
        # debugfs can return success for a missing file.
        if not re.fullmatch(rb'0|[1-9][0-9]{0,9}', raw):
            raise ValueError(f'missing or invalid /audio/{name}')
        return int(raw)

    data = bytearray(b'Y7C1')
    for side in (1, 2):
        r = value(f'spk_{side}_cal_r')
        ambient = value(f'spk_{side}_ambient')
        if not 0 < r < 0x7fffffff or ambient > 0x7fffffff:
            raise ValueError(f'out of range on SPK{side}')
        data.extend(struct.pack('>4I', r, 1, r + 1, ambient))
    return data


def install(directory, data):
    directory.mkdir(parents=True, exist_ok=True)
    dest = directory / 'tb9707f-speakers.bin'
    # Publish only complete files. link() cannot replace a concurrent winner.
    with tempfile.NamedTemporaryFile(dir=directory) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
        try:
            os.link(tmp.name, dest)
        except FileExistsError:
            if dest.is_symlink() or not dest.is_file():
                raise ValueError(f'unsafe destination: {dest}')
            old = dest.read_bytes()
            if old == data:
                return 'unchanged'
            if (len(old) == 228 and old[:36] == data and
                    all(old[i:i+4] == b'\0\0\0\x18' for i in (36, 132))):
                return 'unchanged (matching calibration, scene contents unverified)'
            raise ValueError(f'conflicting or invalid file left intact: {dest}')
    return 'installed'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--persist', type=Path,
                        default=Path('/dev/disk/by-partlabel/persist'))
    parser.add_argument('--output-dir', type=Path,
                        default=Path('/lib/firmware/cirrus'))
    args = parser.parse_args()
    try:
        print(install(args.output_dir, calibration(args.persist)))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')
