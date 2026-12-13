# TB-9707F Mainline Linux

[中文](README.md) | [English](README.en.md)

面向 **联想拯救者 Y700（2022，型号 `TB-9707F`，Qualcomm SM8250-AC / 骁龙 870）** 的主线 Linux 7.3 内核移植。

> [!WARNING]
> **状态：WIP（持续开发中）。** 本仓库以基于上游 `torvalds/linux v7.3` 的补丁序列、板级设备树与配置片段形式维护，不维护完整内核 fork，不假定特定发行版或桌面环境。

配套用户态平台文件与 Ubuntu 26.04 根文件系统脚本见 [TB-9707F_Ubuntu](https://github.com/ShioUmiusi/TB-9707F_Ubuntu)。

## 仓库结构

| 路径 | 说明 |
|---|---|
| `patches/` | 按序应用在 Linux `v7.3` 上的 48 个补丁（`0001`–`0048`） |
| `dts/` | 板级设备树（`sm8250-lenovo-tb9707f.dts`、`.dtsi`），详见 [dts/README.md](dts/README.md) |
| `config/y700.config` | 合并在 `arm64 defconfig` 之上的板级配置片段 |
| `scripts/build.sh` | 合并配置、编译内嵌 DTB 与内核镜像 |
| `scripts/pack-boot.sh` | 打包可刷写的 Android `boot.img` |
| `docs/` | 硬件事实（[hardware.md](docs/hardware.md)）与关键根因记录（[bringup.md](docs/bringup.md)） |

## 硬件支持状态

仅在实机验证后标记为可用：

| 子系统 | 状态 | 说明 |
|---|---|---|
| 显示（1600×2560@120Hz、双 DSI C-PHY、背光） | 可用 | NT36523 面板 + KTZ8866 背光，含 7nm bonded C-PHY 同步修复 |
| 触摸与手写笔（NT36523 TDDI） | 可用 | DRM `panel_follower` `.panel_enabled` 延迟初始化 |
| GPU（Adreno 650 / Turnip） | 可用 | — |
| 视频硬解（`qcom-iris` V4L2） | 可用 | H.264 4K60 硬解可用（`qcom-venus` 已禁用） |
| 音频（双 CS35L45 外放、WCD9385 3.5 mm 耳机、双麦） | 可用 | 44.1 / 48 / 88.2 / 96 kHz 24-bit 播放与双麦录音 |
| USB-C / USB 3.0（设备/主机、正反插、休眠） | 可用 | NB7VPQ904M 均衡与系统休眠 PM |
| USB-C 视频输出（DP Alt Mode / HDMI 拓展坞） | 可用 | 2-lane HBR2 + USB 3.0 并发（Pin Assignment D，1080p@120Hz） |
| USB-PD 透传（`PR_SWAP`、`sink + host`） | 可用 | 支持拓展坞（如 100W PD 12V 档）与手柄 PD 透传 |
| 震动（2× AW8697）、游戏模式侧键 | 可用 | — |
| Wi-Fi（QCA6391 / `ath11k`）、蓝牙（`hci_qca`） | 可用 | — |
| 传感器（SLPI / FastRPC）、7 路板级热区、电量计、UFS、microSD | 可用 | — |
| 系统休眠（`s2idle`） | 可用 | RTC 与按键唤醒，USB / 触控 / Wi-Fi 自动恢复 |
| 摄像头（后摄 OV13B10 + GT9768、前摄 S5K4H7） | 未支持 | 开发中 |
| 快充电荷泵（SMB1396） | 未支持 | 开发中 |

## 已知问题

- **休眠唤醒 SLPI SSR**：部分 `s2idle` 唤醒瞬间 SLPI（`5c00000.remoteproc`）会触发一次 `sensor_process` 异常，随后由 remoteproc SSR 自动拉回，不影响系统继续运行。
- **视频解码覆盖面**：`qcom-iris` 已验证 H.264 4K60；HEVC / VP9 / 10-bit 尚未完成完整验证。
- **电源管理**：系统休眠仅支持 `s2idle`（不支持 `deep`）。

## 补丁索引（供审阅）

基于上游 `torvalds/linux v7.3`，共 48 个补丁（`0001`–`0048`）：

| 子系统 | 补丁 |
|---|---|
| 启动与 SoC 设备树 | `0001`–`0004`（`sm8250` 内存节点、`pm8150l` 标签、板级 DTB 构建、内嵌 DTB 绕过 ABL 校验） |
| 显示（DSI / DPU / NT36523） | `0005`–`0014`、`0028`、`0037`–`0039`（7nm C-PHY 通道与从 PHY 时钟同步、MDP 时钟不驻留、命令/视频时序、NT36523 复位与面板参数、MDSS 复位、双 INTF 主时钟引擎） |
| 早期调试串口 | `0015` |
| 供电与充电 | `0016`、`0019`（PM8150B 充电基础、`qcom_smbx` SMB5 支持） |
| 触摸与震动 | `0017`、`0031`（NT36523 SPI 驱动与 `.panel_enabled` 延迟初始化）、`0018`（AW8697 震动） |
| USB-C / PD / DP Alt Mode | `0020`–`0026`、`0046`–`0048`（NB7VPQ904M 移除/均衡/`typec-mux`/休眠 PM、`dwc3` `USB_ROLE_NONE`、`qcom-pmic-typec` `set_cc`/`PR_SWAP` 与 Hard Reset/`SIG_TX`/RX 复位） |
| 音频（QDSP6 / SoundWire / Codec） | `0027`、`0029`–`0030`、`0032`–`0035`、`0040`–`0045`（`q6afe`/`q6adm`/`q6asm`/`q6routing`/`q6dsp-lpass-clocks`、`swr1`/`swr2` 位宽分离、MI2S 32-bit/IBIT 与 44.1 kHz LPASS 投票、耳机退出爆音修复） |
| 视频硬解（`qcom-iris`） | `0036`（`iris_vdec_qbuf()` 延迟入队 CAPTURE buffer） |

详细根因分析见 [docs/bringup.md](docs/bringup.md)。

## 构建与刷写

### 依赖

`aarch64-linux-gnu-` 交叉工具链、`bc`、`bison`、`flex`、`libssl-dev`、`dtc` 与 Linux `v7.3` 源码树。

### 复现源码树并编译

```sh
git clone https://github.com/ShioUmiusi/TB-9707F_Mainline kernel && cd kernel
git clone --depth 1 -b v7.3 https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git tree
cd tree
git am ../patches/*.patch
cp ../dts/sm8250-lenovo-tb9707f.* arch/arm64/boot/dts/qcom/
SRCDIR=.. CONFIG=../config/y700.config ../scripts/build.sh
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- O=build LOCALVERSION= -j"$(nproc)" Image.gz modules
```

### 固件与 initramfs 前提

- **内嵌设备树**：高通 ABL 会校验 `boot.img` 尾部 DTB 并拒绝主线设备树，因此 `boot.img` 仍保留原厂 DTB，内核启动后由补丁 `0004` 切换至内嵌的主线 DTB。
- **原厂固件**：显示、触摸、音频、视频硬解、蓝牙与 USB/Type-C 驱动已内建（`=y`）；需从本机原厂分区提取以下固件放入 initramfs（本仓库不分发任何专有固件）：
  `adsp.mbn`、`slpi.mbn`、`cdsp.mbn`、`novatek/nt36523.bin`、`qca/htbtfw20.tlv`、`qca/htnv20.bin`。

### 打包与刷写

```sh
scripts/pack-boot.sh <stock-boot.img> tree/build/arch/arm64/boot/Image.gz <initramfs.cpio.gz> out/boot.img
fastboot flash boot out/boot.img && fastboot reboot
```

## 免责声明

- 本项目为社区非官方移植，与联想（Lenovo）、高通（Qualcomm）无隶属或背书关系。
- 刷写非原厂内核会使保修失效，并可能导致设备无法开机或数据丢失。
- 软件按「现状」提供，不附带任何明示或暗示担保；使用风险由使用者自行承担。
- 刷写前请确认当地法律与保修条款，并自行保留可回刷的原厂镜像；设备须已解锁 bootloader。

## 致谢

- [Cirrus CS35L45 驱动](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/sound/soc/codecs/cs35l45.c)、[linux-msm/hexagonrpc](https://github.com/linux-msm/hexagonrpc)、[linux-msm/qbootctl](https://github.com/linux-msm/qbootctl)
- [sm8250-xiaomi-elish-common.dtsi](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/arch/arm64/boot/dts/qcom/sm8250-xiaomi-elish-common.dtsi)：板级参数对照
- [armada-os](https://github.com/armada-os/armada)：NT36523 触摸驱动（`0017`）源自其 TB321FU 树并做主线适配
- Chaz Bailey `<charles.s.bailey@gmail.com>`：`0020`（`nb7vpq904m` 移除修复）
- John Keeping `<jkeeping@inmusicbrands.com>`：`0025`（`dwc3` `USB_ROLE_NONE`）
- Val Packett `<val@packett.cool>`：`0027`（`q6afe` 时钟投票响应类型修复，CVE-2026-142824）
- Neil Armstrong：`0026`（`nb7vpq904m` `typec-mux` 注册对照）
- Vladislav / `linux-usb` `qcom-pmic-typec` `[PATCH v2]`（2026-12-12）：`0047`/`0048` 中 `EXIT_SNK_BASED_ON_CC`、Hard Reset 帧类型与 RX 复位对照
- `qcom_smbx` SMB5 系列（`[PATCH v4 2/2]`）：`0019` 基础；Awinic 原厂驱动：`0018` 移植来源；上游 `pmi8998` 充电驱动：`0016` 基础

## 许可

内核代码与设备树采用 GPL-2.0-only。见 [LICENSE.md](LICENSE.md)。
