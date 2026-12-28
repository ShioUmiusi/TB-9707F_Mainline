# dts/ — 本机设备树

这些文件不是补丁，而是本仓库维护的一等板级设备树文件。上游 Linux 没有 `sm8250-lenovo-tb9707f` 机型：

| 改动对象 | 存放位置 |
|---|---|
| 上游已有文件（`sm8250.dtsi`、`pm8150l.dtsi`、`pm8150b.dtsi`、`qcom/Makefile`） | `patches/` |
| 本机新增文件（`sm8250-lenovo-tb9707f.dts`、`.dtsi`、`s5k4h7.dtsi`） | 本目录 |

## 使用方法

```sh
git checkout v7.3
git am ../patches/*.patch
../scripts/build.sh
```

构建脚本复制板级源码，编译主 DTB 和 `board.dtso`，输出 `build/board.dtbo`。使用仓库首页的打包命令生成配套镜像。

## 文件

| 文件 | 内容 |
|---|---|
| `sm8250-lenovo-tb9707f.dts` | 顶层板级描述，引入下方 `.dtsi` |
| `sm8250-lenovo-tb9707f.dtsi` | 板级节点：显示、触摸、音频（双 CS35L45 + WCD9385）、摄像头（后摄 OV13B10 + GT9768）、USB-C / DP Alt Mode / PD、震动、按键、热区、电量计、无线与存储 |
| `s5k4h7.dtsi` | 前摄 Samsung S5K4H7 传感器节点与 CAMSS 端点定义（由 `sm8250-lenovo-tb9707f.dtsi` 引入） |

## 修改后的验证

修改板级设备树后，单独编译 DTB 并确认零告警、节点落位符合预期：

```sh
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- O=build LOCALVERSION= \
     qcom/sm8250-lenovo-tb9707f.dtb </dev/null
```

## 硬件参数来源

所有电压、引脚与热区通道均以本机原厂 DTBO 反编译结果为准；原厂镜像产物由构建者自行从设备提取，不随本仓库分发。
