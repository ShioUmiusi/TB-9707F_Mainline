# Lenovo Legion Y700 (TB9707F) — mainline Linux patches

Patches against **Linux 7.3** that bring the Lenovo Legion Y700 2022 model
(Gen1, TB-9707F, SM8250-AC / kona v2.1) up on mainline.

Everything here is a `git format-patch` series: one commit per fix, each with
its own message and `Signed-off-by`. Apply with `git am`.

## Component status

Verified on the device unless marked otherwise.

| Component | Part | Status |
|---|---|---|
| SoC | SM8250-AC (Snapdragon 870) | works |
| Display | Novatek NT36523, dual DSI, C-PHY 3-lane, 1600x2560 | works |
| Backlight | Kinetic KTZ8866 on i2c-5 | works |
| GPU | Adreno 650, devfreq 305-670 MHz | works |
| Storage | Kioxia THGJFAT0T44BAILB UFS | works |
| Thermal | tsens + PMIC + gauge, 29 zones | works |
| Fuel gauge | TI BQ27Z561 on i2c-15 | works |
| Charger (read) | PM8150B SMB5 | read-only; write paths gated off by default |
| Fast charge | SMB1396 x2 | not supported, no driver anywhere |
| Type-C / VBUS | PM8150B typec | works: port0 present, data_role/power_role readable; PD negotiation still source-limited |
| USB gadget | dwc3, CDC-ACM console on ttyGS0 | works; SuperSpeed (10G) after the PHY/mux patches below |
| USB host / OTG | dwc3 | works: host mode enumerates a USB3 SSD at 10G (272 MB/s dd); OTG role switch needs a PD source |
| Wi-Fi | QCA6391 over PCIe | works |
| Bluetooth | QCA6391 over UART | works |
| CPU cpufreq | qcom-cpufreq-hw | works |
| CPU cpuidle | PSCI | works |
| Remoteproc | ADSP, CDSP, SLPI | all three running |
| Video decode | Venus / qcom_iris | driver binds, decode untested |
| RTC | PM8150 rtc@6000 + PM8150 SDAM | works; the AP keeps an offset in the SDAM |
| Touchscreen | Novatek NT36523W over SPI (SE14) | works; needs `irq_type=8` and firmware at `/lib/firmware/novatek/nt36523.bin` |
| Audio | CS35L45 x2 + WCD9385 | not working, needs a topology file |
| Vibrator | two AW8697, i2c16 @0x5a and i2c17 @0x5b | works; needs `aw8697_haptic.bin` in /lib/firmware |
| Sensors | inside SLPI firmware | not working, no DT nodes |
| Camera | camss + OV13B10 (rear) | camss enumerates (media0, video2-15); sensor driver needs a DT-mode patch and the CCI bus still does not answer |
| Hall sensor | GPIO | not ported |

This series covers the display, the early console, the charger (read path plus SMB5 control:
negotiated-voltage follow, charge limits, manual bypass), the RTC,
the touchscreen, the two haptic motors and the microSD slot.
Everything else in the table is either in the bring-up workspace or not started.

