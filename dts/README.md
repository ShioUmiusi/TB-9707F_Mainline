# dts/ — 本机设备树

这两个文件**不是 patch，是本仓库拥有的一等文件**。

上游 Linux 根本没有 `sm8250-lenovo-tb9707f` 这个机型，所以这里没有「对上游的改动」可言。
判据很简单：

| 改的是什么 | 放哪儿 |
|---|---|
| 上游已有的文件（`sm8250.dtsi`、`pm8150l.dtsi`、`pm8150b.dtsi`、`qcom/Makefile`） | `patches/` |
| 上游根本没有的文件（本目录这两个） | 这里 |

## 为什么从 patch 改成了文件

它们曾经在 `patches/` 里：0003 建档、0016 清理 elish 残留、0018 加 RTC SDAM。
每加一处 DTS 内容就要叠一个新 patch，触摸节点又要第四次。patch 是用来把别人的文件变成
自己要的样子；对属于自己的文件用 patch，等于每次改动都复制一份新副本。

## 怎么用

```sh
git checkout v7.3
git am patches/*.patch
cp dts/sm8250-lenovo-tb9707f.dts dts/sm8250-lenovo-tb9707f.dtsi \
   arch/arm64/boot/dts/qcom/
scripts/build.sh
```

`scripts/build.sh` 会自己做这一步，前提是能找 `dts/`：仓库本身是内核树时它在旁边；
只把 `scripts/` 拷进内核树时，用 `SRCDIR=/path/to/repo` 指过来。

## 文件

| 文件 | 内容 |
|---|---|
| `sm8250-lenovo-tb9707f.dts` | board dts，`#include` 下面那个 dtsi |
| `sm8250-lenovo-tb9707f.dtsi` | 整个板级定义：显示、触摸、充电、RTC、背光、电量计 |

## 改这里之后必须做的验证

编出的 DTB 要与设备正在用的那份逐字节相同，或者差异是你预期的：

```sh
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- O=build \
     qcom/sm8250-lenovo-tb9707f.dtb </dev/null
md5sum build/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb
# 2026-11-12 的基准：126410 B / e8f46aaad6416f4bae990814d646fe05
```

**不要**跑 `olddefconfig` 来编 DTB —— 它会把 config 里的
`CONFIG_CMA_SIZE_MBYTES` 等符号重算，导致 `-mstack-protector-guard-offset=` 缺参数。
直接复用已有的 `build/` 目录。

## 硬件事实的来源

所有值都以**原厂 DT** 为准。反编译产物由构建者自己从原厂 `dtbo.img` 取得
（切分 FDT 后 `dtc -I dtb -O dts`），**不随本仓库发布**。从 elish（小米 Pad 5 Pro）
抄来的值逐条登记在项目文档的 elish 审计表里（不随仓库发布），其中大部分已在旧 0016 里删掉。
