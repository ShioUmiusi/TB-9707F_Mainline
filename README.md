# TB-9707F Mainline Linux

[中文](README.md) | [English](README.en.md)

面向 **联想拯救者 Y700（2022，型号 `TB-9707F`，Qualcomm SM8250-AC / 骁龙 870）** 的主线 Linux 7.3 内核移植。

> [!WARNING]
> **状态：WIP（持续开发中）。** 本仓库以基于上游 `torvalds/linux v7.3` 的补丁序列、板级设备树与配置片段形式维护，不维护完整内核 fork，不假定特定发行版或桌面环境。

配套用户态平台文件与 Ubuntu 26.04 根文件系统脚本见 [TB-9707F_Ubuntu](https://github.com/ShioUmiusi/TB-9707F_Ubuntu)。

## 仓库结构

| 路径 | 说明 |
|---|---|
| `patches/` | 按序应用在 Linux `v7.3` 上的 70 个补丁（`0001`, `0002`, `0003`, `0005`–`0071`） |
| `dts/` | 板级设备树（`sm8250-lenovo-tb9707f.dts`、`.dtsi`、`s5k4h7.dtsi`），详见 [dts/README.md](dts/README.md) |
| `config/y700.config` | 合并在 `arm64 defconfig` 之上的板级配置片段 |
| `scripts/build.sh` | 合并配置、编译主 DTB、覆盖层 与内核镜像 |
| `scripts/pack-boot.sh` | 打包可刷写的 Android `boot.img` + `dtbo.img` |
| `docs/` | 硬件事实（[hardware.md](docs/hardware.md)）与关键根因记录（[bringup.md](docs/bringup.md)） |

## 硬件支持状态

仅在实机验证后标记为可用：

| 子系统 | 状态 | 说明 |
|---|---|---|
| 显示（1600×2560@120Hz、双 DSI C-PHY、背光） | 可用 | NT36523 面板 + KTZ8866 背光，含 7nm bonded C-PHY 同步与双 DSI 命令广播（`0055`） |
| 触摸与手写笔（NT36523 TDDI） | 可用 | DRM `panel_follower` `.panel_enabled` 延迟初始化 |
| GPU（Adreno 650 / Turnip） | 可用 | ACD / DDR / GMU (305–670 MHz) |
| 视频硬解（`qcom-iris` V4L2） | 可用 | H.264 4K60 硬解可用（`qcom-venus` 已禁用） |
| 音频（双 CS35L45 外放、WCD9385 3.5 mm 耳机、双麦） | 可用 | 外放 24-bit / 48 kHz 开启 Halo DSP 保护，96 kHz 直通需旁路保护（开启保护时停播可能超时）；耳机 24-bit 48 / 96 kHz、全双工、耳机热插拔及 `s2idle`/ADSP SSR 恢复 |
| USB-C / USB 3.0（设备/主机、正反插、休眠） | 可用 | NB7VPQ904M 均衡与系统休眠 PM |
| USB-C 视频输出（DP Alt Mode / HDMI 拓展坞） | 可用 | 2-lane HBR2 + USB 3.0 并发（Pin Assignment D，1080p@120Hz） |
| USB-PD 透传（`PR_SWAP`、`sink + host`） | 可用 | 支持拓展坞（如 100W PD 12V 档）与手柄 PD 透传 |
| 震动（2× AW8697）、游戏模式侧键 | 可用 | — |
| Wi-Fi（QCA6391 / `ath11k`）、蓝牙（`hci_qca`） | 可用 | — |
| 传感器（SLPI / FastRPC）、7 路板级热区、电量计、UFS、microSD | 可用 | — |
| 系统休眠（`s2idle`） | 可用 | RTC 与按键唤醒，USB / 触控 / Wi-Fi 自动恢复 |
| 摄像头（后摄 OV13B10 + GT9768、前摄 S5K4H7） | 可用 | 前后摄预览与四向旋转已验证（配套 `rootfs-ubuntu` GNOME Snapshot 补丁） |
| 快充电荷泵（SMB1396） | 未支持 | 开发中 |

## 已知问题

- **摄像头自动对焦与后摄时序**：后摄 OV13B10 + GT9768 自动对焦与后摄 74.5 fps 时序仍待进一步收口。
- **视频**：Chromium VA 播放需配套用户态。直接 V4L2 VP9 仍有空 ERROR/LAST 和同一 fd 重播问题。
- **电源管理**：系统休眠仅支持 `s2idle`（不支持 `deep`）。

## 补丁索引（供审阅）

基于上游 `torvalds/linux v7.3`，共 70 个补丁（`0001`, `0002`, `0003`, `0005`–`0071`）：

| 子系统 | 补丁 |
|---|---|
| 启动与 SoC 设备树 | `0001`–`0003`、`0056`（`sm8250` 内存节点与 CPU-DDR `active-only` 互联投票、`pm8150l` 标签、板级 DTB 构建、导出 ABL 覆盖层需要的符号） |
| 显示（DSI / DPU / NT36523） | `0005`–`0014`、`0028`、`0037`–`0039`、`0055`（7nm C-PHY 通道与从 PHY 时钟同步、MDP 时钟不驻留、命令/视频时序、NT36523 复位与面板参数、MDSS 复位、双 INTF 主时钟引擎、双 DSI 命令广播） |
| 早期调试串口 | `0015` |
| 供电与充电 | `0016`、`0019`（PM8150B 充电基础、`qcom_smbx` SMB5 支持） |
| 触摸与震动 | `0017`、`0031`（NT36523 SPI 驱动与 `.panel_enabled` 延迟初始化）、`0018`（AW8697 震动） |
| USB-C / PD / DP Alt Mode | `0020`–`0026`、`0046`–`0048`（NB7VPQ904M 移除/均衡/`typec-mux`/休眠 PM、`dwc3` `USB_ROLE_NONE`、`qcom-pmic-typec` `set_cc`/`PR_SWAP` 与 Hard Reset/`SIG_TX`/RX 复位） |
| 音频（QDSP6 / SoundWire / Codec） | `0027`、`0029`–`0030`、`0032`–`0035`、`0040`–`0045`、`0049`–`0054`、`0060`–`0061`（CS35L45 Halo DSP 移植与生命周期/休眠/停流修复、`q6*`/APR/LPASS 生命周期与就绪检查、PDR UP 同步 INDACK、SoundWire IRQ/恢复/SSR 门控、WCD938x 对称复位/MBHC/CLSH、`soc-core` UAF 回移） |
| 视频硬解（`qcom-iris`） | `0036`（`iris_vdec_qbuf()` 延迟入队 CAPTURE buffer） |
| 摄像头（CAMCC / I2C 传感器与 VCM） | `0057`–`0058`（`camcc-sm8250` 时钟、前摄 S5K4H7、GT97xx VCM 与后摄 OV13B10 适配） |
| FastRPC 与 `s2idle` | `0059`（`fastrpc` PD 生命周期、静态 PD 所有权与 `freezable` 调用等待） |
| GT97xx / CCI | `0062` |
| A650 BCM / GMU | `0063`–`0065` |
| UFS lane clocks | `0066` |
| Iris Gen1 P010 / HEVC / EOS | `0067`–`0069` |
| SCM VMID / FastRPC / remoteproc | `0070`–`0071` |

详细根因分析见 [docs/bringup.md](docs/bringup.md)。

## 构建与刷写

### 依赖

`aarch64-linux-gnu-` 交叉工具链、`bc`、`bison`、`flex`、`libssl-dev`、`python3`, `gzip`, `device-tree-compiler` (dtc, fdtget, fdtoverlay) 与 Linux `v7.3` 源码树。

### 复现源码树并编译

```sh
git clone https://github.com/ShioUmiusi/TB-9707F_Mainline kernel && cd kernel
git clone --depth 1 -b v7.3 https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git tree
cd tree
git am ../patches/*.patch
../scripts/build.sh
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- O=build LOCALVERSION= -j"$(nproc)" modules
cd ..
```

### 固件与 initramfs 前提

- **原生 ABL**：主 DTB 与覆盖层配套使用，内存由 ABL 填入。本机 8 GB 已验证。[独立 12 GB 验收](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/1#issuecomment-8156321117) 使用 b723c93 的 70 个补丁及配对镜像正常启动，配合 38268d2 UCM 验证了 Halo DSP 保护模式和双声道。该机使用 `0x10008 0`，不能按内存容量推断板号。
- **原厂固件**：使用 [TB-9707F_Firmware](https://github.com/ShioUmiusi/TB-9707F_Firmware) 提供的 ZUI 15.0.361 固件。按 `sha256sums.txt` 校验后，将清单中的文件按原目录结构安装到 `/lib/firmware/`。以下早期启动所需文件也要放入 initramfs。
  `qcom/sm8250/adsp.mbn`、`qcom/sm8250/slpi.mbn`、`qcom/sm8250/cdsp.mbn`、`qcom/sm8250/venus.mbn`、`qcom/sm8250/a650_zap.mbn`、`novatek/nt36523.bin`、`qca/htbtfw20.tlv`、`qca/htnv20.bin`。
- **扬声器**：在 `/lib/firmware/cirrus/` 保留原厂两套 `spk{1,2}-cs35l45-dsp1-spk-prot.{wmfw,bin}` 的对应关系，以及本机校准文件 `tb9707f-speakers.bin`。
- **首次部署**：SLPI 固件路径为 `/lib/firmware/qcom/sm8250/slpi.mbn`。主动切换场景时按需加载 `/lib/firmware/cirrus/` 下的六份 `spk{1,2}_fast_switch_{music,voicecall,ringtone}.txt`。详见[部署与复核](docs/deployment.md)。
- 安装更新后的 Ubuntu 平台 `tb9707f-ids` 和配套服务。首次 UCM/DSP Boot 前检查 `/run/tb9707f-factory/speakers-ready`，失败时停止音频初始化。校准独立于蓝牙，每次启动从本机只读 persist 生成，禁止跨机复制。
- 独立确认本机板号后，用 `python3 scripts/dtbo-template.py stock/dtbo.img dtbo-template.img` 从原厂多项表提取单项模板。模板仅供打包。

### 打包与刷写

使用本机配套的 v2 boot 和单项 DTBO 模板，输出目录须尚未创建。两镜像均刷写成功后才能重启。

```sh
scripts/pack-boot.sh boot-template.img dtbo-template.img \
    tree/build/arch/arm64/boot/Image initramfs.cpio.gz \
    tree/build/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb \
    tree/build/board.dtbo out
fastboot flash dtbo out/dtbo.img && fastboot flash boot out/boot.img && fastboot reboot
```

## 免责声明

- 本项目为社区非官方移植，与联想（Lenovo）、高通（Qualcomm）无隶属或背书关系。
- 刷写非原厂内核会使保修失效，并可能导致设备无法开机或数据丢失。
- 软件按「现状」提供，不附带任何明示或暗示担保；使用风险由使用者自行承担。
- 刷写前请确认当地法律与保修条款，并自行保留可回刷的原厂镜像；设备须已解锁 bootloader。

## 致谢

感谢以下三位在 12 GB 机型上进行实机测试并分享结果。

- [QingTin-YL](https://github.com/QingTin-YL) ([#1](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/1#issuecomment-8156321117)) — 复测原生 ABL 启动、Halo DSP 保护模式和左右声道，并补充了首次部署所需的校准步骤。
- [Nioctris](https://github.com/Nioctris) ([#2](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/2)) — 提供 ABL 内存布局和双路 DSI PHY 读数，复测显示补丁并指出充电浮充电压换算问题。
- [no7749](https://github.com/no7749) ([#2](https://github.com/ShioUmiusi/TB-9707F_Mainline/issues/2#issuecomment-8122709271)) — 验证 Ubuntu 26.04 下的 GNOME Wayland 启动和 SSC 传感器，并补充 USB-C 供电实测数据。

其他贡献与参考

- [Nioctris](https://github.com/Nioctris) — [原生 ABL FDT 交接与配套 DTBO 方案](https://github.com/Nioctris/legion-y700-g1-linux/blob/main/docs/boot.md)、A650 BCM 表（0107 → 0063）及 Iris Gen1 适配基础（0105 → 0067）。
- Ramon Jesus Miranda — SCM VMID (0070, ad767897c007)

- [CirrusLogic/linux-drivers](https://github.com/CirrusLogic/linux-drivers)（`2edc3abcd`）：CS35L45 Halo DSP 驱动移植基础（`0049`）
- [sm8250-xiaomi-elish-common.dtsi](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/arch/arm64/boot/dts/qcom/sm8250-xiaomi-elish-common.dtsi)：板级参数对照
- [armada-os](https://github.com/armada-os/armada)：NT36523 触摸驱动（`0017`）源自其 TB321FU 树并做主线适配
- Chaz Bailey `<charles.s.bailey@gmail.com>`：`0020`（`nb7vpq904m` 移除修复）
- John Keeping `<jkeeping@inmusicbrands.com>`：`0025`（`dwc3` `USB_ROLE_NONE`）
- Val Packett `<val@packett.cool>`：`0027`（`q6afe` 时钟投票响应类型修复，CVE-2026-142824）
- Neil Armstrong：`0026`（`nb7vpq904m` `typec-mux` 注册对照）
- Vladislav / `linux-usb` `qcom-pmic-typec` `[PATCH v2]`（2026-12-12）：`0047`/`0048` 中 `EXIT_SNK_BASED_ON_CC`、Hard Reset 帧类型与 RX 复位对照
- Tyler Baker — `ASoC: soc-core`（commit `33a130f6ed8c`）：`0054` 重复 CODEC DAI 名称 UAF 回移
- Zhi Mao `<zhi.mao@mediatek.com>`（MediaTek，`media: i2c: Add GT97xx VCM driver` v2）：`0058` GT97xx 对焦马达驱动来源
- `qcom_smbx` SMB5 系列（`[PATCH v4 2/2]`）：`0019` 基础；Awinic 原厂驱动：`0018` 移植来源；上游 `pmi8998` 充电驱动：`0016` 基础

## 许可

内核代码与设备树采用 GPL-2.0-only。见 [LICENSE.md](LICENSE.md)。
