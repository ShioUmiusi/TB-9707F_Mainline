#!/bin/sh
# Build a bootable image for the Lenovo Legion Y700 (TB-9707F).
#
# Usage:
#   scripts/build.sh [--config-only] [--dtb-only] [--jobs N]
#
# Run from the kernel tree root, after applying patches/ and copying dts/:
#   git checkout v7.3 && git am /path/to/patches/*.patch
#   cp /path/to/repo/dts/sm8250-lenovo-tb9707f.* arch/arm64/boot/dts/qcom/
#   scripts/build.sh
#
# (When the whole repository is the kernel tree, build.sh finds dts/ itself.)
#
# Outputs:
#   $O/arch/arm64/boot/Image           raw kernel
#   $O/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb
#
# The device tree is linked into the image, so the DTB has to be copied to
# arch/arm64/kernel/y700-dtb.dtb before the kernel is built. That step is why
# a plain "make Image" is not enough.

set -eu

KDIR=$(cd "$(dirname "$0")/.." && pwd)
CONFIG=${CONFIG:-config/y700.config}
OUT=${OUT:-build}
JOBS=${JOBS:-$(nproc)}
CROSS=${CROSS_COMPILE:-aarch64-linux-gnu-}
DTB_REL=arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb
DTB_TARGET=qcom/sm8250-lenovo-tb9707f.dtb

# Where the board's own dts/dtsi live. Defaults to ./dts next to this script;
# override when scripts/ is copied into a kernel tree that has no dts/ of its own.
SRCDIR=${SRCDIR:-$(cd "$(dirname "$0")/.." && pwd)}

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
	if [ -f "$CONFIG" ]; then
		KCONFIG_CONFIG="$OUT/.config" scripts/kconfig/merge_config.sh -m \
			-O "$OUT" "$OUT/.config" "$CONFIG"
	fi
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

# 3. Copy it where y700_dtb.S looks for it. The path in .incbin is relative to
#    the build directory ($O), not to the source tree -- that is the same rule
#    upstream's vdso-wrap.S follows with its generated vdso.so.
echo "==> $OUT/arch/arm64/kernel/y700-dtb.dtb"
mkdir -p "$OUT/arch/arm64/kernel"
cp "$OUT/$DTB_REL" "$OUT/arch/arm64/kernel/y700-dtb.dtb"

# 4. Drop the stale wrapper object. .incbin does not create a dependency, so
#    make has no reason to reassemble y700_dtb.S when the blob changes -- and
#    without this the image silently keeps the previous device tree.
rm -f "$OUT/arch/arm64/kernel/y700_dtb.o"

[ "$MODE" = dtb ] && { echo "==> $OUT/$DTB_REL"; exit 0; }

# 5. Kernel.
echo "==> Image"
make $make_args -j"$JOBS" Image </dev/null

echo
echo "==> $OUT/arch/arm64/boot/Image"
ls -l "$OUT/arch/arm64/boot/Image"
echo "==> $OUT/$DTB_REL"
ls -l "$OUT/$DTB_REL"
