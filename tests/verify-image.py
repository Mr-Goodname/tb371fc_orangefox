#!/usr/bin/env python3
"""Read a TB371FC boot v2 image without extracting or changing its ramdisk."""
import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path
import stat
import struct
import subprocess


def need(condition, text):
    if not condition:
        raise SystemExit('FAIL: ' + text)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def entries(data):
    files = {}
    i = 0
    while i + 110 <= len(data):
        need(data[i:i+6] == b'070701', 'expected newc ramdisk')
        info = [int(data[j:j+8], 16) for j in range(i+6, i+110, 8)]
        n, size = info[11], info[6]
        need(0 < n <= 4096 and i+110+n <= len(data) and data[i+109+n] == 0, 'CPIO name')
        name = data[i+110:i+109+n].decode()
        begin = (i+110+n+3)&~3
        need(begin+size <= len(data), 'truncated CPIO file: ' + name)
        i = (begin+size+3)&~3
        if name == 'TRAILER!!!':
            need(not size and not any(data[i:]), 'unexpected data after trailer')
            return files
        need(name not in files and not name.startswith('/') and '..' not in name.split('/'), 'invalid path: ' + name)
        files[name] = (info[1], data[begin:begin+size], info[2], info[3], info[9], info[10])
    raise SystemExit('FAIL: missing CPIO trailer')


def read_image(path, lock):
    image = path.read_bytes()
    need(len(image) <= 104857600 and len(image) >= 4096, 'slot capacity / truncation')
    need(image[:8] == b'ANDROID!', 'boot magic')
    ks, _, rs, _, ss, _, _, pg, ver, _ = struct.unpack_from('<10I',image,8)
    osz, off, hs, ds, _ = struct.unpack_from('<IQIIQ',image,1632)
    need((pg,ver,hs,ss)==(4096,2,1660,0), 'header geometry')
    def align(n): return (n+pg-1)//pg*pg
    r = pg + align(ks)
    need(off==r+align(rs) and off+align(osz)+align(ds)<=len(image), 'block layout')
    actual = {}
    for name,start,n in [('kernel',pg,ks),('dtbo.img',off,osz),('dtb.img',off+align(osz),ds)]:
        digest = sha(image[start:start+n]);actual[name]=digest
        expected = next(v['sha256'] for v in lock['device_tree_binary_inputs'] if v['file'].endswith('/prebuilt/'+name))
        need(digest==expected, name + ' not identical to locked hardware input')
    files = entries(gzip.decompress(image[r:r+rs]))
    for name in ('recovery','make_f2fs','sload_f2fs','keystore2'):
        f='system/bin/'+name
        need(f in files and stat.S_ISREG(files[f][0]) and files[f][0]&0o111 and files[f][1][:4]==b'\x7fELF', 'missing executable: '+f)
    for name in ('prop.default','sepolicy','system/etc/fox.cfg','system/etc/recovery.fstab','system/etc/init/keystore2.rc','init.recovery.qcom.rc'):
        need(name in files and stat.S_ISREG(files[name][0]) and files[name][1], 'missing config: '+name)
    props=files['prop.default'][1].decode().splitlines()
    for key,val in [('ro.build.version.sdk','37'),('ro.secure','1'),('ro.adb.secure','1'),('ro.debuggable','0')]:
        need({l.split('=',1)[1] for l in props if l.startswith(key+'=')}=={val},key)
    need(b'--recovery-existing-storage' in files['system/etc/init/keystore2.rc'][1], 'unexpected keystore mode')
    need(b'keydirectory=/metadata/vold/metadata_encryption' in files['system/etc/recovery.fstab'][1], 'metadata profile')
    need(b'/proc/gesture_control' in files['init.recovery.qcom.rc'][1], 'gesture init missing')
    result={'file':path.name,'bytes':len(image),'sha256':sha(image),'cpio_entries':len(files),'inputs':actual,'policy_sha256':sha(files['sepolicy'][1]),'recovery_sha256':sha(files['system/bin/recovery'][1])}
    return files,result



BASE = 'c094d92ffe41b9376ab434563501a393f98de10f01d2db260f4e95b8d75118ab'
POLICY = '8215a81d1ca1ce1a33ca647819bc7dced591fe8ded270d99dcc1ba074bd35222'
DOMAINS = ['adbd','fastbootd','init','logd','postinstall','recovery','su','ueventd']
MARKERS = (b'TB371FC: verified userdata detached', b'TB371FC: Format Data complete',
           b'userdata key cleanup incomplete')


