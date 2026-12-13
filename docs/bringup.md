# Technical Bring-up Notes — TB-9707F (SM8250-AC)

Architectural constraints and root causes behind the patch series in `patches/` (`0001`–`0048`).

## 1. Embedded Device Tree (`0004`)

Qualcomm ABL validates the device tree appended to `boot.img` and refuses to boot a mainline DTB directly.
The image therefore boots with the stock vendor DTB at the tail of `boot.img`, while `setup_arch()` redirects `__fdt_pointer` to the mainline board DTB linked into the kernel binary (`y700_dtb.S`) before `setup_machine_fdt()`.
`linux,initrd-start` and `linux,initrd-end` are copied out of the vendor FDT after `paging_init()` so the initramfs remains reachable.

## 2. Bonded Dual-DSI C-PHY Display (`0005`–`0014`, `0028`, `0037`–`0039`)

- **MDSS Reset & Command-DMA Ordering**: The bootloader leaves `VID_MODE_EN` active for splash scanout. A full MDSS core reset, clearing `VID_MODE_EN` during `dsi_sw_reset()`, programming software-only command triggers (without TE gating), and starting video mode in `atomic_enable()` (after `drm_panel_prepare()`) are required so LP-11 DCS panel initialization succeeds reliably.
- **7nm C-PHY Lane & Clock Configuration**:
  - `REG_DSI_7nm_PHY_CMN_LANE_CFG1` defaults to `0x84` (4-lane D-PHY); 3-lane C-PHY requires `0x04`.
  - `dispcc-sm8250` uses `clk_rcg2_shared_no_init_park_ops` on the MDP clock so boot-time init does not park the active bootloader PLL.
  - In bonded dual-DSI mode, `msm_dsi_phy_enable()` resets both PHYs and skips `restore_state()` for the slave PHY. `dsi_pll_7nm_vco_prepare()` must explicitly mirror the master's `CMN_CLK_CFG0` (`pix_clk_div` / `bit_clk_div`) and `CMN_CLK_CFG1` (`DSICLK_SEL`) onto the slave PHY before enabling the PLL, and `REG_DSI_CPHY_MODE_CTRL` must be written before asserting `DSI_CTRL_ENABLE`.
  - In bonded dual-INTF mode, only the master INTF timing engine is started (`0028`).
- **Panel Power & Reset**: The NT36523 panel requires `vddio` (20 ms settle) → `vdd` → `lab` / `ibb` (20 ms settle) followed by the 5-pulse reset sequence `<1 10><0 10><1 10><0 10><1 20>`.

## 3. NT36523 TDDI Touch Initialization (`0017`, `0031`)

Touch and display share the same NT36523 TDDI IC and power rails. Running SPI resets or RAM firmware download during early `spi_driver.probe()` collides with `panel-novatek-nt36523` prepare and DSI bring-up.
When attached as a DRM panel follower, `nt36523_ts` defers all SPI resets, firmware download, ESD polling, and IRQ enable until `.panel_enabled()` and tears down cleanly in `.panel_disabling()` / `remove()`.

## 4. QDSP6 Audio Stack (`0027`, `0029`–`0030`, `0032`–`0035`, `0040`–`0045`)

- **24-bit Container & Routing**: SM8250 ADSP ASM rejects 32 valid-bit streams; playback uses 24-bit samples (`S24_LE` / `S24_3LE`) with `q6asm` V3 format block, 32-bit MI2S slot width on CS35L45 (`IBIT = fs × ch × 32`), `q6routing` `S24_3LE`/`S32_LE` bit-width handling, `q6adm` `endpoint_id_2 = 0xFFFF`, and `u32` sample rate in `q6afe` CDC-DMA (preventing `u16` overflow at 96 kHz).
- **SoundWire RX/TX Asymmetry**: `swr1` (WCD9385 RX DAC) follows PCM sample width, whereas `swr2` (WCD9385 TX ADC) requires 1-bit PDM (`qcom,ports-word-length = 0xff`).
- **44.1 kHz Family PLL & LPASS Core Voting**: On SM8250 `adsp.mbn`, 48/96 kHz MI2S IBIT clocks source from `lpass_aon_cc_pll`, whereas 44.1/88.2/176.4 kHz source from `lpass_audio_cc_pll` under `lpass_audio_hm_gdsc`. Once LPASS macro devices runtime-suspend and devote clocks to 0, enabling a 44.1 kHz MI2S IBIT without holding both `LPASS_CORE_HW_MACRO` and `LPASS_CORE_HW_DCODEC` votes crashes ADSP. `q6afe-dai` votes both blocks while MI2S IBIT is active; `q6afe` handles `0x100f4`/`0x100f6` basic responses; `q6dsp-lpass-clocks` sets drvdata before registering clocks to prevent NULL dereference during ADSP SSR.
- **Headphone Teardown Pop**: Resolved by clearing `ignore_pmdown_time` on DPCM frontends, tracking active WCD Class-H states as a bitmask, and fixing the `HPHL_DAC` `POST_PMD` HD2 register typo (`_R` → `_L`).

## 5. Video Decode (`0036`)

`qcom-iris` replaces `qcom-venus` (`CONFIG_VIDEO_QCOM_VENUS=n`) for V4L2 H.264 4K60 hardware decode. `iris_vdec_qbuf()` defers queueing CAPTURE buffers until streaming starts to match userspace player pipelines (GStreamer / Chromium / Showtime).

## 6. USB-C, PD Passthrough, and DP Alt Mode (`0020`–`0026`, `0046`–`0048`)

- **NB7VPQ904M Redriver**: Board-specific EQ/gain DT properties stabilize SuperSpeed across cable orientations (`0023`–`0024`). Registering a `typec_mux` (`0026`) routes DP Alt Mode lane selection. Adding `DEFINE_SIMPLE_DEV_PM_OPS` (`0046`) clears `CHIP_EN` during `s2idle` so its 50 Ω Rx terminations do not hold an upstream SuperSpeed hub port in `DeviceEnumerating` (`Unknown Device`).
- **PM8150B TCPM `PR_SWAP` & Hard Reset**:
  - `qcom_pmic_typec_port_set_cc()` must write `TYPEC_MODE_CFG_REG` (`EN_SNK_ONLY` / `EN_SRC_ONLY` / `TYPEC_DISABLE_CMD`) and pin `TYPEC_CCOUT_CONTROL_REG` during attached `SRC <-> SNK` swaps so `PR_SWAP` (dock or gamepad PD passthrough) completes without Rp–Rp collision or dropping the host role (`0047`).
  - `qcom_pmic_typec_pdphy` must send Hard Reset with frame type `0` (not `1`, which is Cable Reset), complete TX on `PMIC_PDPHY_SIG_TX_IRQ`, and reset the PHY cleanly on RX `off -> on` transitions (`0048`).
- **Connector DT**: `altmodes { displayport ... }` must be a direct child of `connector` (sibling of `ports`) so TCPM registers `port0.0` and binds `typec_displayport`; `sink-wait-cap-time-ms = <620>` covers the full USB-PD `tTypeCSinkWaitCap` window for slow PD passthrough accessories.
