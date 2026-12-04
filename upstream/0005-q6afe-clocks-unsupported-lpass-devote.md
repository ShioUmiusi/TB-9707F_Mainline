status: dropped
type: bug (platform, sound/clk) —— 本机为驱动实现缺陷，非固件/平台缺陷
related: 0004-sm8250-lpass-audiocc-missing-audio-root.md  (同属 LPASS 时钟域，非同题：0004=Audio CC 未实例化→root 默认；本篇=CCF 退票用了本机固件未实现的真实 DEVOTE 命令)
impact: unknown（待定）——opcode 在主线**真实存在**（q6afe.c: 0x100f4/0x100f5/0x100f6），**本机驱动实现有缺陷**：`q6afe_callback` 的 `APR_BASIC_RSP_RESULT` switch 缺 VOTE/DEVOTE 分支（我们 q6afe.c:1044 走 default），且 vote 响应按 `aprv2_ibasic_rsp_result_t` 解析而实际是 u32 client_handle（类型混淆）⇒ handle 丢失、unvote 带 0 被 DSP 回 status=1；vendor 同机制可用（techpack `audio/dsp/q6afe.c:1263-1270`、`audio-ext-clk-up.c:157`）⇒ 非固件问题。本地 consumer=自加 audiocc 节点，已删（9500c96a7）；`q6afe-clocks` 的 `.lpass_unvote_clk=q6afe_unvote_lpass_core_hw` 在 `clk_disable` 时发此命令。是否影响音频路径，取决于"谁在 clk_get/clk_disable 这些 lpass 时钟"——本机 dts 曾有 `lpass audiocc` 节点（a8412060b），即该 consumer；已删除（9500c96a7），本机不再发该命令
evidence: q6afe-clocks.c:98-99（89f7b0fea Linux 7.3 base，非 wip）；q6afe.c:52,1896-1929；dmesg `cmd = 0x100f6 returned error = 0x1 / Unknown cmd 0x100f6`（t≈14s 成对＝MACRO+DCODEC）；artifacts/dev-data/keep-audio/src/apr_audio-v2.h: REMOTE_LPASS|HW_VOTE|LPASS_CORE_HW 命中 0，仅 AFE_PARAM_ID_CLOCK_SET 0x10290；arch: commit a8412060b `dts: add lpass audiocc node`
blocked: dropped —— 上游已有补丁（Val Packett 2026-10-16，`Fixes: 55e07531d922`，只修 vote 的 handle 存储）；DEVOTE 响应分支 vendor 有、主线无，可另提独立小补丁；本机 consumer 已删，无实际影响
next: 需要时再动 —— 用 dev/wip 的 vote 探针（模块部署+重启，无需刷机）验证 handle 往返；真要长期用票，补 vendor 同款 DEVOTE case 即可

# q6afe-clocks uses an opcode this ADSP does not implement (DEVOTE 0x100f6)

## 确定事实
- 本机 vendor 头 apr_audio-v2.h 无 `REMOTE_LPASS/HW_VOTE/LPASS_CORE_HW`（0 命中），时钟只有 `AFE_PARAM_ID_CLOCK_SET 0x10290`；
- **主线 q6afe.c 定义 0x100f4/0x100f5/0x100f6**（master）⇒ opcode 非主线自造，是本机固件未实现（records/audio/190）；
- DSP 对本驱动发出的 0x100f6 回 `Unknown cmd`；
- 该用法来自上游 `89f7b0fea Linux 7.3 base`（blame 证），非本仓 wip。

## 外部证据（2026-12-05）

- https://github.com/torvalds/linux/blob/master/sound/soc/qcom/qdsp6/q6afe.c
- https://lkml.iu.edu/2610.2/00210.html （vote 响应类型不匹配 → `-110`，上游该票路径本身脆弱）

## 未确定（不得写成结论）
- 触发 clk_disable 的 consumer 未定位；
- 该路径是否影响音频 IBIT/换频 未证（需判别实验）。
