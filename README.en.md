# TB-9707F Mainline Linux

[中文](README.md) | [English](README.en.md)

Mainline Linux kernel port for **Lenovo Legion Y700 (2022, TB-9707F)** with Snapdragon 870 (SM8250-AC). The board uses a dual-DSI portrait panel, an SPI digitizer and Adreno graphics. The kernel is shared by [Ubuntu](https://github.com/ShioUmiusi/TB-9707F_Ubuntu) and [Armada](https://github.com/ShioUmiusi/TB-9707F_Armada).

> [!WARNING]
> **Back up the entire original `persist` partition before flashing.** This project relies on the calibration data unique to your device. Keep the backup off the device. Never erase this partition or overwrite it with a backup from another device.

## Repository layout

| Feature | Files |
| --- | --- |
| Hardware | The [hardware reference](docs/hardware.md) and [device tree](dts/README.md) describe the dual-DSI panel, touch, audio and sensors. Both 8 GB and 12 GB models use the memory layout provided by the bootloader. |
| Drivers | The [board configuration](config/y700.config) builds drivers into the kernel. [Patches](patches/) and [porting notes](docs/bringup.md) cover display, graphics, audio and power management. |
| Boot | [Deployment notes](docs/deployment.md) explain boot image and DTBO pairing, [firmware](https://github.com/ShioUmiusi/TB-9707F_Firmware) and device-specific calibration. |

## Upstream and acknowledgements

Thanks to QingTin-YL, [Nioctris](https://github.com/Nioctris/legion-y700-g1-linux) and no7749 for testing. Nioctris contributed the ABL handoff design, A650 BCM table and Iris groundwork.

- GPU / DSPP / DPU — [Pocknix](https://github.com/shuuri-labs/pocknix-os), [Armada](https://github.com/armada-os/armada), [RetroForge](https://github.com/retroforge-linux/os-build), Rob Clark, Wentao Liang, Akhil P Oommen, Jie Zhang, shuuri-labs, sunshineinabox, Philippe Simons, virtudude, ShioUmiusi
- USB / Type-C — Chaz Bailey, John Keeping, Neil Armstrong, Vladislav
- ASoC / DSP — [Cirrus Logic](https://github.com/CirrusLogic/linux-drivers), James Schulman, Val Packett, Tyler Baker
- SCM / UFS — Ramon Jesus Miranda, Nitin Rawat
- FastRPC — Shawn Guo, Loïc Minier
- Iris / GT97xx — Neil Armstrong, Zhi Mao
- NT36523 — Novatek, [enij90](https://github.com/enij90/armada-tb321fu), GUF296, Armada
- AW8697 / LED — AWINIC Technology, Xiaomi elish
- PM8150B — Teguh Sobirin, Caleb Connolly (PMI8998)
- CLK — [Yong Zhang](https://lore.kernel.org/r/20261214-rcg-v7-v11-2-dde6d57773d9@163.com)

## Disclaimer

- Unofficial community port; not affiliated with or endorsed by Lenovo or Qualcomm.
- Flashing a non-stock kernel voids the warranty and can render the device unbootable or cause data loss.
- Provided as is, without warranty of any kind. Use at your own risk.
- Check local laws and warranty terms before flashing, keep a restorable stock image, and ensure the bootloader is unlocked.

## License

See [LICENSE.md](LICENSE.md) and the SPDX identifier in each file.
