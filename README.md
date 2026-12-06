# TB-9707F 主线内核

[中文](README.md) | [English](README.en.md)

联想拯救者 Y700（2022），TB-9707F，SM8250-AC，主线 Linux 7.3。

## 内容

| 路径 | 内容 |
|---|---|
| `patches/` | 补丁序列，按序打在 v7.3 上；唯一真源 |
| `dts/` | 板级设备树（`sm8250-lenovo-tb9707f.dts`、`.dtsi`） |
| `config/y700.config` | 板级 config 片段，覆盖在 `defconfig` 上 |
| `scripts/build.sh` | config + DTB + `Image` |
| `scripts/pack-boot.sh` | 生成可刷写的 `boot.img` |
| `docs/` | bring-up 记录、硬件事实 |

## 构建

依赖：`aarch64-linux-gnu-` 工具链、`bc`、`bison`、`flex`、`libssl-dev`、`dtc`、v7.3 源码树。

```sh
git clone https://github.com/ShioUmiusi/TB-9707F_Mainline kernel && cd kernel
git clone --depth 1 -b v7.3 https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git tree
cd tree && git am ../patches/*.patch && cp ../dts/sm8250-lenovo-tb9707f.* arch/arm64/boot/dts/qcom/
../scripts/build.sh
```

产物：`build/arch/arm64/boot/Image`、`build/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb`。

DTB 链入内核镜像（补丁 0004），ABL 不接受主线 DT。

## 刷写

```sh
scripts/pack-boot.sh <原厂 boot.img> build/arch/arm64/boot/Image <initramfs.cpio.gz> out/boot.img
fastboot --set-active=a && fastboot flash boot_a out/boot.img && fastboot reboot
```

刷写前先备份原厂 `boot_a`。

## 状态

| 子系统 | 状态 |
|---|---|
| 显示 1600×2560@120、DSI、背光 | 可用（已知罕见 DSI PLL 锁相位故障，约 0.04%，暂无法复现，不影响其它子系统） |
| 触摸（NT36523） | 可用 |
| GPU（Adreno 650，Turnip） | 可用 |
| 视频硬解 | 可用 |
| 音频：扬声器、耳机孔、麦克风 | 可用 |
| 震动（2× AW8697） | 可用 |
| Wi-Fi、蓝牙 | 可用 |
| 传感器（SLPI，经 fastrpc） | 可用 |
| 温区、电量计、UFS、TF 卡、USB OTG 主机 | 可用 |
| USB-C：角色切换、SuperSpeed（含扩展坞 / 反向）、redriver 均衡 | 可用 |
| 后摄 OV13B10 + GT9768 VCM | WIP |
| 前摄 S5K4H7 | WIP |
| SMB1396 电荷泵 | WIP |

## 免责声明

- 本项目非官方，与联想（Lenovo）、高通（Qualcomm）无隶属或背书关系。
- 刷写非原厂内核会使保修失效，并可能导致设备无法开机、数据丢失。
- 软件按「现状」提供，不附带任何明示或暗示担保；使用风险由使用者承担。
- 刷写前自行确认所在地区的法律与保修条款，并保留可回刷的原厂镜像。
- 设备前提：bootloader 必须已解锁（解锁会清空数据、可能失去保修，且需在 Android 侧申请解锁文件）；未解锁的设备不要尝试刷写。

## 致谢

- [Cirrus CS35L45 驱动](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/sound/soc/codecs/cs35l45.c)
- [linux-msm/hexagonrpc](https://github.com/linux-msm/hexagonrpc)、[linux-msm/qbootctl](https://github.com/linux-msm/qbootctl)
- [sm8250-xiaomi-elish-common.dtsi](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/arch/arm64/boot/dts/qcom/sm8250-xiaomi-elish-common.dtsi)：板级参数比对来源
- [armada-os](https://github.com/armada-os/armada)：游戏会话组件来源；NT36523 触摸驱动（`0017`）亦改编自其 TB321FU 树
- Chaz Bailey <charles.s.bailey@gmail.com>：`0021`（nb7vpq904m 移除修复，USB 列表 v2，2026-10-16）
- John Keeping <jkeeping@inmusicbrands.com>：`0026`（dwc3 `USB_ROLE_NONE`，2025-07-10 RFC）
- qcom_smbx SMB5 系列（`[PATCH v4 2/2]`，2026-08-20）：`0020` 的基础
- Awinic vendor 驱动：`0018`（AW8697 haptic）移植来源
- 上游 `pmi8998` charger 驱动与 vendor init 序列：`0016`（PM8150B）基础
- vendor DT/DTBO：`0011`–`0013`（nt36523 面板）与 `0025`（nb7 均衡）的板级参数来源
- Neil Armstrong：`0027`（nb7 typec-mux 注册）所注明之先验（2024-06 v2 广播系列）
- Val Packett <val@packett.cool>：`0028`（q6afe clk vote 响应类型回移，源自上游 `[PATCH v2 0/6]`，CVE-2026-142824）

## 许可

内核代码与设备树：GPL-2.0-only。见 `LICENSE.md`。
