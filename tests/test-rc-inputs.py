"""Reproduce 0073 service selection with/without a previously staged Recovery."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

src = Path(sys.argv[1]).resolve(strict=True)
common = src/'device/qcom/twrp-common'
expected = {
    'init.recovery.qcom_decrypt.fbe.rc': 'e745fc02b035ec7c2cb98f2cf9bd6e912e603d2abe9cfaed042fc3438bb69d70',
    'init.recovery.qcom_decrypt.rc': '1ad67ad560d07883334447675530e1cc7a7a0bd0e8137cc446ccd998b449caca',
}

def run(warm):
    with tempfile.TemporaryDirectory() as work:
        w = Path(work)
        device=w/'device/lenovo/TB371FC'
        device.mkdir(parents=True)
        (device/'recovery').symlink_to(src/'device/lenovo/TB371FC/recovery')
        product=w/'out/target/product/TB371FC'
        root=product/'root'
        root.mkdir(parents=True)
        if warm:
            (product/'recovery').symlink_to(src/'out/target/product/TB371FC/recovery')
            assert (product/'recovery/root/system/bin/qseecomd').is_file()
        for path in ('crypto/init.recovery.qcom_decrypt.rc','crypto_fbe/init.recovery.qcom_decrypt.fbe.rc'):
            shutil.copyfile(common/path, root/Path(path).name)
        result=subprocess.run(['bash',common/'scripts/service_cleanup.bash',*sys.argv[2:]],
                              cwd=w, env=dict(os.environ,OUT_DIR='out',TARGET_PRODUCT='twrp_TB371FC'),
                              capture_output=True,text=True,check=True)
        assert 'Service_Cleanup script complete' in result.stdout, result.stdout
        digests={k:hashlib.sha256((root/k).read_bytes()).hexdigest() for k in expected}
        print('pre-populated' if warm else 'empty',digests,flush=True)
        return digests

fresh,incremental=run(False),run(True)
if fresh!=expected or incremental!=expected:
    raise SystemExit('FAIL: generated decryption rc differs from 0073')
print('PASS: deterministic 0073 service configuration')