```
patches/
  0001-arm64-dts-qcom-sm8250-drop-unit-addresses-from-memor.patch
  0002-arm64-dts-qcom-pm8150l-add-a-label-to-the-PMIC-node.patch
  0003-arm64-dts-qcom-build-the-Lenovo-Y700-device-tree.patch
  0004-arm64-use-a-device-tree-linked-into-the-image-on-the.patch
  0005-drm-msm-dsi-phy-7nm-program-the-lane-config-for-C-PH.patch
  0006-clk-qcom-dispcc-sm8250-do-not-park-the-MDP-clock-sou.patch
  0007-drm-msm-dsi-do-not-gate-the-command-DMA-on-a-TE-sign.patch
  0008-drm-msm-dsi-trigger-read-commands-on-the-link-that-i.patch
  0009-drm-msm-dsi-start-video-mode-after-the-panel-has-bee.patch
  0010-drm-msm-dsi-keep-the-video-engine-down-across-a-cont.patch
  0011-drm-panel-novatek-nt36523-match-the-documented-reset.patch
  0012-drm-panel-novatek-nt36523-support-the-additional-sup.patch
  0013-drm-panel-novatek-nt36523-add-the-Lenovo-Legion-Y700.patch
  0014-drm-msm-restore-the-MDSS-core-reset-on-the-Lenovo-Y7.patch
  0015-tty-serial-add-an-early-console-for-the-Lenovo-Y700.patch
  0016-power-supply-add-a-PM8150B-charger-driver-for-the-Le.patch
  0017-input-touchscreen-add-the-Novatek-NT36523-SPI-driver.patch
  0018-input-misc-add-the-Awinic-AW8697-haptic-driver.patch
  0020-power-supply-qcom_smbx-add-SMB5-support.patch
  0021-usb-typec-mux-nb7vpq904m-fix-null-pointer-on-remove.patch
  0022-usb-typec-mux-nb7vpq904m-stop-touching-chip-during-removal.patch
  0023-usb-typec-mux-nb7vpq904m-probe-without-vcc-supply.patch
  0024-dt-bindings-usb-onnn-nb7vpq904m-equalisation-properties.patch
  0025-usb-typec-mux-nb7vpq904m-board-equalisation-settings.patch
  # 0021 (client data on remove): an equivalent fix was already posted upstream by
  # Chaz Bailey via syzbot, so this copy stays local and is not part of the series
  # we would send. 0025 gained a dev_err on every EINVAL path and its helper was
  # renamed parse_equaliser_prop after review; 0021/0022 carry Fixes:/Cc: stable.
dts/
  sm8250-lenovo-tb9707f.dts
  sm8250-lenovo-tb9707f.dtsi
```

Only changes that were verified on the hardware are here. Debug helpers and
probe code stay in the bring-up workspace.

## Applying

The order matters — 0003 depends on 0001 and 0002, and 0013 depends on 0011
and 0012.

```sh
git checkout v7.3            # or any tree with a clean 7.3 baseline
git am patches/*.patch
```

Each patch also applies on its own with `git apply --check` against a pristine
7.3 tree plus its predecessors; that check was run for all 18 (see
*Verification* below).

0017 needs firmware the repository does not carry: `/lib/firmware/novatek/nt36523.bin`,
dumped from the vendor image. Without it the driver probes, fails the firmware
load and stays silent.

## Building

```sh
git checkout v7.3
git am /path/to/repo/patches/*.patch

# scripts/, config/ and dts/ come from this repository
cp -r /path/to/repo/scripts /path/to/repo/config /path/to/repo/dts .

scripts/build.sh
```

That produces `build/arch/arm64/boot/Image`. `scripts/build.sh --config-only`
stops after the config, `--dtb-only` after the device tree.

When the repository itself *is* the kernel tree, `dts/` sits next to `scripts/`
and `build.sh` finds it. When only `scripts/` was copied in, point at the
repository with `SRCDIR=/path/to/repo`.

**The board's device tree is a file in this repository, not a patch.** Upstream
has no `sm8250-lenovo-tb9707f.dts`, so there is nothing to diff against. Keeping
it in `patches/` meant every change -- the touch controller, the RTC SDAM, the
cleanup of another board's leftovers -- arrived as yet another patch that only
touched a file nobody upstream owns. Those three are now folded into
`dts/sm8250-lenovo-tb9707f.dtsi` and the patch series is one shorter for it.
Changes to files upstream *does* carry (`sm8250.dtsi`, `pm8150l.dtsi`,
`pm8150b.dtsi`) stay in `patches/`.

Two things about the build are not obvious:

