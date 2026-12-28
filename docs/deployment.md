# TB-9707F deployment checks

## Native ABL pair

Confirm the selected board on this device from its stock Android device tree
(e.g. inspect the big-endian cells in /proc/device-tree/qcom,board-id or
use `fdtget -t x stock-selected.dtb / qcom,board-id` on a known selected FDT).
Proceed only for `10008 0`. A multi-board archive alone cannot identify your
tablet. Never infer board ID from RAM or select by index.

With Python 3 and device-tree-compiler installed, use the original DTBO
from the matching stock build. Keep the stock boot v2 template alongside it.

```sh
python3 scripts/dtbo-template.py stock/dtbo.img dtbo-template.img
```

The ZUI 15 418 sample has 13 entries. The unique match was zero-based entry
7. The tool reads each FDT root, rejects missing or ambiguous matches, keeps
the matching entry's ID, revision and custom words, and places the unmodified
FDT at offset 4096 in a page-padded v0 table (32/32/1/32/4096/0).
The output file must not exist. This is a template only. The independent
12 GB tester built a template from board.dtbo instead, so the stock extraction
procedure has separate host validation.

Use the [paired build command](../README.en.md) with the matching base and
board.dtbo from one build. Its output directory **must not exist**, even
empty. The packer checks the memory placeholder, model, compatible, soc symbol,
both board IDs and actual overlay application including the /soc marker.
It replaces the template payload with the build overlay. Keep boot.img and
dtbo.img together. Never deploy the extracted template as the finished image.

## Provision before the first UCM or DSP Boot

Use only this tablet's factory data. Run once during offline provisioning,
before enabling any audio consumer. With Python 3 and e2fsprogs available,
use the unmounted ext4 persist partition on the tablet, or substitute a
private read-only image of that same partition on a staging host.

```sh
# On device, before audio starts
sudo python3 scripts/factory-speakers.py

# Alternatively, on the staging host
python3 scripts/factory-speakers.py --persist /private/persist.img \
    --output-dir rootfs/lib/firmware/cirrus
```

The default source is /dev/disk/by-partlabel/persist. debugfs reads without
-w. Do not mount persist writable or place output there. Install
`/lib/firmware/cirrus/tb9707f-speakers.bin` in the filesystem visible at the
first firmware request. If audio starts in the initramfs, include the same
file and protection pairs there before packing. Keep these images private.
For automated deployment gate all UCM consumers (including session audio)
on successful provisioning, independently of Bluetooth or ID setup.
On failure stop audio startup and check the source and destination.
Do not use another tablet's file, defaults or an unprotected fallback.

Input is ASCII decimal without whitespace, signs or redundant leading zeros:
`audio/spk_{1,2}_cal_r` (1..2147483646) and
`audio/spk_{1,2}_ambient` (0..2147483647). F0 is unused.
Patch 0049 consumes Y7C1 followed by SPK1 then SPK2, each four big-endian
32-bit words (R, 1, R+1, ambient). Only 36 bytes are generated.
An existing identical file is retained. A 228-byte file adds two independent
24-word scene blocks, each starting with 24. Matching calibration and block
headers allow retention but do not verify scene provenance or contents.
Never pad a calibration to simulate scenes. Conflicts and malformed files
are left intact with an error. Inspect them manually before retrying.

Keep both stock Protection .wmfw/.bin pairs in their original side order.
Active fast switching additionally requests these six files on demand.
Copy from stock /vendor/firmware/ to /lib/firmware/cirrus/:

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
`Legacy support not available`. This does not affect the accepted PCM path.
Investigate missing calibration or failed Boot events separately.

## Sensors and stereo orientation

Use a consistent stock build. For ZUI 15.0.361_231110, the private
TB-9707F_Firmware layout mirrors /lib/firmware. Verify its SHA256SUMS
and install only the listed paths. The OTA stores SLPI as image/slpi.mdt
and image/slpi.bNN in modem.img. Reassemble the segments at their ELF
file offsets. The metadata file alone is insufficient. Keep device-specific
calibration outside that tree. Do not mix this set with QPST files.

The TB-9707F CN ZUI 13.0.586 QPST ZIP contains **slpi.mbn at archive root**
(7,297,124 bytes in this sample). Extract locally with
`unzip -n stock-qpst.zip slpi.mbn -d staging` and install it as
`/lib/firmware/qcom/sm8250/slpi.mbn` including the early firmware tree.
Check the SLPI remoteproc state and actual sensor events independently.

SSC runs on SLPI. The Ubuntu sensor setup provides sensor configuration,
registry and the SDSP FastRPC daemon. libssc and iio-sensor-proxy expose
accelerometer orientation over SensorProxy with the board mount correction.
GNOME owns display rotation. The 38268d2 tb9707f-orientation-listener reads
Mutter's DSI-1 logical transform. tb9707f-orientation applies Android angles
and reads back both Protection cd CH_BAL controls. UCM initially uses 0°.

| USB edge facing the viewer's left/right or up/down | Mutter transform | Android | SPK1 | SPK2 |
|---|---:|---:|---|---|
| Right | 0 | 90° | 00400000 | 00000000 |
| Down | 1 | 0° | 00400000 | 00000000 |
| Left | 2 | 270° | 00000000 | 00400000 |
| Up | 3 | 180° | 00000000 | 00400000 |

The Arch/Xorg report lacked SLPI firmware and the GNOME listener. XRandR
`rotation=right` describes the display operation and cannot identify the USB
edge. The tester preferred the 0° group. Repeat with the screen facing the
viewer, USB left and camera right, then USB right and camera left. For each
fixed grip record the desktop transform, rotation lock, manual angle,
`tb9707f-orientation status` and audible side for the same known L/R clips
on direct PCM and the default route. Compare both groups without moving
the tablet. Record SensorProxy as unavailable when absent. Keep the existing
mapping until comparable physical observations are available.
