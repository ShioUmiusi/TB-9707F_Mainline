status: idea
type: bug (platform, sound/clk)
related: 0004-sm8250-lpass-audiocc-missing-audio-root.md  (同属 LPASS 时钟域，非同题：0004=Audio CC 未实例化→root 默认；本篇=CCF 退票用不存在的 DEVOTE 命令)
impact: unknown（待定）——本机 ADSP 对 `AFE_CMD_REMOTE_LPASS_CORE_HW_DEVOTE_REQUEST (0x100f6)` 回 `Unknown cmd`；`q6afe-clocks` 的 `.lpass_unvote_clk=q6afe_unvote_lpass_core_hw` 在 `clk_disable` 时发此命令。是否影响音频路径，取决于"谁在 clk_get/clk_disable 这些 lpass 时钟"——本机 dts 有 `lpass audiocc` 节点（commit a8412060b），疑似该消费者，**未取证到具体 consumer，标 unknown**
evidence: q6afe-clocks.c:98-99（89f7b0fea Linux 7.3 base，非 wip）；q6afe.c:52,1896-1929；dmesg `cmd = 0x100f6 returned error = 0x1 / Unknown cmd 0x100f6`（t≈14s 成对＝MACRO+DCODEC）；artifacts/dev-data/keep-audio/src/apr_audio-v2.h: REMOTE_LPASS|HW_VOTE|LPASS_CORE_HW 命中 0，仅 AFE_PARAM_ID_CLOCK_SET 0x10290；arch: commit a8412060b `dts: add lpass audiocc node`
blocked: 两个未知未解前不提交上游：(1) 具体 consumer（谁 clk_disable 触发 DEVOTE）;(2) 该路径是否进入音频时钟链
next: 1) 取证 consumer（clk_summary / debugfs clk 树、或 clk_get 调用点）; 2) 若确属音频链：本地 workaround（unvote→无可用的 DEVOTE 则 no-op 或回落 CLOCK_SET enable=0）并验证换频; 3) 再整理上游 patch

# q6afe-clocks uses an opcode this ADSP does not implement (DEVOTE 0x100f6)

## 确定事实
- 本机 vendor 头 apr_audio-v2.h 无 `REMOTE_LPASS/HW_VOTE/LPASS_CORE_HW`（0 命中），时钟只有 `AFE_PARAM_ID_CLOCK_SET 0x10290`；
- DSP 对本驱动发出的 0x100f6 回 `Unknown cmd`；
- 该用法来自上游 `89f7b0fea Linux 7.3 base`（blame 证），非本仓 wip。

## 未确定（不得写成结论）
- 触发 clk_disable 的 consumer 未定位；
- 该路径是否影响音频 IBIT/换频 未证（需判别实验）。
