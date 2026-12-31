# Technical Bring-up Notes — TB-9707F (SM8250-AC)

Board-specific constraints for the [kernel drivers](../patches/).

## 1. Native ABL handoff

The native ABL FDT handoff follows [Nioctris’s boot design](https://github.com/Nioctris/legion-y700-g1-linux/blob/main/docs/boot.md). ABL loads the mainline base DTB from Android boot v2 and applies the matching DTBO entry. The board DT exports `&soc` and leaves memory for firmware. Keep model, compatible and board identity consistent. The single-entry overlay carries board ID `0x10008 0` and adds `/soc/lenovo,abl-dtbo-applied`. Use matching boot and DTBO images.

See [deployment notes](deployment.md) for calibration and firmware requirements.

## 2. Bonded Dual-DSI C-PHY Display

- **MDSS Reset & Command-DMA Ordering**: The bootloader leaves `VID_MODE_EN` active for splash scanout. A full MDSS core reset, clearing `VID_MODE_EN` during `dsi_sw_reset()`, programming software-only command triggers (without TE gating), and starting video mode in `atomic_enable()` (after `drm_panel_prepare()`) are required so LP-11 DCS panel initialization succeeds reliably.
- **7nm C-PHY Lane & Clock Configuration**:
  - `REG_DSI_7nm_PHY_CMN_LANE_CFG1` defaults to `0x84` (4-lane D-PHY); 3-lane C-PHY requires `0x04`.
  - `dispcc-sm8250` uses `clk_rcg2_shared_no_init_park_ops` on the MDP clock so boot-time init does not park the active bootloader PLL.
  - In bonded dual-DSI mode, `msm_dsi_phy_enable()` resets both PHYs and skips `restore_state()` for the slave PHY. `dsi_pll_7nm_vco_prepare()` must explicitly mirror the master's `CMN_CLK_CFG0` (`pix_clk_div` / `bit_clk_div`) and `CMN_CLK_CFG1` (`DSICLK_SEL`) onto the slave PHY before enabling the PLL, and `REG_DSI_CPHY_MODE_CTRL` must be written before asserting `DSI_CTRL_ENABLE`.
  - In bonded dual-INTF mode, only the master INTF timing engine is started.
- **Dual-DSI Command Broadcast**: Bonded DSI0/DSI1 command broadcast ensures panel DCS commands reach both links atomically without per-link skew.
- **Panel Power & Reset**: The NT36523 panel requires `vddio` (20 ms settle) → `vdd` → `lab` / `ibb` (20 ms settle) followed by the 5-pulse reset sequence `<1 10><0 10><1 10><0 10><1 20>`.

### Landscape scanout at 120 Hz

The two DSI links carry pixels from the display controller to the panel.
Inside the controller, each source pipe (SSPP) has its own line-width and
clock limits. A plane can exceed a single pipe's fetch budget at 120 Hz
even when the bonded links can drive the panel.

For 90° and 270° rotation, the [SDE rotator](../dts/sm8250-sde-rotator.dtsi)
writes an intermediate framebuffer. The TB-9707F waits for that write to
finish before scanout (`dpu_rot_race` defaults to off). Starting scanout
while the rotator is still writing risks reading incomplete output.
Only one plane per CRTC can use the offline rotator in a frame. The
compositor must handle any additional layers that need rotation.

The plane code transforms the clipped source rectangle into the rotated
buffer's coordinate system. Fetching the entire buffer after clipping
would squeeze the image into the visible area and inflate the bandwidth
estimate. The normal DPU allocator can then split the fetch using two
rectangles on one SSPP (multirect) or a second scaler pipe. It checks each
pipe independently. Both halves read the same completed rotation.

The SM8250 fetch policy raises the low-buffer warning earlier for linear
surfaces and requests bandwidth sooner for scaled, compressed surfaces.
SSPP allocation also favors the previous CRTC so independent display
commits do not repurpose a pipe while it is still fetching a frame.

The rotation path builds on [RetroForge](https://github.com/retroforge-linux/os-build)
and [Armada](https://github.com/armada-os/armada). The completion wait and
split scanout path are TB-9707F adaptations.

### Hardware color management

The SM8250 display post-processing block (DSPP) exposes inverse gamma
through the 256-entry `DEGAMMA_LUT` and a 17 × 17 × 17 gamut table through
the `DPU_3D_LUT` CRTC property. The latter uses DRM color entries with red
varying fastest. A compositor must program these properties to move the
corresponding color transforms off the GPU.

The [Pocknix](https://github.com/shuuri-labs/pocknix-os) implementation
reserves the DSPP at modeset time and keeps it while the CRTC is enabled.
Toggling a color transform can then update the tables without changing
the display topology or forcing another modeset.

## 3. NT36523 TDDI Touch Initialization

Touch and display share the same NT36523 TDDI IC and power rails. Running SPI resets or RAM firmware download during early `spi_driver.probe()` collides with `panel-novatek-nt36523` prepare and DSI bring-up.
When attached as a DRM panel follower, `nt36523_ts` defers all SPI resets, firmware download, ESD polling, and IRQ enable until `.panel_enabled()` and tears down cleanly in `.panel_disabling()` / `remove()`.

## 4. QDSP6 Audio Stack

- **24-bit Container & Routing**: SM8250 ADSP ASM rejects 32 valid-bit streams; playback uses 24-bit samples (`S24_LE` / `S24_3LE`) with `q6asm` V3 format block, 32-bit MI2S slot width on CS35L45 (`IBIT = fs × ch × 32`), `q6routing` `S24_3LE`/`S32_LE` bit-width handling, `q6adm` `endpoint_id_2 = 0xFFFF`, and `u32` sample rate in `q6afe` CDC-DMA (preventing `u16` overflow at 96 kHz).
- **SoundWire RX/TX Asymmetry**: `swr1` (WCD9385 RX DAC) follows PCM sample width, whereas `swr2` (WCD9385 TX ADC) requires 1-bit PDM (`qcom,ports-word-length = 0xff`).
- **44.1 kHz Family PLL & LPASS Core Voting**: On SM8250 `adsp.mbn`, 48/96 kHz MI2S IBIT clocks source from `lpass_aon_cc_pll`, whereas 44.1/88.2/176.4 kHz source from `lpass_audio_cc_pll` under `lpass_audio_hm_gdsc`. Once LPASS macro devices runtime-suspend and devote clocks to 0, enabling a 44.1 kHz MI2S IBIT without holding both `LPASS_CORE_HW_MACRO` and `LPASS_CORE_HW_DCODEC` votes crashes ADSP. `q6afe-dai` votes both blocks while MI2S IBIT is active; `q6afe` handles `0x100f4`/`0x100f6` basic responses; `q6dsp-lpass-clocks` sets drvdata before registering clocks to prevent NULL dereference during ADSP SSR.
- **Headphone Teardown Pop**: Resolved by clearing `ignore_pmdown_time` on DPCM frontends, tracking active WCD Class-H states as a bitmask (with idempotent `PRE_DAC`/`POST_PA` guards), and fixing the `HPHL_DAC` `POST_PMD` HD2 register typo (`_R` → `_L`).
- **Codec teardown**: Clear stale CS35L45 preload state on removal. Synchronize WCD938x slave IRQ dispatch with unbind and release IRQ mappings and domains during teardown.
- **CS35L45 Halo DSP Speaker Protection**: Ported from `CirrusLogic/linux-drivers` for dual-speaker protection (`SPK1`/`SPK2`), adding mailbox/global-error handling, hibernate entry and wake pre/postflight, component remove teardown, `system_dfl_wq` migration, and flushing `dsp_pmd_work` in `cs35l45_global_en_ev(PRE_PMD)` before clearing `GLOBAL_EN` so the Halo DSP reaches `CSPL_PR_PAUSED` instead of stalling in `CSPL_PR_FADE_OUT (2)`.
- **Audio Lifecycle & ADSP SSR Hardening**:
  - `q6afe`/`q6afe-dai`: wait synchronously for `LPASS_CORE_HW_DEVOTE_REQUEST` basic responses, stop AFE ports before disabling IBIT clocks and unvoting MACRO/DCODEC, bound APR waits (`q6wait.h`), abort in-flight waits on teardown, check ADSP readiness before version queries, roll back `q6asm-dai` prepare failures, and use `pm_clk_resume_checked()` across LPASS macros and LPI pinctrl.
  - `pdr_interface`: send synchronous `qmi_txn_wait()` INDACK on `SERVREG_SERVICE_STATE_UP` before invoking client UP callbacks while keeping callback-before-INDACK ordering on `DOWN`.
  - `soundwire/qcom` & `wcd938x`: preserve DT IRQ trigger type with `IRQF_ONESHOT` (preventing `hwirq` `-22` mismatch on rebind), propagate recovery errors, gate SoundWire operations during SSR, pulse `wcd938x_reset()` symmetrically on probe/unbind (asserting on remove to avoid SWR port collisions), and hold the MBHC lock in `wcd_mbhc_deinit()`.
  - `soc-core`: backport upstream fixing duplicate CODEC DAI name UAF across card rebind.

## 5. Iris Gen1

`qcom-iris` replaces `qcom-venus` (`CONFIG_VIDEO_QCOM_VENUS=n`) for V4L2 H.264 4K60 hardware decode. `iris_vdec_qbuf()` defers queueing CAPTURE buffers until streaming starts to match userspace player pipelines (GStreamer / Chromium / Showtime).

Chromium hardware acceleration requires a matching VA driver. Direct V4L2 VP9 produces correct visible pixels and a first EOS event but still reports an empty ERROR/LAST. START on the same fd can stall. Restarting CAPTURE restores frames but misses the second EOS.

## 6. USB-C, PD Passthrough, and DP Alt Mode

- **NB7VPQ904M Redriver**: Board-specific EQ/gain DT properties stabilize SuperSpeed across cable orientations. Registering a `typec_mux` routes DP Alt Mode lane selection. Adding `DEFINE_SIMPLE_DEV_PM_OPS` clears `CHIP_EN` during `s2idle` so its 50 Ω Rx terminations do not hold an upstream SuperSpeed hub port in `DeviceEnumerating` (`Unknown Device`).
- **PM8150B TCPM `PR_SWAP` & Hard Reset**:
  - `qcom_pmic_typec_port_set_cc()` must write `TYPEC_MODE_CFG_REG` (`EN_SNK_ONLY` / `EN_SRC_ONLY` / `TYPEC_DISABLE_CMD`) and pin `TYPEC_CCOUT_CONTROL_REG` during attached `SRC <-> SNK` swaps so `PR_SWAP` (dock or gamepad PD passthrough) completes without Rp–Rp collision or dropping the host role.
  - `qcom_pmic_typec_pdphy` must send Hard Reset with frame type `0` (not `1`, which is Cable Reset), complete TX on `PMIC_PDPHY_SIG_TX_IRQ`, and reset the PHY cleanly on RX `off -> on` transitions.
- **Connector DT**: `altmodes { displayport ... }` must be a direct child of `connector` (sibling of `ports`) so TCPM registers `port0.0` and binds `typec_displayport`; `sink-wait-cap-time-ms = <620>` covers the full USB-PD `tTypeCSinkWaitCap` window for slow PD passthrough accessories.

## 7. Cameras

- **CAMCC Clocks**: Updates `camcc-sm8250` clock support required by the board's CCI/CAMSS camera pipelines.
- **Sensors & VCM**: Adds the front Samsung S5K4H7 4-lane sensor driver (paired with `dts/s5k4h7.dtsi`) and the Giantec GT9768 VCM driver (`gt97xx.c`, based on MediaTek v2 series by Zhi Mao), and updates rear OV13B10 power-on sequencing and lens subdev binding.

The integrated configuration uses built-in CAMCC and GT97xx with the CCI helper.

## 8. System Suspend (`s2idle`) & FastRPC

- **SoC Deep Sleep Interconnect Sync**: CPU-to-DDR interconnect paths in `sm8250.dtsi` are tagged `QCOM_ICC_TAG_ACTIVE_ONLY`, and `&crypto` (`1dfa000.crypto`) is disabled in `sm8250-lenovo-tb9707f.dtsi` because `CONFIG_CRYPTO_DEV_QCE` is marked `BROKEN` in v7.3 and otherwise blocks global `icc_sync_state()`, preventing DDR/CXSD/AOSD sleep.
- **FastRPC `TASK_FREEZABLE` & PD Lifecycle**: Marking userspace `fastrpc_wait_for_response()` waits `TASK_FREEZABLE` prevents the `s2idle` freezer from sending a fake signal to `hexagonrpcd-sdsp` (`-ERESTARTSYS`), which previously crashed SLPI `sensor_process` on resume. The driver also hardens PD completion, static PD ownership, and PDR recovery.

The SCM and FastRPC patches preserve high VMIDs and pair a fixed ADSP heap with context-bank reuse and remoteproc teardown.

## 9. GPU and storage

### Adreno 650 and GPU memory

The Adreno 650 power configuration coordinates ACD, DDR bandwidth votes
and secondary rail selection.

With `CONFIG_TRANSPARENT_HUGEPAGE` enabled, MSM requests a dedicated tmpfs
mount for GEM buffers using the `within_size` policy. A huge page must fit
entirely inside the backing file. Eligible buffers can still use ordinary
pages if huge pages are unavailable.

Under memory pressure, the MSM shrinker can wait for busy GPU buffers to
become idle. The Armada boot profile sets `msm.eviction_can_block=N` to
skip that wait. This can reduce reclaim stalls at the cost of reclaiming
less memory in one pass. Idle buffers remain eligible for eviction when
swap space is available. The kernel default allows waiting. The boot
parameter applies to any root selected during that boot.

When unwinding GPU virtual memory locks, `with_vm_locks()` saves the next
list entry before dropping the current `vm_bo` reference. Releasing the
last reference can unlink and free the current entry immediately.

### Storage and Steam libraries

The UFS driver balances lane clocks across runtime suspend and resume.
For Steam libraries on ext4, `CONFIG_UNICODE` enables the kernel's
case-insensitive filename lookup support. The filesystem must also have
the `casefold` feature and the library directory must carry the `+F`
attribute. Existing directories keep their original lookup behavior
unless explicitly configured.
