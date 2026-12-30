#!/bin/bash
# Run from the port repository with the patched linux/ tree.
set -euo pipefail
export CONFIG="$PWD/config/y700.config" KDIR="$PWD/linux" OUT=build
export KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=tb9707f
KBUILD_BUILD_TIMESTAMP=$(git log -1 --format=%cD)
export KBUILD_BUILD_TIMESTAMP
bash scripts/build.sh
b="$KDIR/$OUT"
test "$(cat "$b/include/config/kernel.release")" = 7.3.0
python3 tests/release.py "$b"
mkdir dist
cp "$b/arch/arm64/boot/Image" "$b/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb" "$b/board.dtbo" dist/
cp "$b/.config" dist/kernel.config
printf 'profile=builtin\nport=%s\nlinux=%s\n' "$(git rev-parse HEAD)" "$(git -C linux rev-parse v7.3^{commit})" > dist/build.txt
(cd dist && sha256sum * > SHA256SUMS && sha256sum -c SHA256SUMS)
