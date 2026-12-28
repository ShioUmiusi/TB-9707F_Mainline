# Technical Bring-up Notes — TB-9707F (SM8250-AC)

Architectural constraints and root causes behind the patch series in `patches/` (70 patches, 0001–0003 and 0005–0071).

## 1. Native ABL handoff (`0003`)

The native ABL FDT handoff follows [Nioctris’s boot design](https://github.com/Nioctris/legion-y700-g1-linux/blob/main/docs/boot.md). ABL loads the mainline base DTB from Android boot v2 and applies the matching DTBO entry. The board DT exports `&soc` and leaves memory for firmware. Keep model, compatible and board identity consistent. The single-entry overlay carries board ID `0x10008 0` and adds `/soc/lenovo,abl-dtbo-applied`. Local 8 GB validation was followed by an [independent 12 GB boot](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/1#issuecomment-8156321117) using b723c93 (70 patches) with the same overlay ID. Do not select a board by RAM size. Use both images from one build.

The same 12 GB report confirmed Halo DSP Protection and stereo on Arch with manually applied 38268d2 UCM at 24-bit/48 kHz. Automatic rotation and the new provisioning tools were outside that test. See [deployment checks](deployment.md) for template selection, calibration, firmware and the physical orientation retest.

## 2. Bonded Dual-DSI C-PHY Display (`0005`–`0014`, `0028`, `0037`–`0039`, `0055`)

- **MDSS Reset & Command-DMA Ordering**: The bootloader leaves `VID_MODE_EN` active for splash scanout. A full MDSS core reset, clearing `VID_MODE_EN` during `dsi_sw_reset()`, programming software-only command triggers (without TE gating), and starting video mode in `atomic_enable()` (after `drm_panel_prepare()`) are required so LP-11 DCS panel initialization succeeds reliably.
- **7nm C-PHY Lane & Clock Configuration**:
  - `REG_DSI_7nm_PHY_CMN_LANE_CFG1` defaults to `0x84` (4-lane D-PHY); 3-lane C-PHY requires `0x04`.
  - `dispcc-sm8250` uses `clk_rcg2_shared_no_init_park_ops` on the MDP clock so boot-time init does not park the active bootloader PLL.
  - In bonded dual-DSI mode, `msm_dsi_phy_enable()` resets both PHYs and skips `restore_state()` for the slave PHY. `dsi_pll_7nm_vco_prepare()` must explicitly mirror the master's `CMN_CLK_CFG0` (`pix_clk_div` / `bit_clk_div`) and `CMN_CLK_CFG1` (`DSICLK_SEL`) onto the slave PHY before enabling the PLL, and `REG_DSI_CPHY_MODE_CTRL` must be written before asserting `DSI_CTRL_ENABLE`.
  - In bonded dual-INTF mode, only the master INTF timing engine is started (`0028`).
- **Dual-DSI Command Broadcast (`0055`)**: Bonded DSI0/DSI1 command broadcast ensures panel DCS commands reach both links atomically without per-link skew.
- **Panel Power & Reset**: The NT36523 panel requires `vddio` (20 ms settle) → `vdd` → `lab` / `ibb` (20 ms settle) followed by the 5-pulse reset sequence `<1 10><0 10><1 10><0 10><1 20>`.

## 3. NT36523 TDDI Touch Initialization (`0017`, `0031`)

Touch and display share the same NT36523 TDDI IC and power rails. Running SPI resets or RAM firmware download during early `spi_driver.probe()` collides with `panel-novatek-nt36523` prepare and DSI bring-up.
When attached as a DRM panel follower, `nt36523_ts` defers all SPI resets, firmware download, ESD polling, and IRQ enable until `.panel_enabled()` and tears down cleanly in `.panel_disabling()` / `remove()`.

## 4. QDSP6 Audio Stack (`0027`, `0029`–`0030`, `0032`–`0035`, `0040`–`0045`, `0049`–`0054`, `0060`–`0061`)

- **24-bit Container & Routing**: SM8250 ADSP ASM rejects 32 valid-bit streams; playback uses 24-bit samples (`S24_LE` / `S24_3LE`) with `q6asm` V3 format block, 32-bit MI2S slot width on CS35L45 (`IBIT = fs × ch × 32`), `q6routing` `S24_3LE`/`S32_LE` bit-width handling, `q6adm` `endpoint_id_2 = 0xFFFF`, and `u32` sample rate in `q6afe` CDC-DMA (preventing `u16` overflow at 96 kHz).
- **SoundWire RX/TX Asymmetry**: `swr1` (WCD9385 RX DAC) follows PCM sample width, whereas `swr2` (WCD9385 TX ADC) requires 1-bit PDM (`qcom,ports-word-length = 0xff`).
- **44.1 kHz Family PLL & LPASS Core Voting**: On SM8250 `adsp.mbn`, 48/96 kHz MI2S IBIT clocks source from `lpass_aon_cc_pll`, whereas 44.1/88.2/176.4 kHz source from `lpass_audio_cc_pll` under `lpass_audio_hm_gdsc`. Once LPASS macro devices runtime-suspend and devote clocks to 0, enabling a 44.1 kHz MI2S IBIT without holding both `LPASS_CORE_HW_MACRO` and `LPASS_CORE_HW_DCODEC` votes crashes ADSP. `q6afe-dai` votes both blocks while MI2S IBIT is active; `q6afe` handles `0x100f4`/`0x100f6` basic responses; `q6dsp-lpass-clocks` sets drvdata before registering clocks to prevent NULL dereference during ADSP SSR.
- **Headphone Teardown Pop**: Resolved by clearing `ignore_pmdown_time` on DPCM frontends, tracking active WCD Class-H states as a bitmask (with idempotent `PRE_DAC`/`POST_PA` guards in `0053`), and fixing the `HPHL_DAC` `POST_PMD` HD2 register typo (`_R` → `_L`).
- **Codec teardown (`0060`–`0061`)**: Clear stale CS35L45 preload state on removal. Synchronize WCD938x slave IRQ dispatch with unbind and release IRQ mappings and domains during teardown.
- **CS35L45 Halo DSP Speaker Protection (`0049`)**: Ported from `CirrusLogic/linux-drivers` (`2edc3abcd`) for dual-speaker protection (`SPK1`/`SPK2`), adding mailbox/global-error handling, hibernate entry and wake pre/postflight, component remove teardown, `system_dfl_wq` migration, and flushing `dsp_pmd_work` in `cs35l45_global_en_ev(PRE_PMD)` before clearing `GLOBAL_EN` so the Halo DSP reaches `CSPL_PR_PAUSED` instead of stalling in `CSPL_PR_FADE_OUT (2)`.
- **Audio Lifecycle & ADSP SSR Hardening (`0044`–`0045`, `0050`–`0054`)**:
  - `q6afe`/`q6afe-dai` (`0044`, `0045`, `0050`): wait synchronously for `LPASS_CORE_HW_DEVOTE_REQUEST` basic responses, stop AFE ports before disabling IBIT clocks and unvoting MACRO/DCODEC, bound APR waits (`q6wait.h`), abort in-flight waits on teardown, check ADSP readiness before version queries, roll back `q6asm-dai` prepare failures, and use `pm_clk_resume_checked()` across LPASS macros and LPI pinctrl.
  - `pdr_interface` (`0051`): send synchronous `qmi_txn_wait()` INDACK on `SERVREG_SERVICE_STATE_UP` before invoking client UP callbacks while keeping callback-before-INDACK ordering on `DOWN`.
  - `soundwire/qcom` (`0052`) & `wcd938x` (`0053`): preserve DT IRQ trigger type with `IRQF_ONESHOT` (preventing `hwirq` `-22` mismatch on rebind), propagate recovery errors, gate SoundWire operations during SSR, pulse `wcd938x_reset()` symmetrically on probe/unbind (asserting on remove to avoid SWR port collisions), and hold the MBHC lock in `wcd_mbhc_deinit()`.
  - `soc-core` (`0054`): backport upstream `33a130f6ed8c` fixing duplicate CODEC DAI name UAF across card rebind.

## 5. Iris Gen1 (`0036`, `0067`–`0069`)

`qcom-iris` replaces `qcom-venus` (`CONFIG_VIDEO_QCOM_VENUS=n`) for V4L2 H.264 4K60 hardware decode. `iris_vdec_qbuf()` defers queueing CAPTURE buffers until streaming starts to match userspace player pipelines (GStreamer / Chromium / Showtime).

H.264 Baseline and HEVC Main 8-bit encode passed 96-frame tests at 640×368, 24 fps, level 3.1. Chromium 156 with a matching VA driver passed seek, EOS and replay on AVC, HEVC Main/Main10 and VP9 P0/P2. The driver is a separate userspace dependency. Direct V4L2 VP9 produces correct visible pixels and a first EOS event but still reports an empty ERROR/LAST. START on the same fd can stall. Restarting CAPTURE restores frames but misses the second EOS.

## 6. USB-C, PD Passthrough, and DP Alt Mode (`0020`–`0026`, `0046`–`0048`)

- **NB7VPQ904M Redriver**: Board-specific EQ/gain DT properties stabilize SuperSpeed across cable orientations (`0023`–`0024`). Registering a `typec_mux` (`0026`) routes DP Alt Mode lane selection. Adding `DEFINE_SIMPLE_DEV_PM_OPS` (`0046`) clears `CHIP_EN` during `s2idle` so its 50 Ω Rx terminations do not hold an upstream SuperSpeed hub port in `DeviceEnumerating` (`Unknown Device`).
- **PM8150B TCPM `PR_SWAP` & Hard Reset**:
  - `qcom_pmic_typec_port_set_cc()` must write `TYPEC_MODE_CFG_REG` (`EN_SNK_ONLY` / `EN_SRC_ONLY` / `TYPEC_DISABLE_CMD`) and pin `TYPEC_CCOUT_CONTROL_REG` during attached `SRC <-> SNK` swaps so `PR_SWAP` (dock or gamepad PD passthrough) completes without Rp–Rp collision or dropping the host role (`0047`).
  - `qcom_pmic_typec_pdphy` must send Hard Reset with frame type `0` (not `1`, which is Cable Reset), complete TX on `PMIC_PDPHY_SIG_TX_IRQ`, and reset the PHY cleanly on RX `off -> on` transitions (`0048`).
- **Connector DT**: `altmodes { displayport ... }` must be a direct child of `connector` (sibling of `ports`) so TCPM registers `port0.0` and binds `typec_displayport`; `sink-wait-cap-time-ms = <620>` covers the full USB-PD `tTypeCSinkWaitCap` window for slow PD passthrough accessories.

## 7. Cameras (`0057`–`0058`)

- **CAMCC Clocks (`0057`)**: Updates `camcc-sm8250` clock support required by the board's CCI/CAMSS camera pipelines.
- **Sensors & VCM (`0058`)**: Adds the front Samsung S5K4H7 4-lane sensor driver (paired with `dts/s5k4h7.dtsi`) and the Giantec GT9768 VCM driver (`gt97xx.c`, based on MediaTek v2 series by Zhi Mao), and updates rear OV13B10 power-on sequencing and lens subdev binding.

The integrated configuration uses built-in CAMCC and GT97xx with the CCI helper (`0062`). Camera preview and orientation were validated on an earlier build. The built-in transition has boot coverage only.

## 8. System Suspend (`s2idle`) & FastRPC (`0056`, `0059`)

- **SoC Deep Sleep Interconnect Sync (`0056` + board DT)**: CPU-to-DDR interconnect paths in `sm8250.dtsi` are tagged `QCOM_ICC_TAG_ACTIVE_ONLY` (`0056`), and `&crypto` (`1dfa000.crypto`) is disabled in `sm8250-lenovo-tb9707f.dtsi` because `CONFIG_CRYPTO_DEV_QCE` is marked `BROKEN` in v7.3 and otherwise blocks global `icc_sync_state()`, preventing DDR/CXSD/AOSD sleep.
- **FastRPC `TASK_FREEZABLE` & PD Lifecycle (`0059`)**: Marking userspace `fastrpc_wait_for_response()` waits `TASK_FREEZABLE` prevents the `s2idle` freezer from sending a fake signal to `hexagonrpcd-sdsp` (`-ERESTARTSYS`), which previously crashed SLPI `sensor_process` on resume. Patch `0059` also hardens PD completion, static PD ownership, and PDR recovery.

The SCM and FastRPC patches (`0070`–`0071`) preserve high VMIDs and pair a fixed ADSP heap with context-bank reuse and remoteproc teardown. Normal boot, sensor rotation and RTC resume exercised the integrated stack. Forced SSR cleanup and platform sleep residency remain unverified.

## 9. GPU and storage

- `0063`–`0065` combine seven A650 OPPs with ACD, DDR votes, secondary rail selection and boot vote cleanup. GMU initialization, rendering and return to 305 MHz passed. Individual ACD readback and performance attribution were outside the test.
- `0066` balances UFS lane clocks. After each of three direct reads, runtime suspend completed and all ten monitored UFS clocks returned to zero.

A650 and Iris adaptations draw on [Nioctris's Y700 work](https://github.com/Nioctris/legion-y700-g1-linux) (0107, 0105 and Gen1 experiments).
