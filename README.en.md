# TB-9707F Mainline Linux

[中文](README.md) | [English](README.en.md)

Mainline Linux 7.3 kernel port for the **Lenovo Legion Y700 (2022, model `TB-9707F`, Qualcomm SM8250-AC / Snapdragon 870)**.

> [!WARNING]
> **Status: work in progress.** This repository ships a patch series on top of upstream `torvalds/linux v7.3`, the board device tree, and a kernel config fragment — not a monolithic kernel fork. It assumes no specific distribution or desktop environment.

Companion userspace platform files and Ubuntu 26.04 rootfs scripts live in [TB-9707F_Ubuntu](https://github.com/ShioUmiusi/TB-9707F_Ubuntu).

## Layout

| Path | Contents |
|---|---|
| `patches/` | 70 patches (`0001`, `0002`, `0003`, `0005`–`0071`) applied in order on Linux `v7.3` |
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
| Audio (2× CS35L45 speakers, WCD9385 3.5 mm jack, dual-mic) | Works | Protected speakers at 24-bit / 48 kHz. Direct 96 kHz speaker playback bypasses protection. Protected 96 kHz can time out on PAUSE. Headphones at 24-bit 48 / 96 kHz, full-duplex, jack hotplug, and `s2idle`/ADSP SSR recovery |
| USB-C / USB 3.0 (device/host, orientation, suspend) | Works | NB7VPQ904M EQ and system sleep PM |
| USB-C video output (DP Alt Mode / HDMI docks) | Works | 2-lane HBR2 + USB 3.0 concurrent (Pin Assignment D, 1080p@120Hz) |
| USB-PD passthrough (`PR_SWAP`, `sink + host`) | Works | Verified with 100W PD HDMI dock (12V) and gamepad PD passthrough |
| Haptics (2× AW8697), Game Mode slide switch | Works | — |
| Wi-Fi (QCA6391 / `ath11k`), Bluetooth (`hci_qca`) | Works | — |
| Sensors (SLPI / FastRPC), 7 board thermal zones, fuel gauge, UFS, microSD | Works | — |
| System suspend (`s2idle`) | Works | RTC and power-key resume with automatic USB / touch / Wi-Fi recovery |
| Cameras (rear OV13B10 + GT9768, front S5K4H7) | Works | Front/rear preview and 4-way rotation verified (with `rootfs-ubuntu` GNOME Snapshot patch) |
| Charge pump (SMB1396) | Not supported | Work in progress |

## Known Issues

- **SLPI SSR on suspend resume**: Resuming from `s2idle` can trigger a `sensor_process` fatal error on SLPI (`5c00000.remoteproc`), which remoteproc SSR recovers automatically without interrupting the rest of the system.
- **Video**: Chromium VA playback requires matching userspace. Direct V4L2 VP9 still returns an empty ERROR/LAST and has same-fd restart issues.
- **Suspend mode**: Only `s2idle` is supported (`deep` is not supported).

## Patch Series (For Reviewers)

70 patches (`0001`, `0002`, `0003`, `0005`–`0071`) on top of upstream `torvalds/linux v7.3`:

| Area | Patches |
|---|---|
| Boot & SoC DT | `0001`–`0003`, `0056` (`sm8250` memory unit-addresses & CPU-DDR active-only interconnect tags, `pm8150l` label, board DTB target, DT symbols for ABL) |
| Display (DSI / DPU / NT36523) | `0005`–`0014`, `0028`, `0037`–`0039`, `0055` (7nm C-PHY lane & slave PHY clock sync, dispcc MDP clock, cmd/video ordering, NT36523 reset/modes, MDSS reset, bonded master INTF timing, dual-DSI command broadcast) |
| Early console | `0015` |
| Power & charging | `0016`, `0019` (PM8150B charger base, `qcom_smbx` SMB5 support) |
| Touch & haptics | `0017`, `0031` (NT36523 SPI driver and `.panel_enabled` defer), `0018` (AW8697 haptics) |
| USB-C / PD / DP Alt Mode | `0020`–`0026`, `0046`–`0048` (NB7VPQ904M remove/EQ/`typec-mux`/sleep PM, `dwc3` `USB_ROLE_NONE`, `qcom-pmic-typec` `set_cc`/`PR_SWAP` and Hard Reset/`SIG_TX`/RX restart) |
| Audio (QDSP6 / SoundWire / Codecs) | `0027`, `0029`–`0030`, `0032`–`0035`, `0040`–`0045`, `0049`–`0054`, `0060`–`0061` (CS35L45 Halo DSP port & lifecycle/hibernate/flush fixes, `q6*`/APR/LPASS lifecycle & readiness, PDR sync UP INDACK, SoundWire IRQ/recovery/SSR gate, WCD938x symmetric reset/MBHC/CLSH, `soc-core` UAF backport) |
| Video decode (`qcom-iris`) | `0036` (defer CAPTURE buffers in `iris_vdec_qbuf()` until streaming) |
| Cameras (CAMCC / I2C sensors & VCM) | `0057`–`0058` (`camcc-sm8250` clocks, front S5K4H7, GT97xx VCM, and rear OV13B10 adaptation) |
| FastRPC & `s2idle` | `0059` (`fastrpc` PD lifecycle, static PD ownership, and freezable invoke wait) |
| GT97xx / CCI | `0062` |
| A650 BCM / GMU | `0063`–`0065` |
| UFS lane clocks | `0066` |
| Iris Gen1 P010 / HEVC / EOS | `0067`–`0069` |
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
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- O=build LOCALVERSION= -j"$(nproc)" modules
cd ..
```

### Boot & firmware requirements

- **Native ABL**: Use the paired base DTB and overlay. ABL supplies memory. Local 8 GB boot and [independent 12 GB boot](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/1#issuecomment-8156321117) confirmed. The latter used b723c93 (70 patches), paired images and `0x10008 0`, with Halo DSP Protection and stereo verified using 38268d2 UCM. RAM size does not establish board ID.
- **Firmware**: Use the ZUI 15.0.361 files from [TB-9707F_Firmware](https://github.com/ShioUmiusi/TB-9707F_Firmware). Verify `sha256sums.txt` and install the listed files under `/lib/firmware/`, preserving their paths. Include the following early firmware in the initramfs as well.
  `qcom/sm8250/adsp.mbn`, `qcom/sm8250/slpi.mbn`, `qcom/sm8250/cdsp.mbn`, `qcom/sm8250/venus.mbn`, `qcom/sm8250/a650_zap.mbn`, `novatek/nt36523.bin`, `qca/htbtfw20.tlv`, `qca/htnv20.bin`.
- **Speakers**: Keep the two stock `spk{1,2}-cs35l45-dsp1-spk-prot.{wmfw,bin}` pairs in their original order under `/lib/firmware/cirrus/`, together with the device-specific `tb9707f-speakers.bin` calibration file.
- **[Deployment checks](docs/deployment.md)**: SLPI loads `/lib/firmware/qcom/sm8250/slpi.mbn`. Active scene switching uses the six `spk{1,2}_fast_switch_{music,voicecall,ringtone}.txt` files under `/lib/firmware/cirrus/` on demand.
- Install the updated Ubuntu `tb9707f-ids` and matching units. Require `/run/tb9707f-factory/speakers-ready` before first UCM/DSP Boot. Calibration comes from local read-only persist each boot independently of Bluetooth. Never share it.
- After independently confirming board ID, run `python3 scripts/dtbo-template.py stock/dtbo.img dtbo-template.img` to select a single entry for packing only.

### Pack and flash

Use matching boot v2 and single-entry DTBO templates from this device and an output directory that must not exist. Flash both images before rebooting.

```sh
scripts/pack-boot.sh boot-template.img dtbo-template.img \
    tree/build/arch/arm64/boot/Image initramfs.cpio.gz \
    tree/build/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb \
    tree/build/board.dtbo out
fastboot flash dtbo out/dtbo.img && fastboot flash boot out/boot.img && fastboot reboot
```

## Disclaimer

- Unofficial community port; not affiliated with or endorsed by Lenovo or Qualcomm.
- Flashing a non-stock kernel voids the warranty and can render the device unbootable or cause data loss.
- Provided as is, without warranty of any kind. Use at your own risk.
- Check local laws and warranty terms before flashing, keep a restorable stock image, and ensure the bootloader is unlocked.

## Acknowledgements

Thanks to the three contributors who tested on 12 GB tablets and shared their results.

- [QingTin-YL](https://github.com/QingTin-YL) ([#1](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/1#issuecomment-8156321117)) — Retested native ABL boot, Halo DSP Protection and stereo playback, and documented the missing first-boot calibration step.
- [Nioctris](https://github.com/Nioctris) ([#2](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/2)) — Shared the ABL memory layout and register readings from both DSI PHYs, retested the display patch and flagged the float-voltage conversion issue.
- [no7749](https://github.com/no7749) ([#2](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/2#issuecomment-8122709271)) — Verified GNOME Wayland boot and SSC sensors on Ubuntu 26.04 and supplied USB-C power measurements.

Other contributions and references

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
- `qcom_smbx` SMB5 series (`[PATCH v4 2/2]`): basis for `0019`; Awinic vendor driver: port source for `0018`; upstream `pmi8998` charger driver: basis for `0016`

## License

Kernel code and device trees are licensed under GPL-2.0-only. See [LICENSE.md](LICENSE.md).
