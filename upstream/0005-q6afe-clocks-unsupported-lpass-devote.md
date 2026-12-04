status: idea
type: bug (platform)
impact: 本机 ADSP 不支持 remote LPASS core-hw DEVOTE(0x100f6)；q6afe-clocks 的 clk_disable 走该命令 → 每次退票 `Unknown cmd 0x100f6`，LPASS 核心时钟无法按 clk 框架预期释放；疑似导致"先有异频会话后换频静音"。
evidence: sound/soc/qcom/qdsp6/q6afe-clocks.c:98-99（89f7b0fea Linux 7.3 base）；sound/soc/qcom/qdsp6/q6afe.c:52,1896-1929；dmesg `Unknown cmd 0x100f6`；artifacts/dev-data/keep-audio/src/apr_audio-v2.h（REMOTE_LPASS/HW_VOTE/LPASS_CORE_HW 0 命中，仅 AFE_PARAM_ID_CLOCK_SET 0x10290）；records/audio/185,186
blocked: 需先在本地 workaround（dev/wip：q6afe_unvote_lpass_core_hw 改为 no-op 或回落 CLOCK_SET(enable=0)）并设备验证"换频不再静音"；无上游讨论前不提交
next: 1) 判别实验（冷启动 96k 后 48k）；2) 本地 workaround + 验证；3) 若确认，整理为"respect fw capability / use CLOCK_SET for release"的上游 patch，附日志

# upstream candidate: q6afe-clocks uses unsupported LPASS core-hw DEVOTE

本机（SM8250 / ADSP legavy q6asm）固件不实现 AFE_CMD_REMOTE_LPASS_CORE_HW_DEVOTE_REQUEST (0x100f6)。
主线 q6afe-clocks 在 clk_disable 时无条件发送该命令。建议：探测/回落到 AFE_PARAM_ID_CLOCK_SET(0x10290, enable=0)，或在该平台不注册 lpass_unvote_clk。
