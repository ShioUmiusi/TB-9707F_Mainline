# TB-9707F mainline kernel

[中文](README.md) | [English](README.en.md)

Lenovo Legion Y700 (2022), TB-9707F, SM8250-AC. Mainline Linux 7.3.

## Contents

| Path | Content |
|---|---|
| `patches/` | patch series, applied in order on v7.3; single source of truth |
| `dts/` | board device tree (`sm8250-lenovo-tb9707f.dts`, `.dtsi`) |
| `config/y700.config` | board config fragment, merged over `defconfig` |
| `scripts/build.sh` | config + DTB + `Image` |
| `scripts/pack-boot.sh` | flashable `boot.img` |
| `docs/` | bring-up notes, hardware facts |

## Build

Requirements: `aarch64-linux-gnu-` toolchain, `bc`, `bison`, `flex`, `libssl-dev`, `dtc`, a v7.3 tree.

```sh
git clone https://github.com/ShioUmiusi/TB-9707F_Mainline kernel && cd kernel
git clone --depth 1 -b v7.3 https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git tree
cd tree && git am ../patches/*.patch && cp ../dts/sm8250-lenovo-tb9707f.* arch/arm64/boot/dts/qcom/
../scripts/build.sh
```

Outputs: `build/arch/arm64/boot/Image`, `build/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb`.

The DTB is linked into the kernel image (patch 0004); ABL does not accept a mainline DT.

## Flash

```sh
scripts/pack-boot.sh <stock boot.img> build/arch/arm64/boot/Image <initramfs.cpio.gz> out/boot.img
fastboot --set-active=a && fastboot flash boot_a out/boot.img && fastboot reboot
```

Back up the stock `boot_a` before flashing.

## Status

| Subsystem | State |
|---|---|
| Display 1600x2560@120, DSI, backlight | works |
| Touch (NT36523) | works |
| GPU (Adreno 650, Turnip) | works |
| Hardware video decode | works |
| Audio: speakers, jack, microphone | works |
| Haptics (2x AW8697) | works |
| Wi-Fi, Bluetooth | works |
| Sensors (SLPI via fastrpc) | works |
| Thermal zones, fuel gauge, UFS, SD card, USB OTG host | works |
| Rear camera OV13B10 + GT9768 VCM | development tree only, not in this repo |
| Front camera S5K4H7 | no driver |
| SMB1396 charge pump | no driver; charging capped at ~9 V / 1 A |

## Disclaimer

- Unofficial project. Not affiliated with or endorsed by Lenovo or Qualcomm.
- Flashing a non-stock kernel voids the warranty and can leave the device unbootable or lose data.
- Provided as is, without warranty of any kind. Use at your own risk.
- Check your local law and warranty terms before flashing, and keep a restorable stock image.
- Prerequisite: an unlocked bootloader (unlocking wipes the device, may void the warranty, and needs an unlock file requested from the vendor's service). Do not flash a locked device.

## Acknowledgements
- [Cirrus CS35L45 driver](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/sound/soc/codecs/cs35l45.c)
- [linux-msm/hexagonrpc](https://github.com/linux-msm/hexagonrpc), [linux-msm/qbootctl](https://github.com/linux-msm/qbootctl)
- [sm8250-xiaomi-elish-common.dtsi](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/arch/arm64/boot/dts/qcom/sm8250-xiaomi-elish-common.dtsi): board parameter comparison
- [armada-os](https://github.com/armada-os/armada): game session components

## License

Kernel code and device trees: GPL-2.0-only. See `LICENSE.md`.
