"""Run the production input preflight only, against a private host fixture."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from shutil import copyfile
import json, sys
pkg = Path(__file__).resolve().parents[1]
root = Path(sys.argv[1]).resolve(strict=True)
script = (pkg / 'build-recovery.sh').read_text()
boundary = '\nunset TB371FC_A17_USB_TRACE'
assert script.count(boundary) == 1
with TemporaryDirectory() as temp:
    d = Path(temp)
    check = d / 'preflight.sh'
    check.write_text(script.split(boundary)[0] + '\n')
    lock = json.loads((pkg/'build-inputs.json').read_text())
    copyfile(pkg/'build-inputs.json', d/'build-inputs.json')
    tree = d/'src'
    mk = 'bootable/recovery/Android.mk'
    empty = 'external/magisk-prebuilt/Android.mk'
    for n in [mk,empty] + [i['file'] for i in lock['device_tree_binary_inputs']]:
        path = tree/n
        path.parent.mkdir(parents=True,exist_ok=True)
        if n in (mk,empty): copyfile(root/n,path)
        else: path.symlink_to(root/n)
    registry = tree/'vendor/google/build/androidmk/allowlist.txt'
    def run(ok, text=''):
        p = subprocess.run(['bash',check,tree],text=True,capture_output=True)
        assert (p.returncode==0)==ok and text in p.stderr, (p.returncode,p.stderr)
    run(True); run(True)
    assert registry.read_text()==mk+'\n'+empty+'\n'
    for name in (mk, empty):
        (tree/name).write_text('different contents\n')
        run(False, 'Unreviewed Make entry')
        copyfile(root/name, tree/name)
    registry.write_text('unreviewed\n');run(False,'Unexpected pre-existing')
    assert registry.read_text()=='unreviewed\n'
    registry.unlink(); registry.symlink_to(tree/mk); run(False,'linked Make registry')
    print('PASS: build registration creation/idempotence, both modified inputs, foreign registry and symlink refused')
