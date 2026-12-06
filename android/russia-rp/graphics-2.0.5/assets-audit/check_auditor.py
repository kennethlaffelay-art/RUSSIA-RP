"""Synthetic corruption and opaque-prefix checks for the IMG directory auditor."""
import json,pathlib,struct
from audit_cache import img,ide
ROOT=pathlib.Path(__file__).resolve().parent
FIX=ROOT/'fixtures';FIX.mkdir(exist_ok=True)
checks=[]
def build(name,entries,contents,magic=b'VER2'):
    path=FIX/name
    directory=b''.join(struct.pack('<IHH24s',offset,sectors,0,filename.encode('ascii')) for offset,sectors,filename in entries)
    payload=magic+struct.pack('<I',len(entries))+directory
    payload=payload.ljust(2048,b'\0')+contents
    path.write_bytes(payload)
    return img(path,FIX)
def record(name,passed):
    checks.append({'name':name,'pass':bool(passed)})
    if not passed:raise AssertionError(name)
valid=struct.pack('<III',16,12,0x1803ffff)+b'\0'*12
report,entries=build('valid.img',[(1,1,'car.dff')],valid.ljust(2048,b'\0'))
record('valid bounded VER2 entry passes',not report['issues'] and not report['payloadObservations'] and len(entries)==1)
report,_=build('outside.img',[(2,1,'car.dff')],valid.ljust(2048,b'\0'))
record('out of file allocation is rejected',any('Range outside' in x['issue'] for x in report['issues']))
report,_=build('directory.img',[(0,1,'car.dff')],valid.ljust(2048,b'\0'))
record('entry aliasing directory is rejected',bool(report['issues']))
report,_=build('overlap.img',[(1,1,'one.dff'),(1,1,'two.dff')],valid.ljust(2048,b'\0'))
record('overlapping allocations are rejected',any('Overlapping' in x['issue'] for x in report['issues']))
report,_=build('unsafe.img',[(1,1,'../car.dff')],valid.ljust(2048,b'\0'))
record('unsafe entry path is rejected',any('Unsafe' in x['issue'] for x in report['issues']))
report,_=build('opaque.img',[(1,1,'car.dff')],struct.pack('<III',0xAB935133,10,5).ljust(2048,b'\0'))
record('opaque native prefix is observed, not declared corrupt',not report['issues'] and bool(report['payloadObservations']))
report,_=build('magic.img',[(1,1,'car.dff')],valid.ljust(2048,b'\0'),b'XXXX')
record('unknown container magic is rejected',bool(report['issues']))
path=FIX/'mixed.ide';path.write_text('cars\n585, emperor\temperor, car, A\nend\npeds\n1, truth, truth, CIVMALE\nend\n','ascii')
rows=ide(path,FIX)
record('mixed tab and comma IDE fields parse',rows[0]['model']=='emperor' and rows[0]['txd']=='emperor' and rows[1]['kind']=='ped')
report={'schema':'rrp-img-auditor-regression-v1','passed':sum(x['pass'] for x in checks),'total':len(checks),'checks':checks,'runtimeTest':False}
(ROOT/'checks.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
print(json.dumps(report))