**The device tree is linked into the image, not appended to `boot.img`.** ABL
rejects a mainline DT outright, so the board boots with the vendor DT and
`setup_arch()` swaps `__fdt_pointer` to a copy linked into the kernel. Patch
0004 adds the `.S` wrapper and the linker section.

**That wrapper reads the DTB through `.incbin`, and the path is relative to
the build directory (`$O`), not to the source tree.** This is the same rule
upstream's `vdso-wrap.S` follows for its generated `vdso.so`. With an
extra-tree build (`O=build`) the DTB therefore has to be copied to
`build/arch/arm64/kernel/y700-dtb.dtb`. `scripts/build.sh` does that; a plain
`make Image` will not.

### Configuration

`config/y700.config` is a fragment to apply on top of `arm64 defconfig`.
`scripts/build.sh` merges it; by hand it is:

```sh
make ARCH=arm64 O=build defconfig
KCONFIG_CONFIG=build/.config scripts/kconfig/merge_config.sh -m \
    -O build build/.config config/y700.config
make ARCH=arm64 O=build olddefconfig
```

`olddefconfig` must be run with stdin redirected from `/dev/null`; otherwise it
blocks on the prompt for any newly introduced symbol.

The fragment is 54 lines. Most of it is turning `=m` into `=y` for the display,
UFS, USB gadget and interconnect drivers, because this image has no initramfs
module loading -- everything the display path needs has to be built in.

### Packing a boot image

```sh
scripts/pack-boot.sh <skeleton.img> <Image> <initramfs.cpio.gz> out/boot.img
```

There is no default skeleton. The boot image header carries the kernel and
ramdisk load addresses plus the cmdline, and ABL validates them; they have to
come from an image that is known to boot on this board. The script copies the
skeleton's header verbatim apart from `kernel_size` and `ramdisk_size`, and
preserves whatever trailing data the skeleton had (on this board a 538082-byte
vendor DTB that ABL reads).

Checked against a known-good image: the packed result matches it byte for byte
in header, ramdisk, trailing DTB, cmdline and total size; only the kernel
differs, as it should.

No UART is wired out on this board, so the console is USB gadget CDC-ACM
(`ttyGS0`). The cmdline must contain `console=ttyGS0,115200` or there is no
output at all after `earlycon` hands over. `pack-boot.sh` warns if it does not.
### Repository layout

```
patches/   17 git-format-patch commits against v7.3
config/    y700.config, the defconfig fragment
scripts/   build.sh, pack-boot.sh
docs/      bringup.md, hardware.md
```

## Verification

Every claim below is tied to a specific patch set. Read the *not verified*
sections before assuming a patch is load-bearing.

### Verified on hardware

| What | How | Result |
|---|---|---|
| The display pipeline works end to end | Wrote four quadrants (red / green / blue / white, 800×1280 each) into `/dev/fb0` on a running system and looked at the panel | Full-screen, correct colours, correct orientation. Confirmed by the device owner on 2026-11-07 00:19: "我看到了完整的 红绿蓝白四个色块" |
| Console over DRM | Same boot, `tty1` and a full `dmesg` render on the panel | Working |
| SMP, storage, pinctrl, thermal, USB gadget | `/sys` inspection on the running system | Working |
| The whole series applies cleanly | `git am` into a fresh copy of the 7.3 tree, then `dts/*` copied in and the DTB target built | All 17 apply without conflict. The resulting DTB is 126448 B (`cb464fc744546308f5d092566e2c7594`), byte-identical to the one the device is running |
| Touch works end to end | Single finger swiped up, right, down and left on a running system; the driver logged the coordinates it decoded | They follow the finger: up takes y 55→1318, right takes x 872→1454, down takes y 1522→2316, left takes x 805→23. GNOME responds to taps, swipes and window drags, and the screen stops dimming from the idle timer |
| Touch survives a blank | Three DPMS off/on cycles on a running system, watching `dmesg` | Each cycle logs `nvt_ts_suspend ... suspend start` then `nvt_ts_resume ... resume start` then `nvt_update_firmware ... Update firmware success!`. The out-of-range counter stays at 1 (the one frame seen during probe) across all 458 s. Touch remains usable after every wake, confirmed by the device owner on 2026-11-12 18:14: "确认 亮屏后能正确触摸" |

