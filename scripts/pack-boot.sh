#!/bin/sh
# Pack a flashable boot.img for the Lenovo Legion Y700 (TB-9707F).
#
# Usage:
#   scripts/pack-boot.sh <skeleton.img> <Image> <initramfs.cpio.gz> <out.img>
#
# All four arguments are required. There is no sane default for the skeleton:
# ABL validates the boot image header, and the header carries the kernel and
# ramdisk load addresses plus the cmdline. Copying those from a boot.img that
# is known to work on this board is the only reliable way.
#
# The mainline device tree is NOT appended here. Patch 0004 links it into the
# kernel image instead, because ABL refuses to boot a mainline DT. Whatever
# trailing data the skeleton carries is preserved verbatim.

set -eu

if [ $# -ne 4 ]; then
	sed -n '2,16p' "$0"
	exit 2
fi

SKELETON=$1
IMAGE=$2
INITRD=$3
OUT=$4

for f in "$SKELETON" "$IMAGE" "$INITRD"; do
	[ -f "$f" ] || { echo "missing: $f" >&2; exit 1; }
done

python3 - "$SKELETON" "$IMAGE" "$INITRD" "$OUT" <<'PY'
import struct
import sys

skeleton, image, initrd, out = sys.argv[1:5]

sk = open(skeleton, 'rb').read()
if sk[:8] != b'ANDROID!':
	sys.exit(f'{skeleton}: not a legacy Android boot image')

page = struct.unpack_from('<I', sk, 36)[0]
if page not in (2048, 4096):
	sys.exit(f'{skeleton}: unexpected page size {page}')

old_ks = struct.unpack_from('<I', sk, 8)[0]
old_rs = struct.unpack_from('<I', sk, 16)[0]

kernel = open(image, 'rb').read()
ramdisk = open(initrd, 'rb').read()


def pages(n):
	return (n + page - 1) // page * page


# Everything the skeleton carries after its own kernel and ramdisk. On this
# board that is a 538082-byte DTB (md5 8dc31503ce58895bca0815ee2a58547d)
# padded to 540672 bytes. The header does not declare it, so it cannot be
# located from the dtb_size field -- it is simply whatever is left.
tail_off = page + pages(old_ks) + pages(old_rs)
tail = sk[tail_off:]

# Copy the skeleton's header page verbatim apart from the two size fields.
# Everything else in it -- cmdline, load addresses, name, tags -- is board
# specific and must not be regenerated.
head = bytearray(sk[8:page])
struct.pack_into('<I', head, 0, len(kernel))
struct.pack_into('<I', head, 8, len(ramdisk))

buf = bytearray(b'ANDROID!') + head
buf += kernel + b'\x00' * (pages(len(kernel)) - len(kernel))
buf += ramdisk + b'\x00' * (pages(len(ramdisk)) - len(ramdisk))
buf += tail

open(out, 'wb').write(buf)

# cmdline sits at offset 64 in the header, i.e. 56 inside head.
cmdline = bytes(head[56:56 + 512]).split(b'\x00')[0].decode('ascii', 'replace')
print(f'{out}: kernel {len(kernel)} ramdisk {len(ramdisk)} page {page} '
      f'tail {len(tail)} total {len(buf)}')
print(f'  cmdline: {cmdline}')

if 'console=ttyGS0' not in cmdline:
	print('  WARNING: console=ttyGS0 is not in the cmdline; there will be no '
	      'serial console after earlycon hands over', file=sys.stderr)
if not tail:
	print('  WARNING: skeleton had no trailing data; the vendor DTB ABL needs '
	      'may be missing', file=sys.stderr)
PY
