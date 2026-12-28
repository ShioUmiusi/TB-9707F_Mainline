# Hardware Reference — Lenovo Legion Y700 (2022, TB-9707F)

Board-level hardware facts for the Lenovo Legion Y700 Gen 1 (`TB-9707F`), verified against the stock DTBO and live mainline Linux 7.3 bring-up.

## SoC, Memory, and Storage

| Subsystem | Specification |
|---|---|
| SoC | Qualcomm SM8250-AC (Snapdragon 870, `QCOM_ID_SM8250` rev `0x20001`, 8 cores) |
| RAM | 8 GiB across three memory banks (`0x80000000+0x3bb00000`, `0xc0000000+0xc0000000`, `0x180000000+0x100000000`) |
| Primary Storage | UFS (`&ufs_mem_hc`) |
| Removable Storage | microSD (`&sdhc_2`, 4-bit, card-detect `tlmm` GPIO 77 active-low) |
| Bootloader | Qualcomm ABL (UEFI) applies the matching DTBO and supplies memory banks to the mainline DTB. The banks above describe the local 8 GB unit. See [12 GB boot evidence](bringup.md) for the independent device. |

## Display & Touch (TDDI)

| Item | Specification |
|---|---|
| Panel / TDDI | Novatek NT36523 (single DDIC behind bonded dual-DSI) |
| Resolution / Refresh | 1600 × 2560 @ 120 Hz, 118 mm × 190 mm, RGB888 (8 bpc), `rotation = <90>` |
| DSI Links | 2 × DSI, 3 lanes each, **C-PHY**, burst video mode, non-continuous clock |
| Clocking | Bonded master/slave: `mdss_dsi0_phy` drives byte/pixel PLLs for both `dsi0` and `dsi1` |
| Panel Power Rails | `vddio` 1.85 V (`vreg_l14a_1p88`, 20 ms settle) → `vdd` 3.3 V (`vreg_l11c_3p0`) → `lab` 4.6 V / `ibb` 3.8 V (`pmi8998-lab-ibb` on PM8150L, 20 ms settle) |
| Panel Reset | `tlmm` GPIO 75 (`GPIO_ACTIVE_LOW`), 5-pulse vendor sequence `<1 10><0 10><1 10><0 10><1 20>` |
| Backlight | Kinetic KTZ8866 (`i2c5` @ `0x11`, enable `tlmm` GPIO 62 active-high, 5 current sinks) |
| Touch & Pen | Novatek NT36523 SPI (`spi14` CS0, shares TDDI rails with panel; uses DRM `panel_follower` `.panel_enabled` / `.panel_disabling`) |

## Audio

| Path | Hardware & Bus | Notes |
|---|---|---|
| Speakers | 2 × Cirrus Logic CS35L45 (`i2c4` @ `0x30`, `0x31`) | `PRIMARY_MI2S_RX` (32-bit TDM/I2S slots, ASP slave), Cirrus DSP firmware |
| 3.5 mm Jack & Dual Mic | Qualcomm WCD9385 (`swr1` RX / `swr2` TX SoundWire) | `RX_CODEC_DMA_RX_0` / `TX_CODEC_DMA_TX_3`; 1-bit PDM on TX (`DEC0` AMIC3 + `DEC1` AMIC1) |
| Clock Domains | `lpass_aon_cc_pll` (48/96 kHz) / `lpass_audio_cc_pll` (44.1/88.2 kHz) | 44.1 kHz family requires `LPASS_CORE_HW_MACRO` + `LPASS_CORE_HW_DCODEC` votes |

## USB-C, PD, and DisplayPort Alt Mode

| Component | Bus / Address | Role |
|---|---|---|
| Controller & PHYs | DWC3 (`a600000.usb`), QMP Combo PHY (`88e8000.phy`), SNPS HS PHY (`88e3000.phy`) | Dual-role USB 3.0 (device / host) + DisplayPort |
| Type-C / PD | PM8150B Type-C & PDPHY (`&pm8150b_typec`, `vdd-pdphy` `vreg_l2a_3p1`) | Dual power/data role, USB-PD (`PR_SWAP`, `sink-wait-cap-time-ms = <620>`) |
| Redriver / Mux | ON Semi NB7VPQ904M (`i2c4` @ `0x19`) | Board EQ/gain settings, orientation/mode switch, system sleep `CHIP_EN` PM |
| DP Controller | MDSS DP (`&mdss_dp`, `ae90000.displayport-controller`) | 2-lane HBR2 + USB 3.0 concurrent (Pin Assignment D) |
| Console | USB Gadget CDC-ACM (`ttyGS0`) | No physical UART pads are exposed |

## Bus Device Inventory

| Bus | Address | Device | Driver / Subsystem |
|---|---|---|---|
| `i2c4` | `0x19` | ON Semi NB7VPQ904M | `nb7vpq904m` (USB-C / DP linear redriver) |
| `i2c4` | `0x30`, `0x31` | 2 × Cirrus Logic CS35L45 | `cs35l45` (stereo smart speakers) |
| `i2c5` | `0x11` | Kinetic KTZ8866 | `ktz8866` (display backlight) |
| `i2c15` | `0x55` | TI BQ27Z561 | `bq27xxx_battery` (fuel gauge) |
| `i2c16` | `0x5a` | Awinic AW8697 | `aw8697` (haptic actuator) |
| `i2c17` | `0x5b` | Awinic AW8697 | `aw8697` (haptic actuator) |
| `spi14` | CS0 | Novatek NT36523 | `nt36523_ts` (touchscreen & stylus) |
| `swr1` / `swr2` | `0:4` / `0:3` | Qualcomm WCD9385 | `wcd938x` (3.5 mm audio & microphones) |
| `pcie0` | `17cb:1101` | Qualcomm QCA6391 | `ath11k_pci` (Wi-Fi) + `hci_qca` (Bluetooth) |

## Power, Keys, and Thermals

- **PMICs**: PM8150 (main), PM8150B (USB-C / PD / SMB5 charger / VBUS boost), PM8150L (LAB/IBB display bias, GPIOs, ADC).
- **Buttons & Switches**: Volume Up (`pm8150_gpios` 6, active-low), Power/Volume Down (PM8150 PON), Game Mode hardware slide switch (`tlmm` GPIO 24, active-low, `SW_KEYPAD_SLIDE`).
- **Thermal Zones**: 7 board thermistors exposed via `&pm8150_adc_tm` (`xo-therm`, `board-therm`, `skin-therm`, `mmw-pa1`) and `&pm8150l_adc_tm` (`camera-therm`, `skin-msm-therm`, `mmw-pa2`).
- **Sensors**: SLPI DSP via FastRPC (`/dev/fastrpc-sdsp`) → `hexagonrpcd` → QRTR → `libssc` → `iio-sensor-proxy`.