### Verified by controlled comparison

| Patch | Claim | Evidence |
|---|---|---|
| 0005 (`LANE_CFG1`) + MDSS reset | Both are needed for a picture; neither alone is enough | Three-way comparison on the device: with the reset and `0x84` the panel shows only the left 800 columns × 16–18 rows; with the reset skipped and `0x04` the screen is black; with the reset and `0x04` it is correct. Register-level support: in the black state `dsi0 FIFO=0x14441019`, `dsi1=0x11111010` (asymmetric); in the working state both read `0x10001010` |
| 0017 (`irq_type` parameter) | The interrupt stays silent unless the trigger is level-low | Five trigger types measured on the device. Edge rising (the header's hardcoded default), edge falling, edge both and level high all leave the interrupt count at zero; level low fires immediately. Without the parameter the driver probes cleanly, registers its input devices and then never runs — no coordinates, no events |
| 0017 (`nvt_set_page` before each read) | Needed to read the event buffer rather than stale page state | With the call, repeated reads of the same page return the same bytes; without it the first bytes vary with whatever page the previous caller selected, which changes with probe order |
| 0017 (no wait for `ts->panel_on` in probe) | The probe must not block on the panel, but the follower registration itself is required | With the wait loop, probe polls `ts->panel_on` six times at 200 ms and then returns `-EPROBE_DEFER` forever, because `drm_panel_prepare()` only runs at the first atomic commit and probe finishes long before that. With the wait removed but the follower still registered, probe succeeds in ~215 ms and the panel callbacks fire normally |
| 0017 + `panel = <&display_panel>` (both required) | The follower callbacks are the only path that re-downloads the touch firmware after the rails drop | The touch controller sits inside the NT36523 display driver IC, and `nt36523_unprepare()` switches off `vddio`/`vdd`/`lab`/`ibb`. Without the `panel` property `drm_is_panel_follower()` returns false, `nvt_ts_resume()` is never called, and after the first blank the controller reports fixed out-of-range coordinates at ~7,500/s while ignoring real fingers. With the property, three DPMS off/on cycles each log `suspend start` → `resume start` → `Update firmware success!` and touch keeps working |
| 0005 (`PLL_SYSTEM_MUXES`) | Needed for the bonded PLL to lock | Writing `0xc0` moved `SYSTEM_MUXES` from `0x00` to `0xc0` and dropped SMMU faults from 20 to 0. **This was measured while other variables were in flux** — see *not verified* |
| 0006 (`no_init_park_ops`) | Needed; the default shared ops leave the panel dark | Switching to `clk_rcg2_shared_no_init_park_ops` produced a fully working screen where `clk_rcg2_shared_ops` did not |
### Not verified

- **0017's pen path is untested.** The driver registers a pen input device and
  parses pen frames, but no pen was available to try. `POINT_DATA_LEN` is 65
  and the pen data starts at byte 66, which the armada driver reads as
  `point_data[66]`; the vendor driver uses the same layout. Whether a pen
  produces usable events on this panel is unknown.
- **0017 has no ESD-recovery run.** `NVT_TOUCH_ESD_PROTECT` is on and the driver
  has a recovery path, but nothing triggered it on purpose.
- **The touch firmware is the vendor image, unmodified.** Its header declares a
  cascade (dual-IC) build and the driver parses it that way; the cascade
  second-header fields are never used because this driver has no `mmap_casc`.
  Whether the second IC needs anything is unknown.
- **0017 was verified with `irq_type=8` passed by hand.** The driver still
  defaults to the header's `IRQ_TYPE_EDGE_RISING`, which does not work on this
  panel. Making level-low the default, or reading the trigger from the DT, is
  left for a follow-up.
- **The pen path still has no hardware test**, and `POINT_DATA_CHECKSUM` from
  the vendor driver is not implemented. Frames that fail the checksum are
  parsed anyway.
- **The resume path re-downloads firmware on every wake.** `nvt_update_firmware`
  takes 134-150 ms. Whether the hardware really needs a full re-download or only
  a reset handshake is unknown; the vendor driver does the re-download too, so
  this follows it.
- **`nvt_ts_resume` runs without a hardware reset line.** The panel's own reset
  (tlmm 75) is toggled by `nt36523_unprepare()`/`prepare()`, not by the touch
  driver, and the touch driver's `NVT_TOUCH_SUPPORT_HW_RST` is 0. The ordering
  was verified only on this one panel.

- **0007, 0008, 0009, 0010** (the DSI command-path fixes) are in the flashed
  tree but were never isolated. Each was added while chasing a
  command-DMA timeout, and the timeout disappeared at some point without a
  single-variable run attributing it. They are all small, all defensible on
  their own, and none regressed anything — but "needed to light the panel" is
  **not** an established fact for any of them.
- **0005's `PLL_SYSTEM_MUXES` write** was measured with the MDSS-reset skip and
  `DRM_MSM=y` still in place, so the 20→0 SMMU-fault drop is not clean.
- **The panel's 471-command init sequence** is copied from the vendor DT. It
  works; no attempt was made to shorten it.
- **Nothing here was built or booted as a standalone series.** The tree that
  booted was the same code with debug probes in it. Removing the probes changes
  timing, and a probe-free build was not flashed.
- **The board file carries none of the other board's leftovers.** The board file used to carry an
  `ov8856` camera, a `pm8008` PMIC with seven LDOs, two 4300 mAh batteries,
  two backlight-bias regulators, `qcom/sm8250/xiaomi/elish/*` firmware paths
  and `qcom,calibration-variant = "Xiaomi_Pad_5Pro"`. The vendor DT has zero
  hits for every one of them. The single battery is 6550 mAh / 4480 mV, which
  is this board's cell, and the firmware paths are `qcom/sm8250/*.mbn`.
- **The DSI command path fixes were not isolated.** See the 0007–0010 note
  above; the same applies to 0005's lane-config constant, which is still
  hardcoded rather than derived from `phy->lanes`.
- **The RTC offset lives in the PM8150 SDAM, not in the RTC block.** The PMIC's own
  time registers belong to execution environment 1 and the SPMI arbiter refuses
  writes from the AP, so `pm8xxx_rtc_set_time()` stores an offset instead. That
  path needs an nvmem cell, which the board file provides (`sdam@b100`). Setting
  the clock was verified once (`hwclock --systohc` returns 0, the time survives a
  reboot and keeps running); it has not been re-checked since.
- **The microSD slot has no hotplug test.** The card was present at boot. What
  `cd-gpios` does on removal and reinsertion was not measured, and neither was a
  card inserted after the system is up. The controller negotiates UHS-I SDR104 at
  202 MHz, which is the top entry in the SM8250 sdcc2 clock table, so there is no
  faster mode left to try; 84 MB/s read is what this card does there.
- **0006 and 0014 interact.** 0006 stops `dispcc` from parking the MDP clock,
  0014 restores the MDSS core reset. Both were needed for a picture in the
  three-way comparison, but the exact failure mode when only one is present
  was not re-measured once the charger driver landed.
## Design notes

**The bootloader owns the device tree.** The Y700's ABL validates the DT and
refuses to boot with a mainline one. Patch 0004 works around that by booting
with the vendor DT and replacing `__fdt_pointer` with a DT linked into the
image, after having copied the initramfs location out of the vendor DT (the
mainline DT does not know where it was loaded). A generic mechanism exists
(`CONFIG_GENERIC_BUILTIN_DTB`) but it only substitutes a DT when the bootloader
passes none, which is not the case here.

**The panel needs LP-11 during init.** The vendor DT asks for
`qcom,mdss-dsi-lp11-init`, and the DDIC does not answer DCS while the lanes are
in high speed. Upstream `msm` has no per-phase LP-11 hold, so patch 0009 moves
the video-mode start into `atomic_enable()`, after `drm_panel_prepare()`.

**`LANE_CFG1` is still hardcoded.** Patch 0005 selects between two constants
based on `phy->cphy_mode`; it does not derive the mapping from `phy->lanes`.
Upstream's own comment says the value should be calculated. This is a stop-gap,
not a fix.

## Not in this repository

Two things were in the local bring-up tree and are deliberately excluded:

- **A `drivers/pmdomain/core.c` patch that disabled `genpd_power_off`.** It was
  added to work around a boot hang. It later turned out to be unnecessary:
  restoring the `GENPD_SYNC_STATE_SIMPLE` branch boots fine, and none of the 28
  power domains that got switched off was display-related. Local debugging
  scaffold, not a fix.
- **A `drivers/base/core.c` `dev_info` → `dev_dbg` downgrade** for the
  `sync_state()` pending message. Cosmetic; belongs in a separate series if
  anywhere.

## Upstream sources

Every component borrowed from another project, with the pinned reference. Anything
not listed here was written for this project.

| Component | Source | Pinned at | What we use it for |
|---|---|---|---|
| bring-up methodology | [yzddmr6/android-mainline-port](https://github.com/yzddmr6/android-mainline-port) | - | the overall porting approach, not code |
| reference device tree | `sm8250-xiaomi-elish-common.dtsi` | - | node shapes only; every value taken from it is logged in the bring-up workspace, not here |
| reference device tree | `armada-tb321fu` (Gen5, same product line) | local clone | kernel patch ideas; where a patch derives from one of theirs, the commit message says so |
| `qbootctl` | [linux-msm/qbootctl](https://github.com/linux-msm/qbootctl) | commit `39a6e6daaf029fb0a083777679a15ea2c18f72de` | referred to by the rootfs repository; not carried here |
| Cirrus CS35L45 driver | [CirrusLogic/linux-drivers](https://github.com/CirrusLogic/linux-drivers) | branch `v6.12-cs35l45`, commit `03f6a22d` | planned replacement of the mainline `cs35l45` driver; **not merged into this series yet** |

Nothing in `dts/` is copied wholesale from another device. Where a value could not
be read out of this device's own vendor DTBO, the patch message says which
reference board it came from.

## License

GPL-2.0-or-later for the patches and scripts written for this project. The patches
themselves are kernel code and follow the Linux kernel license. See
[LICENSE.md](LICENSE.md).

## Hardware and bring-up notes

See [`docs/hardware.md`](docs/hardware.md) for the board facts and
[`docs/bringup.md`](docs/bringup.md) for what actually made the display work.

## Upstream scope

Not every patch here is meant to go upstream. Three classes:

| Class | Examples | Rule |
|---|---|---|
| Upstream candidates | driver fixes with a generic defect (0005/0007/0008/0010 DSI, 0022–0025 typec mux) | must pass `checkpatch`, carry `Fixes:` where it is a bug, and be self-contained |
| Board / machine specific | everything under `dts/`, 0001–0004 (embedded DTB, memory node, `__fdt_pointer` swap), 0013 panel node | stays local. The `setup.c` DT swap and the `y700-dtb.dtb` build product are on purpose: this machine boots with the vendor DT from ABL and has no upstream board port. Reviewers must not "fix" them into generic code |
| Local bring-up scaffolding | temporary `regulator-always-on`, debug prints, `/run` modules | never leaves the bring-up workspace |

Reviewing a local-only patch for upstream style is wasted work; review it for correctness only.
