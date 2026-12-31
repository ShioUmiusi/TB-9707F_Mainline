# TB-9707F boot and calibration

## Native ABL pair

Confirm the selected board on this device from its stock Android device tree
(e.g. inspect the big-endian cells in /proc/device-tree/qcom,board-id or
use `fdtget -t x stock-selected.dtb / qcom,board-id` on a known selected FDT).
Proceed only for `10008 0`.

Use boot.img and dtbo.img from the same build. Both 8 GB and 12 GB models rely on the bootloader to supply the memory layout. A stock DTBO template is not a deployable overlay. Back up the original persist partition before flashing.

## Provision before the first UCM or DSP Boot

Use the Ubuntu platform's updated `tb9707f-ids` and matching install.sh,
units and drop-ins together. The UCM alone lacks this provisioning.
install.sh places a link from /usr/lib/firmware/cirrus/tb9707f-speakers.bin
to /run/tb9707f-factory/tb9707f-speakers.bin on merged-/usr systems.
The default invocation reads persist once with ro,noload and prepares the
file on each boot, even with pinned network addresses. Only the later
--bluetooth phase uses hci0. Re-enable tb9707f-ids.service on upgrades.
The audio unit checks /run/tb9707f-factory/speakers-ready before loading
the audio stack. On failure inspect the source and destination and keep
UCM stopped. Do not use another tablet's calibration or bypass Protection.

On non-systemd systems provide the same firmware link, run
/usr/libexec/tb9707f/tb9707f-ids as root after /run and persist are available,
and check the ready file before starting any UCM consumer. Schedule this
before the first DSP Boot, including any early userspace audio. Do not
bake per-device files into shared images.

Input is ASCII decimal without whitespace, signs or redundant leading zeros:
`audio/spk_{1,2}_cal_r` (1..2147483646) and
`audio/spk_{1,2}_ambient` (0..2147483647). F0 is unused.
The CS35L45 driver consumes Y7C1 followed by SPK1 then SPK2, each four big-endian
32-bit words (R, 1, R+1, ambient). Only 36 bytes are generated.
An existing identical file is retained. A 228-byte file adds two independent
24-word scene blocks, each starting with 24. Matching calibration and block
headers allow retention but do not verify scene provenance or contents.
Never pad a calibration to simulate scenes. Conflicts and malformed files
are left intact with an error. Inspect them manually before retrying.

Keep both stock Protection .wmfw/.bin pairs in their original side order.
Active fast switching additionally requests these six files on demand.
The firmware repository supplies all six under `cirrus/`:

```text
spk1_fast_switch_music.txt
spk1_fast_switch_voicecall.txt
spk1_fast_switch_ringtone.txt
spk2_fast_switch_music.txt
spk2_fast_switch_voicecall.txt
spk2_fast_switch_ringtone.txt
```

No proprietary files are supplied. After UCM, check Protection, Preload and
Boot on both chips, compare each side's calibration with its own source and
verify left-only and right-only material acoustically. Boot alone cannot
verify scene data or stereo. In wm_adsp.c, an empty host-buffer list triggers
a legacy probe. Its -ENODEV yields the info message
`Legacy support not available`. This does not affect PCM playback.
Investigate missing calibration or failed Boot events separately.

## Sensors and stereo orientation

Use the ZUI 15.0.361_231110 set from [TB-9707F_Firmware](https://github.com/ShioUmiusi/TB-9707F_Firmware).
Verify `sha256sums.txt` and include all 18 files under `/lib/firmware/` in the
same gzip initramfs, including the assembled `qcom/sm8250/slpi.mbn`.
Keep firmware accessible after switching root for late DSP requests.
Generate per-device calibration at runtime.
Check the SLPI remoteproc state and actual sensor events independently.

SSC runs on SLPI. The Ubuntu sensor setup provides sensor configuration,
registry and the SDSP FastRPC daemon. libssc and iio-sensor-proxy expose
accelerometer orientation over SensorProxy with the board mount correction.
GNOME owns display rotation. The tb9707f-orientation-listener reads
Mutter's DSI-1 logical transform. tb9707f-orientation applies Android angles
and reads back both Protection cd CH_BAL controls. UCM initially uses 0°.

| USB edge facing the viewer's left/right or up/down | Mutter transform | Android | SPK1 | SPK2 |
|---|---:|---:|---|---|
| Right | 0 | 90° | 00400000 | 00000000 |
| Down | 1 | 0° | 00400000 | 00000000 |
| Left | 2 | 270° | 00000000 | 00400000 |
| Up | 3 | 180° | 00000000 | 00400000 |

The speaker mapping depends on the orientation reported by the desktop. A fixed landscape session needs a matching speaker profile.

## Root selection

Ubuntu and Armada share the built-in drivers. The initramfs selects the root. Console rotation and GPU memory reclaim settings from the boot image also apply when booting a fallback root.
