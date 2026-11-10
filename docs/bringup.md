# Bring-up notes — what actually made the display work

Conclusions only. The full experiment log, including the dead ends, is not in
this repository; what follows is the part that changes how you work on this
board.

## 1. The bootloader owns the DT, so the kernel has to lie about it

ABL validates the device tree and will not boot a mainline one. The boot with a
mainline DT never reaches the kernel — no output, no hang message, nothing.

What works: boot with the vendor DT, then have `setup_arch()` point
`__fdt_pointer` at a DT linked into the image before `setup_machine_fdt()`.

Two consequences that are easy to get wrong:

- The vendor DT must be read **after** `paging_init()`. Reading it early goes
  through the fixmap, and the fixmap window cannot reach the DT's strings
  block, so string lookups fail in a way that looks like a corrupt DT.
- The initramfs location lives only in the vendor DT. The mainline DT has no
  `linux,initrd-start/end`. Copy those out of the vendor DT, or the kernel
  boots without a rootfs and there is no symptom beyond "no init".

## 2. A command-DMA timeout on this panel is a lane-state problem, not a FIFO problem

The symptom was `cmd dma tx failed ... ret=-110` during the panel init sequence,
with the DCS FIFOs looking asymmetric between the two links. Chasing the FIFO
registers is a dead end: they are a live watermark, not a queue depth, and a
correctly working display shows the same `HS_FIFO_EMPTY` bits.

The actual causes, in the order they were found:

1. `DSI_TRIG_CTRL_TE` was set although no TE GPIO is claimed by anything in the
   driver. With `DSI_TRIG_CTRL_BLOCK_DMA_WITHIN_FRAME` also set, the command DMA
   waits for a frame boundary that cannot arrive while video mode is off.
   Program the software trigger alone.
2. Video mode was being started in `atomic_pre_enable()`, i.e. before
   `drm_panel_prepare()`. The panel needs the lanes in LP-11 while it is reset
   and while its init sequence is clocked out in LP mode. There is no
   per-phase LP-11 hold in this driver, so the video stream has to start later,
   in `atomic_enable()`.
3. `dsi_sw_reset()` restored `DSI_CTRL` verbatim, including `VID_MODE_EN`. When
   Linux takes over a display the bootloader already started, that restarts the
   video stream the reset was meant to stop, and the command engine stays
   blocked. Clear `VID_MODE_EN` when re-enabling.

## 3. `LANE_CFG1` was hardcoded for the wrong mode

`dsi_phy_7nm.c` writes `0x84` to `REG_DSI_7nm_PHY_CMN_LANE_CFG1` with a comment
admitting the value should be calculated. `0x84` is a four-lane D-PHY mapping;
this panel is three lanes in C-PHY, where the bootloader programs `0x04`. With
`0x84` the panel stays dark.

Selecting by `phy->cphy_mode` is enough to work; deriving it from `phy->lanes`
is the real fix and has not been done.

## 4. The MDSS reset is required, and skipping it is what breaks the display

The obvious bring-up instinct — don't reset the display controller, keep what
the bootloader set up — is exactly backwards here. Skipping the MDSS reset
leaves the subsystem's state machines where Linux cannot take them over.

Measured three ways on otherwise identical images:

| MDSS reset | `LANE_CFG1` | Result |
|---|---|---|
| executed | `0x84` | only the left 800 columns, top 16–18 rows |
| skipped | `0x04` | black |
| executed | `0x04` | correct |

Both conditions are necessary. Register-level support: in the black state the
two links' FIFOs are asymmetric; in the working state they match.

**Note:** in the released series this is not a patch. Upstream already executes
the reset; the local tree had a patch *skipping* it, and removing that patch is
all that was needed.

## 5. `clk_rcg2_shared_ops` parks a running PLL

`dispcc-sm8250` used `clk_rcg2_shared_ops` for the MDP clock source. That ops
set parks the clock during init, switching the parent to XO — reasonable for an
unclaimed clock, destructive for one the bootloader is using to scan out.

`clk_rcg2_shared_no_init_park_ops` keeps the shared-update behaviour and skips
the init-time park.

## 6. Reset sequence: use the vendor DT's numbers, not the manual's

`nt36523_reset()` upstream drives two pulses and ends asserted. The vendor DT
for this panel says `<1 10><0 10><1 10><0 10><1 20>` — five pulses ending out of
reset. The five-pulse version works.

Beware: the commonly cited `<1 20><0 200><1 20>` sequence is a generic example
from an MSM8916 board manual, not this panel's specification. Citing it as "the
vendor value" was a mistake made during this bring-up.

## 7. Power rails: order matters more than voltage

The panel stops answering DCS entirely if vddio, vdd, lab and ibb come up in the
wrong order. Two 20 ms settles are part of the sequence: one after vddio, one
after ibb.

Do not skip lab/ibb to "simplify". They are the panel's bias rails.

## 8. Methods that wasted time here

- **Reading registers of an unpowered block hangs the bus.** Reading MDP
  registers before the block is powered took the whole device down more than
  once. Any register poke needs a power-state argument first.
- **Single-boot register dumps are not comparable.** The same image boots
  differently run to run — panel probe timing varied by seconds, and one init
  failure appeared in roughly half of all boots. Take several boots and compare
  the intersection.
- **A truncated source view is not evidence.** Piping a driver through `head`
  and concluding a write never happens is how a wrong conclusion gets written
  down.
- **Name a state by what the screen shows, not by what the registers look
  like.** Register combinations that look healthy are compatible with a black
  panel.
- **A read that returns an error is a result.** Early on, a failed DCS read was
  being reported as success, so every layer looked fine. Making the default case
  return `-EPROTO` instead of `0` is what turned "no error" into "the panel is
  not answering".

## 9. What is still open on the display path

- The 471-command init sequence is copied verbatim from the vendor DT. It works;
  nobody has tried to trim it.
- `LANE_CFG1` is selected by mode, not derived.
- Backlight is at the bootloader's brightness. The KTZ8866 node exists but is
  not linked into the panel because its i2c bus defers.
- Nothing on the DSI command path (patches 0007–0010) was isolated with a
  single-variable run. They are in the working tree, but which of them is
  load-bearing is not established.
