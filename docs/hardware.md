# Hardware facts — Lenovo Legion Y700 Gen1 (TB-9707F)

Everything here was read off the device or off its vendor device tree. Where a
value was inferred rather than measured, it says so.

## SoC and memory

| Item | Value |
|---|---|
| SoC | Qualcomm SM8250-AC, kona v2.1 (`QCOM_ID_SM8250`, `0x20001`) |
| Cores | 8, all online under mainline |
| RAM | 8 GiB in three banks: `0x80000000 +0x3bb00000`, `0xc0000000 +0xc0000000`, `0x1_80000000 +0x1_00000000` |
| Storage | UFS, exposed as `sda` (117 GiB). The partition list seen in `/sys` differs between records (`sda1`–`sda10` in one boot, `sda1`–`sda18` in another); the rootfs image lives on `sda18` |
| Bootloader | ABL (Qualcomm UEFI). Rejects device trees that are not its own |

The RAM layout comes from the vendor DT, not from probing. The board `.dts`
hardcodes it because the mainline DT is what the kernel actually uses, and the
bootloader only fills in the DT it was given.

## Display

| Item | Value |
|---|---|
| Panel | Novatek NT36523, single DDIC behind two DSI ports |
| Resolution | 1600 × 2560, 120 Hz |
| Panel size | 118 mm × 190 mm |
| Links | 2 × DSI, 3 lanes each, **C-PHY** |
| Pixel format | RGB888, 8 bpc |
| Traffic mode | burst video, non-continuous clock |
| Mode | 570575 kHz pixel clock, htotal 1724, vtotal 2758 |
| Reset | `tlmm` GPIO 75, active low |
| Orientation | `rotation = <90>` in the DT |

The two links are bonded: DSI0 is master and provides the byte and pixel PLLs,
DSI1 is slave and takes its clock parents from `mdss_dsi0_phy`. Command
transfers are synchronised across the pair, which is why the driver has a
"sync needed" path at all.

`htotal` is per link in the vendor DT (862) and merged in the driver (1724).
Both describe the same panel; do not compare them directly.

## Panel power

Four rails, in this order, with two settling delays:

| # | Rail | Voltage | Delay after enable |
|---|---|---|---|
| 0 | vddio | 1.85 V (`vreg_l14a_1p88`) | 20 ms |
| 1 | vdd | 3.3 V (`vreg_l11c_3p0`) | — |
| 2 | lab | 4.6 V (`pmi8998-lab-ibb` on PM8150L) | — |
| 3 | ibb | 3.8 V (`pmi8998-lab-ibb` on PM8150L) | 20 ms |

A fifth rail, **avdd 5.5 V**, exists in the vendor DT as a fixed regulator
switched by a GPIO. It is not modelled in this DT. The panel works without an
explicit node for it, presumably because the bootloader leaves it on — this is
inferred, not measured.

The panel does not answer DCS if the rails come up in the wrong order. The
symptom is the init sequence timing out with `-110`.

### LAB/IBB

Both live in the PM8150L (SPMI USID 5) and are driven by
`qcom,pmi8998-lab-ibb`:

| Regulator | Base | `PERPH_TYPE` |
|---|---|---|
| LAB | `0xde00` | `0x24` |
| IBB | `0xdc00` | `0x20` |

Interrupt spec is copied from upstream `pmi8998.dtsi` and translated to USID 5.
The register bases were verified on hardware by reading `PERPH_TYPE`.

## Panel reset

The vendor sequence is `<1 10><0 10><1 10><0 10><1 20>`, i.e. five pulses at
10/10/10/10/20 ms. `reset-gpios` is `GPIO_ACTIVE_LOW`, so logical 0 drives the
line high (out of reset) and logical 1 drives it low.

Upstream's `nt36523_reset()` drove two pulses and ended asserted, which does not
match. Patch 0011 fixes that.

## Backlight

| Item | Value |
|---|---|
| Controller | Kinetic KTZ8866 |
| Bus | i2c5, address `0x11`, 400 kHz |
| Enable | `tlmm` GPIO 62, active high |
| Sinks | 5 current sinks |
| Ramp | 128 ms current ramp, 1 ms LED enable ramp |

The node is present but **not wired into the panel node**. The controller sits
behind an i2c bus that defers probing on this board, and a deferred backlight
defers the panel with it. Brightness therefore stays at whatever the bootloader
set until that is sorted out.

## Other i2c devices

| Bus | Address | Device |
|---|---|---|
| i2c0 | `0x55` | TI BQ27Z561 fuel gauge (right battery) |
| i2c5 | `0x11` | KTZ8866 backlight |
| i2c13 | `0x55` | TI BQ27Z561 fuel gauge (left battery) |
| i2c15 | `0x08` | Qualcomm PM8008 PMIC (`tlmm` 84 IRQ, `tlmm` 76 reset) |

The device has two batteries, each with its own gauge. Both are described as
`simple-battery` with the same nameplate values, which is almost certainly wrong
for one of them — unverified.

## Other GPIOs

| GPIO | Use |
|---|---|
| `tlmm` 20 | WLAN enable (QCA6391) |
| `tlmm` 21 | Bluetooth enable (QCA6391) |
| `tlmm` 62 | Backlight enable |
| `tlmm` 75 | Panel reset |
| `tlmm` 76 | PM8008 reset |
| `tlmm` 84 | PM8008 interrupt |
| `tlmm` 109 | Camera reset (unused) |
| PM8150 GPIO 6 | Volume up key |

## Connectivity

| Item | Value |
|---|---|
| Wi-Fi/BT | QCA6391 on PCI, `17cb:1101` (subsystem `17cb:0108`) |
| USB | dwc3 at `a600000`, device mode only in this DT |
| Console | USB gadget CDC-ACM (`ttyGS0`) — **no UART is wired out** |

The console fact is the single most important one for bring-up: with no UART,
`earlycon` is the only output until the gadget enumerates, and if the gadget
never comes up there is no output at all.

## What the vendor DT declares that this one does not

- `avdd` 5.5 V fixed regulator for the panel (see above).
- `qcom,pbs@7200` under the PM8150B — power brick service, not ported.
- The KTZ8866 backlight link from the panel node.
- `interconnects` on the CPU frequency domain, which is why `cpufreq` does not
  probe (`qcom-cpufreq-hw: Failed to find icc paths`).
