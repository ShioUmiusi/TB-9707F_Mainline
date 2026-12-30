#!/bin/bash
# Run from the port repository with the patched linux/ tree.
set -euo pipefail
case "${1:-}" in y700|y700-builtin) ;; *) exit 2 ;; esac
export CONFIG="$PWD/config/$1.config" KDIR="$PWD/linux" OUT=build
export KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=tb9707f
KBUILD_BUILD_TIMESTAMP=$(git log -1 --format=%cD)
export KBUILD_BUILD_TIMESTAMP
bash scripts/build.sh
b="$KDIR/$OUT"
test "$(cat "$b/include/config/kernel.release")" = 7.3.0
python3 tests/release.py "$1" "$b"
mkdir dist
cp "$b/arch/arm64/boot/Image" "$b/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb" "$b/board.dtbo" dist/
cp "$b/.config" dist/kernel.config
if [[ $1 == y700 ]]; then
    args=(-C "$KDIR" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- O=build LOCALVERSION= -j"$(nproc)")
    make "${args[@]}" modules
    make "${args[@]}" INSTALL_MOD_PATH="$PWD/modules" INSTALL_MOD_STRIP=1 modules_install
    test -d modules/lib/modules/7.3.0
    tar --exclude=lib/modules/7.3.0/build --exclude=lib/modules/7.3.0/source -C modules --zstd -cf dist/modules.tar.zst lib
fi
printf 'profile=%s\nport=%s\nlinux=%s\n' "$1" "$(git rev-parse HEAD)" "$(git -C linux rev-parse v7.3^{commit})" > dist/build.txt
(cd dist && sha256sum * > SHA256SUMS && sha256sum -c SHA256SUMS)
