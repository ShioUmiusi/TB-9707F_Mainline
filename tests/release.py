"""Check the tracked payload and, optionally, a built board profile."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys
import tempfile

from timing import check_bootargs, check_instrumentation, check_payload

root = Path(__file__).resolve().parents[1]


def check(condition, reason):
    if not condition:
        raise SystemExit(reason)


def output(*args):
    return subprocess.check_output(args, cwd=root, text=True).strip()


patches = sorted((root / 'patches').glob('*.patch'))
check([int(p.name[:4]) for p in patches] ==
      [i for i in range(1, 119) if i not in (4, 15, 19)], 'Unexpected series')
by_id = {int(p.name[:4]): p for p in patches}
for number, marker, links in ((116, 'iris_drop_decoder_vote', (1036,)),
                              (117, 'iris_stream_stage1_requested', (1034, 1037)),
                              (118, 'iris_measured_fps', ())):
    body = by_id[number].read_text()
    check(marker in body and 'Signed-off-by:' not in body, by_id[number].name)
    for link in links:
        check('Original-author: virtudude <virtudude@protonmail.com>' in body and
              'Y700 adaptation' in body and
              f'5a5c37521c6236f5e99e44eec5a94ef4af56c887/kernel/common/patches/{link}-' in body,
              by_id[number].name)
check('msm_vidc_clocks.c' in by_id[118].read_text(), by_id[118].name)
for number, marker in ((114, 'iris_can_reuse_input_buffers'),
                       (115, 'iris_vdec_restart_session')):
    body = by_id[number].read_text()
    check(marker in body and 'media: iris:' in body and
          'Original-author: shuuri-labs' in body and
          'Original-author: Dmitry Baryshkov' in body and
          '1087-media-iris-' in body and '1088-media-iris-' in body and
          'https://lore.kernel.org/r/20261218-iris-gen1-' in body and
          'Signed-off-by:' not in body, by_id[number].name)
check(hashlib.sha256(by_id[100].read_bytes()).hexdigest() ==
      '34046f475080b08ef770e94aaee86943e8d5e588242e0e4066e91a06a3d11046',
      'RPMh patch differs from upstream d979b7807189')
check(hashlib.sha256(by_id[101].read_bytes()).hexdigest() ==
      '341c4cab57147103d8a8a00c2c66142bdc86e9f2f32c79ca721912bf8b5e3491',
      'MSM priority patch differs from upstream 3c3050df314a')
series = (root / 'tests/gpu-fixes.txt').read_text().splitlines()
check(len(series) == 12, 'GPU patch count')
for number, entry in enumerate(series, 102):
    name, sha, digest, credit = entry.split(' ', 3)
    author, mode = credit.rsplit(' ', 1)
    data = by_id[number].read_bytes()
    check(name == by_id[number].name and hashlib.sha256(data).hexdigest() == digest, name)
    check(data.startswith(f'From {sha} '.encode()) and f'From: {author}\n'.encode() in data, name)
    if number == 112:
        check(mode == 'context-only' and b'Signed-off-by:' not in data and
              b'Backport:' in data and f'Original-author: {author}'.encode() in data and
              f'https://git.kernel.org/linus/{sha}'.encode() in data, name)
    else:
        check(mode == 'verbatim', name)
for index, number in enumerate(range(94, 100), 1):
    patch = by_id[number]
    body = patch.read_text()
    check(patch.name.startswith(f'{93 + index:04d}-misc-fastrpc-'), patch.name)
    if index >= 3:
        check('Original-author: ' in body and 'Link: https://git.kernel.org/linus/' in body,
              patch.name)
private = re.compile(rb'(?i)\bHA1[A-Z0-9]{5}\b|(?:[0-9a-f]{2}:){5}[0-9a-f]{2}'
                     rb'|androidboot\.serialno=|/mnt/[cd]/|/home/[^ /]+/|[a-z]:\\users\\')
for name in output('git', 'ls-files', '-z').strip('\0').split('\0'):
    path = root / name
    data = path.read_bytes()
    check(b'\0' not in data and not private.search(data), 'Review identity or binary in ' + name)
    if name.startswith(('config/', 'patches/', 'dts/')):
        check_payload(name, data)

if len(sys.argv) == 1:
    sys.exit(0)
b = Path(sys.argv[1]).resolve()
cfg = (b / '.config').read_text().splitlines()
expected = dict(DRM_MSM='y', VIDEO_QCOM_IRIS='y', TOUCHSCREEN_NT36523_SPI='y',
                SND_SOC_CS35L45_I2C='y', STRICT_DEVMEM='y', EXCLUSIVE_SYSTEM_RAM='y')
for driver in ('CHARGER_QCOM_PM8150B', 'ATH11K_PCI', 'INPUT_AW8697',
               'TRANSPARENT_HUGEPAGE', 'SWAP', 'ZRAM', 'MEMCG', 'UNICODE',
               'SQUASHFS_ZSTD', 'BINFMT_MISC', 'NTSYNC', 'INPUT_UINPUT', 'UHID',
               'HIDRAW', 'BLK_DEV_LOOP', 'OVERLAY_FS', 'DEBUG_FS', 'TRACING',
               'ANDROID_BINDER_IPC', 'ANDROID_BINDERFS', 'EROFS_FS', 'EROFS_FS_ZIP',
               'IP_MULTIPLE_TABLES', 'IPV6_MULTIPLE_TABLES', 'PROC_CHILDREN',
               'SLAB_FREELIST_RANDOM', 'SLAB_FREELIST_HARDENED', 'FORTIFY_SOURCE',
               'HARDENED_USERCOPY', 'HARDENED_USERCOPY_DEFAULT_ON',
               'DEBUG_INFO_BTF', 'SCHED_CLASS_EXT'):
    expected[driver] = 'y'
for key, value in expected.items():
    check(f'CONFIG_{key}={value}' in cfg, key)
check('# CONFIG_MODULES is not set' in cfg and not any(
    line.startswith('CONFIG_') and line.endswith('=m') for line in cfg
), 'Release requires built-in drivers only')
check(not any(line.startswith('CONFIG_CHARGER_QCOM_SMB2=') for line in cfg),
      'CHARGER_QCOM_SMB2')
check_instrumentation(cfg)

dtb = b / 'arch/arm64/boot/dts/qcom/sm8250-lenovo-tb9707f.dtb'
with tempfile.TemporaryDirectory() as tmp:
    merged = Path(tmp) / 'merged.dtb'
    subprocess.run(['fdtoverlay', '-i', dtb, '-o', merged, b / 'board.dtbo'], check=True)
    output('fdtget', merged, '/soc', 'lenovo,abl-dtbo-applied')
    for remote, first, count, sid, mask in (
            ('17300000', 3, 3, 0x1803, 0), ('5c00000', 1, 3, 0x541, 0),
            ('8300000', 1, 8, 0x1001, 0x460)):
        rpc = f'/soc/remoteproc@{remote}/glink-edge/fastrpc'
        for i in range(count):
            cb = f'{rpc}/compute-cb@{first + i}'
            props = output('fdtget', '-p', merged, cb).split()
            check('dma-coherent' in props and 'dma-noncoherent' not in props, cb)
            mapping = output('fdtget', '-t', 'x', merged, cb, 'iommus').split()
            check(mapping[1:] == [f'{sid + i:x}', f'{mask:x}'], cb)
    log = '/reserved-memory/memory@80880000'
    check(output('fdtget', '-t', 'x', merged, log, 'reg') == '0 80880000 0 14000',
          'Unexpected XBL log range')
    check(set(output('fdtget', '-p', merged, log).split()) == {'reg', 'no-map'},
          'Unexpected XBL log properties')
    pmics = set(output('fdtget', '-l', merged, '/soc/spmi@c440000').split())
    check({f'pmic@{i}' for i in range(6)} <= pmics and
          not pmics.intersection({'pmic@a', 'pmic@b'}), 'Unexpected board PMICs')
    banks = set(output('fdtget', '-l', merged, '/soc/rsc@18200000').split())
    check({'regulators-0', 'regulators-1'} <= banks and 'regulators-2' not in banks,
          'Unexpected board RPMh regulator banks')
    rotator = output('fdtget', merged, '/__symbols__', 'sde_rotator')
    check(output('fdtget', merged, rotator, 'compatible') == 'qcom,sm8250-sde-rotator',
          'Offline rotator missing')
    check(output('fdtget', merged, rotator, 'reg-names') == 'rot vbif sid', 'Rotator regions')
    mdss = rotator.rsplit('/', 1)[0]
    iommus = output('fdtget', '-t', 'x', merged, mdss, 'iommus').split()
    check(iommus[1::3] == ['820', '215c'] and iommus[2::3] == ['402', '400'],
          'Unexpected MDSS or rotator stream mapping')
    args = output('fdtget', merged, '/chosen', 'bootargs')
    check_bootargs(args, 'merged DT bootargs')
    for alias in ('i2c16', 'i2c17'):
        bus = output('fdtget', merged, '/__symbols__', alias)
        check(output('fdtget', '-t', 'u', merged, bus, 'clock-frequency') == '1000000', alias)
print('Built-in kernel passed')
