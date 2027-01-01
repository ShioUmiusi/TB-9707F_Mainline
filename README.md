# TB-9707F Mainline Linux

[中文](README.md) | [English](README.en.md)

面向 **联想拯救者 Y700（2022，TB-9707F，骁龙 870 / SM8250-AC）** 的主线 Linux 内核移植。板级适配覆盖双 DSI 竖屏、SPI 触摸、Adreno 图形及其他外设。[Ubuntu](https://github.com/ShioUmiusi/TB-9707F_Ubuntu) 和 [Armada](https://github.com/ShioUmiusi/TB-9707F_Armada) 共用这套内核。

> [!WARNING]
> **刷机前请务必完整备份本机的原厂 `persist` 分区。** 本项目依赖该分区中设备独有的校准数据。请将备份妥善保存在设备之外，切勿擦除该分区或用其他设备的备份覆盖。

## 仓库结构

| 功能 | 仓库文件 |
| --- | --- |
| 板级硬件 | [硬件参考](docs/hardware.md)和[设备树](dts/README.md)描述双 DSI 屏幕、触摸、音频和传感器。8 GB 与 12 GB 机型共用设备树，内存布局由引导程序提供。 |
| 内核驱动 | [板级配置](config/y700.config)采用全内建驱动。[驱动补丁](patches/)及[移植说明](docs/bringup.md)涵盖显示、GPU、音频和电源管理。 |
| 启动与固件 | [部署说明](docs/deployment.md)介绍启动镜像与 DTBO 的配对要求，以及[固件](https://github.com/ShioUmiusi/TB-9707F_Firmware)和本机校准数据的用途。 |

## 上游与致谢

感谢 QingTin-YL、[Nioctris](https://github.com/Nioctris/legion-y700-g1-linux) 和 no7749 参与测试。Nioctris 提供了 ABL 启动方案、A650 BCM 表和 Iris 适配基础。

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

## 免责声明

- 本项目为社区非官方移植，与联想（Lenovo）、高通（Qualcomm）无隶属或背书关系。
- 刷写非原厂内核会使保修失效，并可能导致设备无法开机或数据丢失。
- 软件按「现状」提供，不附带任何明示或暗示担保；使用风险由使用者自行承担。
- 刷写前请确认当地法律与保修条款，并自行保留可回刷的原厂镜像；设备须已解锁 bootloader。


## 许可

详见 [LICENSE.md](LICENSE.md) 和各文件的 SPDX 标识。
