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
| 显示 1600×2560@120、DSI、背光 | 可用 |
| 触摸（NT36523） | 可用 |
| GPU（Adreno 650，Turnip） | 可用 |
| 视频硬解 | 可用 |
| 音频：扬声器、耳机孔、麦克风 | 可用 |
| 震动（2× AW8697） | 可用 |
| Wi-Fi、蓝牙 | 可用 |
| 传感器（SLPI，经 fastrpc） | 可用 |
| 温区、电量计、UFS、TF 卡、USB OTG 主机 | 可用 |
| 后摄 OV13B10 + GT9768 VCM | 仅开发树，本仓未含 |
| 前摄 S5K4H7 | 无驱动 |
| SMB1396 电荷泵 | 无驱动；充电上限约 9 V / 1 A |

## 免责声明

- 本项目非官方，与联想（Lenovo）、高通（Qualcomm）无隶属或背书关系。
- 刷写非原厂内核会使保修失效，并可能导致设备无法开机、数据丢失。
- 软件按「现状」提供，不附带任何明示或暗示担保；使用风险由使用者承担。
- 刷写前自行确认所在地区的法律与保修条款，并保留可回刷的原厂镜像。
- 设备前提：bootloader 必须已解锁（解锁会清空数据、可能失去保修，且需在 Android 侧申请解锁文件）；未解锁的设备不要尝试刷写。

## 外部来源与衍生补丁

`patches/` 里有若干补丁并非完全原创，出处列出以便审阅者核实：

| 补丁 | 性质 | 出处 / 原作者 | 处理 |
|---|---|---|---|
| 0021 | 外部作者（早于我们） | Chaz Bailey `<charles.s.bailey@gmail.com>`，USB 列表 v2，2026-10-16 | 保留作者与 SoB，附 lore 链接 |
| 0026 | 外部作者 | John Keeping `<jkeeping@inmusicbrands.com>`，2025-07-10 RFC，dwc3 USB_ROLE_NONE | 原样携带，非我方提交 |
| 0020 | 基于上游改写 | 上游 "[PATCH v4 2/2] power: supply: qcom_smbx: add SMB5 support"（2026-08-20）；init 序列取自 vendor | rebase 到 7.3.4 后重写 |
| 0017 | 基于第三方项目 | 驱动来自 armada-os TB321FU 树（同控制器） | 本板 5 处适配 |
| 0018 | 基于 vendor | 由 Android vendor 驱动移植 | 改写并适配本板 |
| 0016 | 基于上游 + vendor | pmi8998 charger 驱动 + vendor downstream init 序列 | 重写为本板 PM8150B 驱动 |

另：0011/0012/0013（nt36523 面板 reset/供电/init 时序）与 0025（nb7 均衡数值）的参数取自 vendor DT/DTBO，代码自研、仅数值来源；0027（nb7 typec-mux 注册）为独立实现，注明 Neil Armstrong 2024-06 v2 广播系列为先验（未合并）。

## 致谢
- [Cirrus CS35L45 驱动](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/sound/soc/codecs/cs35l45.c)
- [linux-msm/hexagonrpc](https://github.com/linux-msm/hexagonrpc)、[linux-msm/qbootctl](https://github.com/linux-msm/qbootctl)
- [sm8250-xiaomi-elish-common.dtsi](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/arch/arm64/boot/dts/qcom/sm8250-xiaomi-elish-common.dtsi)：板级参数比对来源
- [armada-os](https://github.com/armada-os/armada)：游戏会话组件来源

## 许可

内核代码与设备树：GPL-2.0-only。见 `LICENSE.md`。
