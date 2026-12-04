status: idea
type: bug (platform, sound/clk)
related: 0004-sm8250-lpass-audiocc-missing-audio-root.md  (同属 LPASS 时钟域，非同题：0004=Audio CC 未实例化→root 默认；本篇=CCF 退票用了本机固件未实现的真实 DEVOTE 命令)
impact: unknown（待定）——opcode 在主线**真实存在**（q6afe.c: 0x100f4/0x100f5/0x100f6），**本机 ADSP 固件不实现**（回 `Unknown cmd 0x100f6`），vendor 头亦无该组定义（与固件一致）；本地 consumer=自加 audiocc 节点，已删（9500c96a7）；`q6afe-clocks` 的 `.lpass_unvote_clk=q6afe_unvote_lpass_core_hw` 在 `clk_disable` 时发此命令。是否影响音频路径，取决于"谁在 clk_get/clk_disable 这些 lpass 时钟"——本机 dts 曾有 `lpass audiocc` 节点（a8412060b），即该 consumer；已删除（9500c96a7），本机不再发该命令
evidence: q6afe-clocks.c:98-99（89f7b0fea Linux 7.3 base，非 wip）；q6afe.c:52,1896-1929；dmesg `cmd = 0x100f6 returned error = 0x1 / Unknown cmd 0x100f6`（t≈14s 成对＝MACRO+DCODEC）；artifacts/dev-data/keep-audio/src/apr_audio-v2.h: REMOTE_LPASS|HW_VOTE|LPASS_CORE_HW 命中 0，仅 AFE_PARAM_ID_CLOCK_SET 0x10290；arch: commit a8412060b `dts: add lpass audiocc node`
blocked: 本机侧已消（consumer=audiocc 节点，9500c96a7 删除）；上游待：是否存在真正使用该票、且固件实现 VOTE 的平台——否则该 unvote 路径对无 VOTE 支持的固件是死代码
next: 1) 本机：删节点后重建 Image 验 dmesg 无 0x100f6（待窗口，records/audio/189）; 2) 上游：查 QTI 分支/其他设备 adsp 是否实现 REMOTE_LPASS_CORE_HW_VOTE 再定是否提 patch（当前本机不支持⇒死代码）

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
