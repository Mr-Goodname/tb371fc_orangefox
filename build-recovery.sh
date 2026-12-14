#!/usr/bin/env bash
set -Eeuo pipefail

package_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
cd -- "${1:?usage: build-recovery.sh ANDROID_SOURCE_DIR}"

python3 - "$package_dir/build-inputs.json" <<'PY'
import hashlib
import json
from pathlib import Path
import sys

lock = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
for item in lock['device_tree_binary_inputs']:
    path = Path(item['file'])
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
        raise SystemExit(f'Unexpected device input: {path}')
# Soong's legacy Make registration is source-tree metadata, not a runtime
# permission. Accept exactly this product entry and the pinned empty placeholder.
entries = {
    'bootable/recovery/Android.mk': '2d22c64f33e54dd8611a56b5dd5e7b9a32d02495a0ec220a22efa3cdd2ab1a71',
    'external/magisk-prebuilt/Android.mk': hashlib.sha256(b'').hexdigest(),
}
for name, digest in entries.items():
    path = Path(name)
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f'Unreviewed Make entry: {name}')
registry = Path('vendor/google/build/androidmk/allowlist.txt')
if any(p.is_symlink() for p in [registry, *registry.parents]):
    raise SystemExit('Refusing to follow a linked Make registry path')
expected = ''.join(f'{name}\n' for name in entries)
if not registry.exists():
    registry.parent.mkdir(parents=True, exist_ok=True)
    with registry.open('x', encoding='utf-8') as f:
        f.write(expected)
elif registry.read_text(encoding='utf-8') != expected:
    raise SystemExit('Unexpected pre-existing Make registry; use a dedicated source tree')
PY

unset TB371FC_A17_USB_TRACE TB371FC_A17_KEY_BEGIN_PROBE TB371FC_A17_ROM_PROFILE_PROBE
unset TB371FC_A17_KEY_BEGIN_OCTOBER TB371FC_A17_KEY_BEGIN_BOOT_HEADER_CONTROL
unset TB371FC_A17_KEY_BEGIN_BOOT_PATCH_CONTROL TB371FC_A17_KEYMINT_VERSION_PROBE
unset TB371FC_A17_KEY_VERIFY_FINISH TB371FC_A17_DATA_RO_PROBE TB371FC_A17_DE_RO_PROBE
export TB371FC_A17_A16_PERMISSIVE_DIAGNOSTIC=true TB371FC_A17_VISIBLE_BOOT_PHASES=true
export TB371FC_A17_METADATA_MOUNT_TRACE=true TB371FC_A17_KEYSTORE_BOOT_PROBE=true
export TB371FC_A17_STARTUP_STDERR_PROBE=true TB371FC_A17_FOX_STORAGE_TEST=true
export BUILD_NUMBER=0076 BUILD_USERNAME=tb371fc
export TZ=Asia/Shanghai LC_ALL=C.UTF-8
export OUT_DIR=out
export FOX_BUILD_DEVICE=TB371FC FOX_VANILLA_BUILD=1 FOX_DISABLE_UPDATEZIP=1
export FOX_COMPRESS_EXECUTABLES=0 USE_CCACHE=0 CCACHE_DISABLE=1 SOONG_NINJA=ninja
export GOMEMLIMIT=${GOMEMLIMIT:-24GiB} GOGC=${GOGC:-100}

set +u
source build/envsetup.sh
lunch twrp_TB371FC cp2a user
[[ $(get_build_var PLATFORM_SDK_VERSION) == 37 ]]
[[ $(get_build_var PLATFORM_VERSION) == 17 ]]
[[ $(get_build_var TARGET_BUILD_VARIANT) == user ]]
m nothing
m -j"${TB371FC_BUILD_JOBS:-4}" recoveryimage checkpolicy sepolicy-analyze
sha256sum out/target/product/TB371FC/recovery.img
