#!/bin/sh
# Build a bootable image for the Lenovo Legion Y700 (TB-9707F).
#
# Usage:
#   scripts/build.sh [--config-only] [--dtb-only] [--jobs N]
#
# Run from the patched Linux source root. Paths default to the port
# repository containing this script. KDIR can point to a separate Linux tree.
# Outputs: build/arch/arm64/boot/Image, the board DTB under dts/qcom/,
# and build/board.dtbo for the matching ABL overlay table.

set -eu

SRCDIR=$(cd "${SRCDIR:-$(dirname "$0")/..}" && pwd)
KDIR=$(cd "${KDIR:-.}" && pwd)
CONFIG=$(realpath "${CONFIG:-$SRCDIR/config/y700.config}")
[ -f "$CONFIG" ] || { echo "Missing configuration: $CONFIG" >&2; exit 1; }
OUT=${OUT:-build}
JOBS=${JOBS:-$(nproc)}
CROSS=${CROSS_COMPILE:-aarch64-linux-gnu-}
DTB_REL=arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb
DTB_TARGET=qcom/sm8250-lenovo-tb9707f.dtb

MODE=build
while [ $# -gt 0 ]; do
	case "$1" in
	--config-only) MODE=config ;;
	--dtb-only)    MODE=dtb ;;
	--jobs)        JOBS=$2; shift ;;
	-h|--help)     sed -n '2,18p' "$0"; exit 0 ;;
	*)             echo "unknown option: $1" >&2; exit 2 ;;
	esac
	shift
done

cd "$KDIR"
[ -f arch/arm64/Makefile ] || { echo "Use the Linux source root or set KDIR" >&2; exit 1; }

make_args="ARCH=arm64 CROSS_COMPILE=$CROSS O=$KDIR/$OUT"

# Pin the release string. scripts/setlocalversion appends -g<sha>-dirty whenever
# the tree is a git checkout, and the rootfs indexes modules under plain 7.3.0,
# so an unpinned build produces a kernel that cannot load a single module.
make_args="$make_args LOCALVERSION="

# 1. Config. defconfig plus the board fragment. merge_config.sh insists the
#    base file exists, and it must be the one in the output directory.
if [ "$MODE" = build ] || [ "$MODE" = config ]; then
	echo "==> defconfig + $CONFIG"
	make $make_args defconfig </dev/null
	KCONFIG_CONFIG="$OUT/.config" scripts/kconfig/merge_config.sh -m \
			-O "$OUT" "$OUT/.config" "$CONFIG"
	# olddefconfig without </dev/null hangs on any newly introduced symbol.
	make $make_args olddefconfig </dev/null
	[ "$MODE" = config ] && { echo "==> $OUT/.config"; exit 0; }
fi

# 2. Device tree.
#
# The board's own dts/dtsi are not in patches/ -- upstream has no such file, so
# there is nothing to patch. They live in dts/ and get copied in here. Everything
# upstream already carries (sm8250.dtsi, pm8150l.dtsi, pm8150b.dtsi) still comes
# from patches/, because those are real changes to files someone else owns.
echo "==> dts/ (board dts + dtsi)"
if [ -d "$SRCDIR/dts" ]; then
	cp "$SRCDIR"/dts/sm8250-lenovo-tb9707f.dts \
	   "$SRCDIR"/dts/sm8250-lenovo-tb9707f.dtsi \
	   "$SRCDIR"/dts/s5k4h7.dtsi \
	   arch/arm64/boot/dts/qcom/
fi

echo "==> $DTB_REL"
make $make_args -j"$JOBS" "$DTB_TARGET" </dev/null

# ABL applies the overlay to the symbol-bearing DTB from boot.img.
"$OUT/scripts/dtc/dtc" -@ -I dts -O dtb -o "$OUT/board.dtbo" "$SRCDIR/dts/board.dtso"

[ "$MODE" = dtb ] && { echo "==> $OUT/$DTB_REL"; exit 0; }

# 3. Kernel.
echo "==> Image"
make $make_args -j"$JOBS" Image </dev/null

echo
echo "==> $OUT/arch/arm64/boot/Image"
ls -l "$OUT/arch/arm64/boot/Image"
echo "==> $OUT/$DTB_REL"
ls -l "$OUT/$DTB_REL"
