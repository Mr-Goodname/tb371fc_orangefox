"""Negative controls use original artifacts and synthetic Python metadata only."""
from pathlib import Path
import json, runpy, sys

pkg=Path(__file__).resolve().parents[1]
v=runpy.run_path(str(pkg/'tests/verify-image.py'))
lock=json.loads((pkg/'build-inputs.json').read_text())
artifacts=Path(sys.argv[1])
old,oi=v['read_image'](artifacts/lock['image']['filename'],lock)
failed_path=artifacts/lock['image']['filename'].replace('0073.img','0074.img')
v['check_base'](old,oi)

def reject(label, reason, fn, *args):
    try:
        fn(*args)
    except SystemExit as e:
        if reason not in str(e):raise
        print('PASS:',label,'rejected:',str(e))
    else:
        raise RuntimeError('unexpected acceptance: '+label)

reject('unfixed 0073','missing Format Data',v['compare'],old,old,oi)
# The failed 0074 control was never released. Exercise the same guard with
# synthetic metadata even if the user only has the public 0073 control.
wrong_policy=dict(oi,policy_sha256='0'*64)
reject('policy drift','policy bytes changed',v['compare'],old,old,wrong_policy)
reject('wrong baseline','pinned 0073',v['check_base'],old,dict(oi,sha256='0'*64))
if failed_path.is_file():
    failed,fi=v['read_image'](failed_path,lock)
    reject('failed 0074','policy bytes changed',v['compare'],old,failed,fi)
domains=v['DOMAINS']
v['check_domains'](domains[::-1])
for label,settings in [('empty',[]),('missing',domains[1:]),('additional',domains+['test']),('duplicate',domains+domains[:1])]:
    reject(label+' domain set','domain set differs',v['check_domains'],settings)
reject('stale vendor build UUID','unexpected 0075 UUID',v['normalized'],b'ro.vendor.build.uuid=old','0075')
print('PASS: baseline pin, policy domain set, old images, version guard')

# Check the separate 0076 path with the two published control inputs and
# a local 0076 build, when present. Never edit an image or a device file.
reject('stale 0076 UUID','unexpected 0076 UUID',v['normalized'],b'ro.vendor.build.uuid=old','0076')
control=artifacts/lock['image']['filename'].replace('0073.img','0075.img')
candidate=artifacts/lock['image']['filename'].replace('0073.img','0076.img')
if control.is_file() and candidate.is_file():
    prev,pi=v['read_image'](control,lock)
    files,info=v['read_image'](candidate,lock,candidate_76=True)
    def check_76(items,inputs=lock):
        v['compare_76'](prev,pi,items,info,inputs)
    check_76(files)
    reject('missing Gatekeeper service','inventory',check_76,
           {n:item for n,item in files.items() if n!=v['GK_SERVICE']})
    manifest=v['VINTF']
    reject('missing HIDL instance','VINTF',check_76,{**files,manifest:prev[manifest]})
    reject('unlocked vendor input','Gatekeeper input',check_76,files,dict(lock,device_tree_binary_inputs=[]))
    reject('stale ADB settings','non-build settings',check_76,
           {**files,'prop.default':(files['prop.default'][0],files['prop.default'][1].replace(
               b'ro.debuggable=1',b'ro.debuggable=0'),*files['prop.default'][2:])})
    print('PASS: 0076 Gatekeeper inventory, manifest, input lock, Recovery ADB properties')