def check_base(files, info):
    need(info['sha256'] == BASE and info['policy_sha256'] == POLICY, 'not the pinned 0073 control')
    need(not any(m in files['system/bin/recovery'][1] for m in MARKERS), 'control contains test code')


def check_domains(names):
    need(sorted(names) == DOMAINS, f'domain set differs from 0073: {names}')


def normalized(data, version):
    # Ignore only build identity/timestamps. Preserve ordering, repeated keys and comments.
    lines=[]
    for line in data.decode().splitlines():
        key,sep,value=line.partition('=')
        if sep and re.fullmatch(r'ro(?:\.(?:system|odm|product|vendor|system_ext))?\.build\.date(?:\.utc)?|FOX_BUILD_DATE(?:_UTC)?|ro\.build\.user',key):
            value='<generated>'
        if sep and key.endswith('.build.uuid'):
            # Soong ui/build/build.go: buildUUID(targetProduct, buildNumber).
            if version == '0075':
                need(value == '2JVOBw5KnYvEdKmGKhJnMFbER2faAGvR1XgEJEs0TV4', 'unexpected 0075 UUID: '+key)
            value='<build-uuid>'
        if sep and key.endswith(('.build.version.incremental','.build.fingerprint','.build.description')):
            value=value.replace(version,'<incremental>')
        lines.append((key,sep,value))
    return lines


def boot_header(path):
    with path.open('rb') as f:
        h=f.read(4096)
    # Exclude the ramdisk size, generated image ID and ramdisk-dependent DTBO offset.
    return h[:16]+h[20:576]+h[608:1636]+h[1644:]


def compare(old, files, info):
    need(info['policy_sha256'] == POLICY and old['sepolicy']==files['sepolicy'], '0073 policy bytes changed')
    need(info['sha256'] != BASE and all(m in files['system/bin/recovery'][1] for m in MARKERS), 'missing Format Data implementation')
    need(old.keys()==files.keys(), 'ramdisk additions or removals: '+str(sorted(old.keys()^files.keys())))
    attrs=[n for n,item in files.items() if item[:1]+item[2:]!=old[n][:1]+old[n][2:]]
    need(not attrs, 'ramdisk permissions/ownership changed: '+str(attrs))
    changes=sorted(k for k in old if old[k]!=files[k]); info['changed_vs_0073']=changes
    allowed={'system/bin/recovery','prop.default','system/etc/fox.cfg'}
    need(set(changes)<=allowed, 'unexpected changes vs 0073: '+str(sorted(set(changes)-allowed)))
    for n in ('prop.default','system/etc/fox.cfg'):
        need(normalized(old[n][1],'eng.builde')==normalized(files[n][1],'0075'), 'non-build settings changed: '+n)
    props=files['prop.default'][1].decode().splitlines()
    need({l for l in props if l.startswith('ro.build.version.incremental=')}=={'ro.build.version.incremental=0075'}, 'wrong build number')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image',type=Path)
    parser.add_argument('--baseline',action='store_true',help='Test only the pinned 0073 control')
    parser.add_argument('--control',type=Path,help='Unmodified 0073 image (mandatory for a candidate)')
    parser.add_argument('--out',type=Path,default=Path('out'))
    args=parser.parse_args()
    lock=json.loads((Path(__file__).resolve().parents[1]/'build-inputs.json').read_text())
    need(lock['image']['sha256']==BASE, '0073 pin changed')
    files,info=read_image(args.image,lock)
    if args.baseline:
        check_base(files,info)
        info['status']='PASS_BASELINE_ONLY'
    else:
        need(args.control is not None,'--control must point to 0073')
        old,base=read_image(args.control,lock)
        check_base(old,base)
        need(boot_header(args.control)==boot_header(args.image),'boot header/cmdline differs')
        compare(old,files,info)
        staging=args.out/'target/product/TB371FC/recovery/root'
        for name in ('sepolicy','system/bin/recovery','system/etc/recovery.fstab','system/etc/init/keystore2.rc','system/lib64/libtwrp_vold_crypto.so'):
            need(files[name][1]==(staging/name).read_bytes(), 'staging mismatch: '+name)
        tool=args.out/'host/linux-x86/bin/sepolicy-analyze'
        analysis=subprocess.run([tool,staging/'sepolicy','permissive'],capture_output=True,text=True)
        need(analysis.returncode==0 and not analysis.stderr.strip(), 'policy analysis failed: '+analysis.stderr[:200])
        info['permissive_domains']=sorted(analysis.stdout.split())
        check_domains(info['permissive_domains'])
        info['control_sha256']=base['sha256']
        info['status']='PASS_OFFLINE_ONLY'
    print(json.dumps(info,indent=2))


if __name__=='__main__':main()
