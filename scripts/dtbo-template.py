# SPDX-License-Identifier: GPL-2.0-only
"""Select the unique TB-9707F board overlay from a stock v0 DTBO table."""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile

PAGE = 4096
MAGIC = 0xd7b7ab1e


def extract(table):
    magic, total, header, stride, count, start, page, version = struct.unpack_from('>8I', table)
    if (magic, header, stride, start, page, version) != (MAGIC, 32, 32, 32, PAGE, 0):
        raise ValueError('unsupported stock table')
    end = start + count * stride
    if not 0 < count or not end <= total <= len(table):
        raise ValueError('invalid table bounds')
    matches = []
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'entry.dtbo'
        for index in range(count):
            pos = start + index * stride
            size, offset = struct.unpack_from('>2I', table, pos)
            if offset < end or size < 40 or offset + size > total:
                raise ValueError(f'invalid entry {index}')
            blob = table[offset:offset + size]
            if blob[:8] != struct.pack('>2I', 0xd00dfeed, size):
                raise ValueError(f'invalid FDT {index}')
            path.write_bytes(blob)
            board = subprocess.check_output(
                ['fdtget', '-t', 'x', path, '/', 'qcom,board-id'], text=True).strip()
            if board == '10008 0':
                matches.append((index, table[pos+8:pos+stride], blob))
    if len(matches) != 1:
        raise ValueError(f'expected one 0x10008 0 match, found {len(matches)}')
    index, metadata, blob = matches[0]
    length = PAGE + (len(blob) + PAGE - 1) // PAGE * PAGE
    header = struct.pack('>10I', MAGIC, length, 32, 32, 1, 32, PAGE, 0, len(blob), PAGE)
    return index, ((header + metadata).ljust(PAGE, b'\0') + blob).ljust(length, b'\0')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stock', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        index, data = extract(args.stock.read_bytes())
        with args.output.open('xb') as out:
            out.write(data)
        print(f'selected entry {index} (zero-based), board 0x10008 0')
    except (ValueError, OSError, struct.error, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')
