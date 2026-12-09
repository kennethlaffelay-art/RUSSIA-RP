"""Finite actual ARM matrix routines with synthetic geometry; CPU-only VM.
No Game process, hooks, Android/GLES, source cache, or player data changes.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,importlib.util,json,math,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[4]
VM_SOURCE=W/'work/project-study-20261209/study/engine/probe_format_wrapper.py'
s=importlib.util.spec_from_file_location('rrp_matrix_vm',VM_SOURCE);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
import unicorn.arm64_const as a64
from unicorn import UC_HOOK_CODE
MATRIX=0x2200000;VECTOR=0x2210000;RESULT=0x2220000;QUAT=0x2230000
UNITY='_ZN7CMatrix8SetUnityEv';TRANSLATE='_ZN7CMatrix16SetTranslateOnlyEfff';ROTATE='_ZN7CMatrix9SetRotateERK11CQuaternion';TRANSFORM='_ZmlRK7CMatrixRK7CVector'
I=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.));MARKERS=(0x11223344,0x55667788,0x99aabbcc,0xddeeff00)
def sha(b):return hashlib.sha256(b).hexdigest()
def fbits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def fvalue(x):return struct.unpack('<f',struct.pack('<I',x&0xffffffff))[0]
def pack(basis,pos):return b''.join(struct.pack('<3fI',*v,mark)for v,mark in zip((*basis,pos),MARKERS))
def unpack(raw):
 rows=[struct.unpack_from('<3fI',raw,n*16)for n in range(4)]
 return {'basis':[r[:3]for r in rows[:3]],'position':rows[3][:3],'opaqueWords':[hex(r[3])for r in rows]}
def close(a,b):return all(abs(x-y)<=max(5e-6,abs(y)*5e-6)for x,y in zip(a,b))
def oracle(basis,pos,v):return [math.fsum([basis[j][i]*v[j]for j in range(3)]+[pos[i]])for i in range(3)]
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',default='matrix-proof-v2.json');a=ap.parse_args();dest=R/a.output
 assert dest.parent.resolve()==R and dest.suffix=='.json'and not dest.exists()
 report={'schema':'rrp-native-matrix-layout-finite-v2','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'failed','sourceSHA256':sha(Path(__file__).read_bytes()),'VMSourceSHA256':sha(VM_SOURCE.read_bytes()),'ELFLoaderSHA256':sha(m.SRC.read_bytes()),'abis':{},'scope':{'VMBytesPerABI':0x4000000,'syntheticMatricesVectorsAndQuaternionInputs':True,'actualNativeInstructionsExecuted':True,'GameProcessOrAndroidExecuted':False,'GLDriverOrCameraProjectionExecuted':False,'runtimeHooksInstalled':False,'CMatrixObjectFullSizeOrLifetimeProven':False,'opaqueWordsNamedFromSDK':False,'normalMatrixOrSkinningQualified':False,'allUndefinedExternalEntryHitsTracked':True,'v1EventFieldWasGLCaptureOnly':True}}
 try:
  with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
   for abi,expected in m.PINS.items():
    raw=z.read('lib/'+abi+'/libGame.so');assert sha(raw)==expected;vm=m.VM(raw,abi=='arm64-v8a');rows=[];calls=0;external_hits=[]
    def external_observer(u,pc,size,user):
     if pc in vm.external:external_hits.append(vm.external[pc])
    vm.u.hook_add(UC_HOOK_CODE,external_observer)
    def call(name,args):
     nonlocal calls
     vm.call(name,args);calls+=1
    def reset(basis,pos):vm.u.mem_write(MATRIX,pack(basis,pos)+bytes(64)+b'\xa5'*64)
    def check_guard():assert bytes(vm.u.mem_read(MATRIX+64,128))==bytes(64)+b'\xa5'*64
    def transform(v):
     before=bytes(vm.u.mem_read(MATRIX,64));vec=struct.pack('<3f',*v);vm.u.mem_write(VECTOR,vec);vm.u.mem_write(RESULT,b'\xa5'*32)
     call(TRANSFORM,[MATRIX,VECTOR]if vm.is64 else[RESULT,MATRIX,VECTOR])
     actual=[fvalue(vm.u.reg_read(getattr(a64,'UC_ARM64_REG_S'+str(i))))for i in range(3)]if vm.is64 else list(struct.unpack('<3f',bytes(vm.u.mem_read(RESULT,12))))
     assert bytes(vm.u.mem_read(MATRIX,64))==before and bytes(vm.u.mem_read(VECTOR,12))==vec
     assert bytes(vm.u.mem_read(RESULT+12,20))==b'\xa5'*20;check_guard();return actual
    reset(((3.,2.,1.),(4.,5.,6.),(7.,8.,9.)),(10.,20.,30.));call(UNITY,[MATRIX]);actual=bytes(vm.u.mem_read(MATRIX,64));assert actual==pack(I,(0.,0.,0.));check_guard()
    rows.append({'case':'SetUnity-preserves-opaque-words','actual':unpack(actual),'passed':True})
    pos=(10.5,-20.25,30.75)
    if vm.is64:
     for i,v in enumerate(pos):vm.u.reg_write(getattr(a64,'UC_ARM64_REG_S'+str(i)),fbits(v))
     call(TRANSLATE,[MATRIX])
    else:call(TRANSLATE,[MATRIX,*map(fbits,pos)])
    actual=bytes(vm.u.mem_read(MATRIX,64));assert actual==pack(I,pos);check_guard();rows.append({'case':'SetTranslateOnly','actual':unpack(actual),'passed':True})
    matrices=[('identity-plus-translation',I,pos),('nonuniform-shear',((2.,.5,-1.),(-.25,3.,2.),(4.,-2.,1.5)),(10.,-20.,30.)),('Z-quarter-turn',((0.,1.,0.),(-1.,0.,0.),(0.,0.,1.)),(-7.,9.,2.))]
    vectors=[(0.,0.,0.),(1.,0.,0.),(0.,1.,0.),(0.,0.,1.),(1.25,-2.5,3.75)]
    for label,basis,pos in matrices:
     reset(basis,pos)
     for v in vectors:
      actual=transform(v);wanted=oracle(basis,pos,v);assert close(actual,wanted),(abi,label,v,actual,wanted)
      # Explicit GL affine packing removes opaque slots and sets homogeneous w.
      gl=[c for row in (*basis,pos)for c in row+(0.,)]
      gl[15]=1.;glresult=[sum(gl[j*4+i]*(*v,1.)[j]for j in range(4))for i in range(4)]
      assert close(actual,glresult[:3])and glresult[3]==1.
      rows.append({'case':'position-transform','matrix':label,'vector':v,'actual':actual,'independentOracle':wanted,'GLAffinePackedResult':glresult,'rawOpaqueSlotsIncluded':False,'passed':True})
    q=math.sqrt(.5)
    quaternionCases=[('identity',(0.,0.,0.,1.),I),('Z90',(0.,0.,q,q),((0.,1.,0.),(-1.,0.,0.),(0.,0.,1.))),('X90',(q,0.,0.,q),((1.,0.,0.),(0.,0.,1.),(0.,-1.,0.))),('Y180',(0.,1.,0.,0.),((-1.,0.,0.),(0.,1.,0.),(0.,0.,-1.)))]
    for label,quat,basis in quaternionCases:
     pos=(11.,22.,33.);reset(((3.,2.,1.),(4.,5.,6.),(7.,8.,9.)),pos);vm.u.mem_write(QUAT,struct.pack('<4f',*quat));call(ROTATE,[MATRIX,QUAT]);rawmatrix=bytes(vm.u.mem_read(MATRIX,64));actual=unpack(rawmatrix)
     assert close([c for b in actual['basis']for c in b],[c for b in basis for c in b]);assert tuple(actual['position'])==pos and actual['opaqueWords']==[hex(x)for x in MARKERS];check_guard()
     points=[]
     for v in ((1.,0.,0.),(0.,1.,0.),(1.,2.,3.)):
      point=transform(v);wanted=oracle(basis,pos,v);assert close(point,wanted);points.append({'vector':v,'actual':point,'oracle':wanted})
     rows.append({'case':'SetRotate-unit-quaternion','quaternion':label,'inputXYZW':quat,'actualMatrix':actual,'points':points,'positionAndOpaqueWordsPreserved':True,'passed':True})
    report['abis'][abi]={'GameSHA256':sha(raw),'functions':{name:{'address':vm.e.by_name[name]['address'],'size':vm.e.by_name[name]['size'],'rawCodeSHA256':sha(vm.e.bytes(vm.e.by_name[name]['address'],vm.e.by_name[name]['size']))}for name in (UNITY,TRANSLATE,ROTATE,TRANSFORM)},'returnABI':'observed vector in S0/S1/S2'if vm.is64 else'hidden result pointer R0, matrix R1, vector R2','caseGroups':len(rows),'nativeFunctionCalls':calls,'explicitExternalStubCalls':external_hits,'GLCaptureEvents':vm.events,'results':rows,'passed':True}
    assert not external_hits and not vm.events
   report['status']='passed'
 except Exception as e:report['failure']={'type':type(e).__name__,'message':str(e)[:1000]}
 dest.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':report['status'],'abis':{k:{'caseGroups':v['caseGroups'],'nativeCalls':v['nativeFunctionCalls']}for k,v in report['abis'].items()},'failure':report.get('failure')}))
 return 0 if report['status']=='passed'else 1
if __name__=='__main__':raise SystemExit(main())
