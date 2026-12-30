# TB-9707F Mainline Linux

[中文](README.md) | [English](README.en.md)

Mainline Linux 7.3 kernel port for the **Lenovo Legion Y700 (2022, model `TB-9707F`, Qualcomm SM8250-AC / Snapdragon 870)**.

> [!WARNING]
> **Back up the entire original `persist` partition before flashing.** This project relies on the calibration data unique to your device. Keep the backup off the device. Never erase this partition or overwrite it with a backup from another device.

> [!WARNING]
> **Status: work in progress.** This repository ships a patch series on top of upstream `torvalds/linux v7.3`, the board device tree, and a kernel config fragment — not a monolithic kernel fork. It assumes no specific distribution or desktop environment.

Companion userspace platform files and Ubuntu 26.04 rootfs scripts live in [TB-9707F_Ubuntu](https://github.com/ShioUmiusi/TB-9707F_Ubuntu).

## Layout

| Path | Contents |
|---|---|
| `patches/` | 70 patches (`0001`, `0002`, `0003`, `0005`–`0014`, `0016`–`0018`, `0020`–`0073`) applied in order on Linux `v7.3` |
| `dts/` | Board device tree (`sm8250-lenovo-tb9707f.dts`, `.dtsi`, `s5k4h7.dtsi`); see [dts/README.md](dts/README.md) |
| `config/y700.config` | Board config fragment merged on top of `arm64 defconfig` |
| `scripts/build.sh` | Merges config and builds the base DTB, overlay and kernel image |
| `scripts/pack-boot.sh` | Packs paired Android `boot.img` + `dtbo.img` |
| `docs/` | Hardware reference ([hardware.md](docs/hardware.md)) and bring-up root causes ([bringup.md](docs/bringup.md)) |

## Hardware Status

Features are listed as working only after verification on hardware:

| Subsystem | Status | Notes |
|---|---|---|
| Display (1600×2560@120Hz, dual-DSI C-PHY, backlight) | Works | NT36523 panel + KTZ8866 backlight, including 7nm bonded C-PHY sync and dual-DSI command broadcast (`0055`) |
| Touch & stylus (NT36523 TDDI) | Works | Deferred `.panel_enabled` init via DRM `panel_follower` |
| GPU (Adreno 650 / Turnip) | Works | ACD / DDR / GMU (305–670 MHz) |
| Video decode (`qcom-iris` V4L2) | Works | H.264 4K60 verified (`qcom-venus` disabled) |
| Audio (2× CS35L45 speakers, WCD9385 3.5 mm jack, dual-mic) | Works | Protected 24-bit / 48 kHz speaker playback, full-duplex audio, jack hotplug and recovery after suspend or ADSP restart. |
| USB-C / USB 3.0 (device/host, orientation, suspend) | Works | NB7VPQ904M EQ and system sleep PM |
| USB-C video output (DP Alt Mode / HDMI docks) | Works | 2-lane HBR2 + USB 3.0 concurrent (Pin Assignment D, 1080p@120Hz) |
| USB-PD passthrough (`PR_SWAP`, `sink + host`) | Works | Verified with 100W PD HDMI dock (12V) and gamepad PD passthrough |
| Haptics (2× AW8697), Game Mode slide switch | Works | Physical vibration confirmed on Armada. |
| Wi-Fi (QCA6391 / `ath11k`), Bluetooth (`hci_qca`) | Works | — |
| Sensors (SLPI / FastRPC), 7 board thermal zones, fuel gauge, UFS, microSD | Works | — |
| System suspend (`s2idle`) | Works | RTC and power-key resume with automatic USB / touch / Wi-Fi recovery |
| Cameras (rear OV13B10 + GT9768, front S5K4H7) | Works | Front and rear preview, rear autofocus and four-way rotation tested. Rotation in GNOME Snapshot uses the Ubuntu integration patch. |
| Charge pump (SMB1396) | Not supported | Work in progress |

Games and G3 controller input have been tested on Armada. Compatibility varies by title and runtime. Advanced ISP processing is tracked in libcamera.

## Known Issues

- **Rear camera timing** — The reported 74.5 fps timing has no observed impact on normal use.
- **SLPI SSR on suspend resume**: Resuming from `s2idle` can trigger a `sensor_process` fatal error on SLPI (`5c00000.remoteproc`), which remoteproc SSR recovers automatically without interrupting the rest of the system.
- **Video**: Chromium VA playback requires matching userspace. Direct V4L2 VP9 still returns an empty ERROR/LAST and has same-fd restart issues.
- **Suspend mode**: Only `s2idle` is supported (`deep` is not supported).

### Notes for third-party developers

The distribution does not provide a 96 kHz audio mode. The stock speaker protection path has a known limitation at 96 kHz and may time out when playback pauses. Keep speaker protection enabled at 48 kHz.

## Patch Series (For Reviewers)

70 patches (`0001`, `0002`, `0003`, `0005`–`0014`, `0016`–`0018`, `0020`–`0073`) on top of upstream `torvalds/linux v7.3`:

| Area | Patches |
|---|---|
| Boot & SoC DT | `0001`–`0003`, `0056` (`sm8250` memory unit-addresses & CPU-DDR active-only interconnect tags, `pm8150l` label, board DTB target, DT symbols for ABL) |
| Display (DSI / DPU / NT36523) | `0005`–`0014`, `0028`, `0037`–`0039`, `0055` (7nm C-PHY lane & slave PHY clock sync, dispcc MDP clock, cmd/video ordering, NT36523 reset/modes, MDSS reset, bonded master INTF timing, dual-DSI command broadcast) |
| Power & charging | `0016` (PM8150B charger) |
| Touch & haptics | `0017`, `0031` (NT36523 SPI driver and `.panel_enabled` defer), `0018` (AW8697 haptics) |
| USB-C / PD / DP Alt Mode | `0020`–`0026`, `0046`–`0048` (NB7VPQ904M remove/EQ/`typec-mux`/sleep PM, `dwc3` `USB_ROLE_NONE`, `qcom-pmic-typec` `set_cc`/`PR_SWAP` and Hard Reset/`SIG_TX`/RX restart) |
| Audio (QDSP6 / SoundWire / Codecs) | `0027`, `0029`–`0030`, `0032`–`0035`, `0040`–`0045`, `0049`–`0054`, `0060`–`0061` (CS35L45 Halo DSP port & lifecycle/hibernate/flush fixes, `q6*`/APR/LPASS lifecycle & readiness, PDR sync UP INDACK, SoundWire IRQ/recovery/SSR gate, WCD938x symmetric reset/MBHC/CLSH, `soc-core` UAF backport) |
| Video decode (`qcom-iris`) | `0036` (defer CAPTURE buffers in `iris_vdec_qbuf()` until streaming) |
| Cameras (CAMCC / I2C sensors & VCM) | `0057`–`0058` (`camcc-sm8250` clocks, front S5K4H7, GT97xx VCM, and rear OV13B10 adaptation) |
| FastRPC & `s2idle` | `0059` (`fastrpc` PD lifecycle, static PD ownership, and freezable invoke wait) |
| GT97xx / CCI | `0062` |
| A650 BCM / GMU | `0063`–`0065`, `0073` |
| UFS lane clocks | `0066` |
| Iris Gen1 P010 / HEVC / EOS | `0067`–`0069`, `0072` |
| SCM VMID / FastRPC / remoteproc | `0070`–`0071` |

See [docs/bringup.md](docs/bringup.md) for root causes behind each group.

## Build & Flash

### Prerequisites

`aarch64-linux-gnu-` cross-toolchain, `bc`, `bison`, `flex`, `libssl-dev`, `python3`, `gzip`, `device-tree-compiler` (dtc, fdtget, fdtoverlay), and a Linux `v7.3` source tree.

### Reproduce the tree and build

```sh
git clone https://github.com/ShioUmiusi/TB-9707F_Mainline kernel && cd kernel
git clone --depth 1 -b v7.3 https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git tree
cd tree
git am ../patches/*.patch
../scripts/build.sh
cd ..
```

### Automated builds

GitHub Actions builds one kernel with `CONFIG_MODULES=n` on main pushes, v* tags, pull requests and manual runs. The rootfs ships separately and needs no matching kernel module package. Verify the extracted Image, base DTB, board.dtbo, resolved config and revision information with `sha256sum -c SHA256SUMS`. Package the boot images separately before flashing.

Install the board ZAP (qcom/sm8250/a650_zap.mbn) and distribution qcom/a650_sqe.fw and qcom/a650_gmu.bin on the real root before boot. Built-in Adreno waits for a DRM open after switch_root. The built-in release still needs boot testing as a complete build. Iris CAPTURE restart and same-fd START have different results. Same-fd VP9 replay remains unresolved.

### Boot images

Native ABL boot has been verified on 8 GB and [12 GB](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/1#issuecomment-8156321117) tablets using the same device tree. ABL populates the memory layout at boot.

**Prepare the initramfs.** Follow the [TB-9707F_Firmware](https://github.com/ShioUmiusi/TB-9707F_Firmware) packaging instructions to stage all 18 firmware files under `/lib/firmware/` inside the initramfs. Pack the complete boot tree as `initramfs.cpio.gz`. At each boot, `tb9707f-ids` generates speaker calibration from the tablet's own persist partition. See the [deployment notes](docs/deployment.md).

**Build the image pair.** Save the stock Android v2 boot and DTBO images as `stock/boot.img` and `stock/dtbo.img`. The commands below select the template for board ID `0x10008 0`, pack the gzip-compressed kernel, complete initramfs and base DTB into `boot.img`, and generate the matching `dtbo.img`. The output directory `out/` must not exist.

```sh
set -e
python3 scripts/dtbo-template.py stock/dtbo.img dtbo-template.img
scripts/pack-boot.sh stock/boot.img dtbo-template.img \
    tree/build/arch/arm64/boot/Image initramfs.cpio.gz \
    tree/build/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb \
    tree/build/board.dtbo out
```

Reboot only after both images have been flashed successfully.

```sh
fastboot flash dtbo out/dtbo.img && fastboot flash boot out/boot.img && fastboot reboot
```

## Disclaimer

- Unofficial community port; not affiliated with or endorsed by Lenovo or Qualcomm.
- Flashing a non-stock kernel voids the warranty and can render the device unbootable or cause data loss.
- Provided as is, without warranty of any kind. Use at your own risk.
- Check local laws and warranty terms before flashing, keep a restorable stock image, and ensure the bootloader is unlocked.

## Acknowledgements

Thanks to [QingTin-YL](https://github.com/QingTin-YL), [Nioctris](https://github.com/Nioctris), and [no7749](https://github.com/no7749) for testing on hardware ([#1](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/1), [#2](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/2)).

- [Nioctris](https://github.com/Nioctris) — [native ABL FDT handoff with a matching DTBO](https://github.com/Nioctris/legion-y700-g1-linux/blob/main/docs/boot.md), A650 BCM table (0107 → 0063), and Iris Gen1 work (0105 → 0067).
- Ramon Jesus Miranda — SCM VMID (0070, ad767897c007)

- [CirrusLogic/linux-drivers](https://github.com/CirrusLogic/linux-drivers) (`2edc3abcd`): CS35L45 Halo DSP driver port basis (`0049`)
- [sm8250-xiaomi-elish-common.dtsi](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/arch/arm64/boot/dts/qcom/sm8250-xiaomi-elish-common.dtsi): board parameter reference
- [armada-os](https://github.com/armada-os/armada): NT36523 touch driver (`0017`) adapted from its TB321FU tree
- Chaz Bailey `<charles.s.bailey@gmail.com>`: `0020` (`nb7vpq904m` remove fix)
- John Keeping `<jkeeping@inmusicbrands.com>`: `0025` (`dwc3` `USB_ROLE_NONE`)
- Val Packett `<val@packett.cool>`: `0027` (`q6afe` clock vote response type fix, CVE-2026-142824)
- Neil Armstrong: prior art for `0026` (`nb7vpq904m` `typec-mux` registration)
- Vladislav / `linux-usb` `qcom-pmic-typec` `[PATCH v2]` (2026-12-12): prior art for `EXIT_SNK_BASED_ON_CC`, Hard Reset frame type, and RX restart in `0047`/`0048`
- Tyler Baker — `ASoC: soc-core` (commit `33a130f6ed8c`): backport in `0054` for duplicate CODEC DAI name UAF
- Awinic vendor driver: port source for `0018`; upstream `pmi8998` charger driver: basis for `0016`

## License

Kernel code and device trees are licensed under GPL-2.0-only. See [LICENSE.md](LICENSE.md).
