# Lenovo Legion Y700 Gen1 — mainline Linux patches

Patches against **Linux 7.3** that bring the Lenovo Legion Y700 Gen1
(TB-9707F, SM8250-AC / kona v2.1) up far enough to have a working display.

Everything here is a `git format-patch` series: one commit per fix, each with
its own message and `Signed-off-by`. Apply with `git am`.

```
patches/
  0001-arm64-dts-qcom-sm8250-drop-unit-addresses-from-memor.patch
  0002-arm64-dts-qcom-pm8150l-add-a-label-to-the-PMIC-node.patch
  0003-arm64-dts-qcom-add-Lenovo-Legion-Y700-TB-9707F.patch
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
```

## Applying

The order matters — 0003 depends on 0001 and 0002, and 0013 depends on 0011
and 0012.

```sh
git checkout v7.3            # or any tree with a clean 7.3 baseline
git am patches/*.patch
```

Each patch also applies on its own with `git apply --check` against a pristine
7.3 tree plus its predecessors; that check was run for all 13 (see
*Verification* below).

## Building

There is one build-time prerequisite that is not a patch: the device tree has
to be linked into the kernel image (patch 0004), and the `.S` wrapper reads a
pre-compiled blob.

```sh
# 1. compile the board DT
make ARCH=arm64 qcom/sm8250-lenovo-tb9707f.dtb

# 2. put it where y700_dtb.S expects it
cp arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb \
   arch/arm64/kernel/y700-dtb.dtb

# 3. build the image as usual
make ARCH=arm64 Image
```

The bootloader rejects a mainline DT outright, so the vendor DT is what it
boots with and the kernel swaps in the linked copy during `setup_arch()`.
That is why the blob cannot simply be appended to `boot.img`.

A working config is a normal `defconfig` plus:

```
CONFIG_ARCH_QCOM=y
CONFIG_DRM=y
CONFIG_DRM_MSM=m
CONFIG_DRM_MSM_DSI_7NM_PHY=y
CONFIG_DRM_PANEL_NOVATEK_NT36523=m
CONFIG_SM_DISPCC_8250=y
CONFIG_REGULATOR_QCOM_LABIBB=m
CONFIG_REGULATOR_QCOM_REFGEN=m
CONFIG_PINCTRL_SM8250=y
CONFIG_SERIAL_EARLYCON=y
```

No UART is wired out on this board, so the console is USB gadget CDC-ACM
(`ttyGS0`). Bring up a rootfs with `gadget` support or there is no output at
all after `earlycon` hands over.

## Verification

Every claim below is tied to a specific patch set. Read the *not verified*
sections before assuming a patch is load-bearing.

### Verified on hardware

| What | How | Result |
|---|---|---|
| The display pipeline works end to end | Wrote four quadrants (red / green / blue / white, 800×1280 each) into `/dev/fb0` on a running system and looked at the panel | Full-screen, correct colours, correct orientation. Confirmed by the device owner on 2026-11-07 00:19: "我看到了完整的 红绿蓝白四个色块" |
| Console over DRM | Same boot, `tty1` and a full `dmesg` render on the panel | Working |
| SMP, storage, pinctrl, thermal, USB gadget | `/sys` inspection on the running system | Working |
| The whole series applies cleanly | `git apply --check` per patch against pristine 7.3 + predecessors, then a cumulative byte-for-byte comparison against the cleaned tree the series was generated from | All 13 pass. **The cleaned tree itself was never flashed** — see below |

### Verified by controlled comparison

| Patch | Claim | Evidence |
|---|---|---|
| 0005 (`LANE_CFG1`) + MDSS reset | Both are needed for a picture; neither alone is enough | Three-way comparison on the device: with the reset and `0x84` the panel shows only the left 800 columns × 16–18 rows; with the reset skipped and `0x04` the screen is black; with the reset and `0x04` it is correct. Register-level support: in the black state `dsi0 FIFO=0x14441019`, `dsi1=0x11111010` (asymmetric); in the working state both read `0x10001010` |
| 0005 (`PLL_SYSTEM_MUXES`) | Needed for the bonded PLL to lock | Writing `0xc0` moved `SYSTEM_MUXES` from `0x00` to `0xc0` and dropped SMMU faults from 20 to 0. **This was measured while other variables were in flux** — see *not verified* |
| 0006 (`no_init_park_ops`) | Needed; the default shared ops leave the panel dark | Switching to `clk_rcg2_shared_no_init_park_ops` produced a fully working screen where `clk_rcg2_shared_ops` did not |
### Not verified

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
- **The DT borrows from another board.** Several `firmware-name` properties
  point at `qcom/sm8250/xiaomi/elish/...`, and the battery/regulator skeleton
  came from that device tree. The panel, LAB/IBB and DSI nodes are this
  board's; the rest is unverified for the Y700.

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

## Hardware and bring-up notes

See [`docs/hardware.md`](docs/hardware.md) for the board facts and
[`docs/bringup.md`](docs/bringup.md) for what actually made the display work.
