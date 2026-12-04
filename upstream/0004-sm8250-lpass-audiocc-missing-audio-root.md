status: idea
type: clk/dt (drivers/clk/qcom + arch/arm64/boot/dts/qcom)
impact: SM8250 LPASS Audio CC is never instantiated on mainline, so no AP-side code ever configures the LPASS audio root; measured consequence on TB-9707F: an MI2S IBIT above ~9.2 MHz is silent (no audible output; by the ASP-slave argument in records/audio/100 that means no valid frames reach the codec), which makes 192 kHz with 32-bit slots (12.288 MHz) unreachable.
evidence: drivers/clk/qcom/lpass-gfm-sm8250.c:293,297 (compatibles qcom,sm8250-lpass-aoncc/-audiocc, GFM only); arch/arm64/boot/dts/qcom/sm8250.dtsi (no audiocc/aoncc/lpasscc node — grep empty); https://lkml.rescloud.iu.edu/2211.0/05701.html (binding patch: "although Linux driver seems not needing it"); records/audio/100-ibit-ceiling-8m192k-needs-16-bit-slots.md; records/audio/101-upstream-gap-lpass-audiocc-missing-on-sm8250.md
blocked: causal link unproven — mainline audio (q6afe-dai) bypasses CCF entirely and talks to the ADSP, so whether the LPASS Audio CC can influence the DSP-side audio root is unknown; needs the R1 experiment below.
next: R1 — request a higher root/MCLK through the AFE clock command (`q6afe_set_lpass_clock()`, device scope) before requesting 12.288 MHz IBIT; if the root cannot be moved from the AP, implement `qcom,sm8250-lpass-audiocc` (CC + PLL) with a DT node and measure again.

# LPASS Audio CC: instantiate it on SM8250 (audio root is otherwise a firmware default)

## Observation

On a TB-9707F (SM8250) running mainline 7.3.0, sweeping the MI2S playback rate while
keeping every other variable fixed gives a sharp boundary on the **bit clock**, not on the
sample rate (records/audio/100):

| fs (2ch x 32-bit slots) | IBIT | audible |
|---|---|---|
| 96 kHz | 6.144 MHz | yes |
| 100 kHz | 6.400 MHz | yes |
| 120 kHz | 7.680 MHz | yes |
| 128 kHz | 8.192 MHz | yes |
| 144 kHz | 9.216 MHz | no |
| 160 kHz | 10.240 MHz | no |
| 176.4 kHz | 11.2896 MHz | no |
| 192 kHz | 12.288 MHz | no |

Everything upstream of the pin reports success (`IBIT-set rc=0`, `AFE-start rc=0`), and the
codec (CS35L45, ASP slave) is configured consistently at both ends, so the failure is at the
AFE serial egress. A hard ceiling just below 9.2 MHz is what a ~9.6 MHz divider root produces,
and a divider chain cannot exceed its root.

## Why the root is at a default

- `sm8250.dtsi` declares no audiocc/aoncc/lpasscc node, so `lpass-gfm-sm8250.c` never probes;
- no other SM8250 clock driver models the LPASS audio PLL, so nothing sets the root rate;
- upstream recorded exactly this as "although Linux driver seems not needing it" in the
  audiocc binding series (Nov 2022).

That statement holds for boards whose codecs supply their own MCLK. It does not hold for a
board whose only audio output is an I2S amplifier clocked from the SoC: there the root caps
the achievable bit clock, and any format that needs a higher one (192 kHz / 24-bit) is silent.

## Open questions

1. Is the DSP-side audio root reachable from the AP at all (AFE clock command with a root/MCLK
   clk_id), or is it purely firmware-owned? -> R1 experiment.
2. If reachable, is the LPASS Audio CC the correct place to set it, or is the vote-clock pair
   (`vote_lpass_core_hw` / `vote_lpass_audio_hw`, as used by the vendor DT) sufficient?

## Not to be confused with

- This is not the `q6afecc` vote clocks (`LPASS_HW_MACRO_VOTE`, `LPASS_HW_DCODEC_VOTE`) used by
  the macro codecs; those are consumed elsewhere and do not gate the MI2S bit clock.

## 本地状态（2026-12-05）

- 曾按本候选加过一个 `lpass audiocc` DT 节点（a8412060b），但绑到的 `lpass-gfm-sm8250` 只提供 GFM mux，不含 Audio CC/PLL，**做不到抬 root**；该节点另引入 q6afecc vote（本机**驱动实现有缺陷**：vote 响应类型混淆 + 回调缺 DEVOTE 分支，见 0005 与上游补丁）→ 已在 9500c96a7 删除。
- 当前目标 96k（IBIT 6.144M）不受 ~9.2M 上限约束；192k 若要真做，需实现 Audio CC + PLL（本候选 R1），不是 stub 节点.
- **R1 已有 vendor 实证**（records/audio/191）：AP 可经 `afe_set_lpass_clk_cfg()` + `AFE_PARAM_ID_CLOCK_SET 0x10290` 设 `clk_id/clk_freq_in_hz/clk_root`（techpack `audio/dsp/q6afe.c:9723`、调用点 `audio-ext-clk-up.c:79`）；本机 vendor 头同样有该 param ⇒ **不需要 audiocc DT 节点，只缺一个调用者**.
