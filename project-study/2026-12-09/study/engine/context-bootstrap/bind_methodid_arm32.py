"""Resolve literal/ADR chain for base ARM32 JNI EGL method binding, read-only."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 helper=W/'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py';spec=importlib.util.spec_from_file_location('rrp_ctx_binding32',helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:data=z.read('lib/armeabi-v7a/libGame.so')
 assert sha(data)=='f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17'
 e,n=m.inventory(data,['JNI_OnLoad','_Z14NVEventEGLInitv']);f=n['functions']['JNI_OnLoad'];by_pc={int(i['address'],16):i for i in f['disassembly']};ini=n['functions']['_Z14NVEventEGLInitv'];ii={int(i['address'],16):i for i in ini['disassembly']}
 def data_bytes(address,size):
  # ELF.bytes is a code reader that clears ARM32's Thumb bit; data must retain it.
  section=next(s for s in e.sections if s['type']!=8 and s['address']<=address and address+size<=s['address']+s['size'])
  offset=section['offset']+address-section['address'];assert 0<=offset and offset+size<=len(data)
  return data[offset:offset+size]
 checks={0x2716f0:('ldr','r1, [pc, #0x178]'),0x2716f4:('add','r1, pc'),0x2716f6:('ldr','r2, [r2, #0x18]'),0x2716f8:('blx','r2'),0x2716fa:('mov','r5, r0'),0x27171c:('adr','r2, #0x16c'),0x27171e:('ldr','r3, [pc, #0x168]'),0x271722:('add','r3, pc'),0x271724:('ldr.w','r6, [r1, #0x84]'),0x271728:('mov','r1, r5'),0x27172a:('blx','r6'),0x27172c:('ldr','r2, [pc, #0x16c]'),0x271730:('add','r2, pc'),0x271734:('str','r0, [r2]')}
 for pc,(op,args)in checks.items():assert (by_pc[pc]['op'],by_pc[pc]['args'])==(op,args)
 for pc,op,args in [(0x2690d6,'ldr','r2, [pc, #0x30]'),(0x2690d8,'movs','r3, #2'),(0x2690da,'add','r2, pc'),(0x2690dc,'ldr','r2, [r2]')]:assert (ii[pc]['op'],ii[pc]['args'])==(op,args)
 def literal_relative(ldr_pc,immediate,add_pc):
  slot=((ldr_pc+4)&~3)+immediate;offset=struct.unpack('<I',e.bytes(slot,4))[0];resolved=(add_pc+4+offset)&0xffffffff
  return {'literalLoadPC':hex(ldr_pc),'literalSlot':hex(slot),'rawOffsetWord':hex(offset),'registerAddPC':hex(add_pc),'resolvedAddress':hex(resolved)}
 classref=literal_relative(0x2716f0,0x178,0x2716f4);sigref=literal_relative(0x27171e,0x168,0x271722);store=literal_relative(0x27172c,0x16c,0x271730);load=literal_relative(0x2690d6,0x30,0x2690da)
 assert store['resolvedAddress']==load['resolvedAddress']
 refs=[('class',int(classref['resolvedAddress'],16),'com/nvidia/devtech/NvEventQueueActivity'),('method',((0x27171c+4)&~3)+0x16c,'InitEGLAndGLES2'),('signature',int(sigref['resolvedAddress'],16),'(I)Z')];strings={}
 for label,addr,expected in refs:
  b=data_bytes(addr,96).split(b'\0',1)[0];assert b.decode('ascii')==expected;strings[label]={'address':hex(addr),'value':expected,'sha256':sha(b)}
 report={'schema':'rrp-EGL-methodID-binding-ARM32-static-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'GameSHA256':sha(data),'JNI_OnLoad':{'symbolAddressWithThumbBit':hex(f['address']),'codeSizeIncludingLiteralPool':f['size'],'rawCodeSHA256':sha(e.bytes(f['address'],f['size'])),'selectedInstructions':[by_pc[p]for p in checks]},'nativeInit':ini,'namedJavaMethod':strings,'classRef':classref,'signatureRef':sigref,'methodIDStore':store,'methodIDLoad':load,'GetMethodIDSlot':33,'GetMethodIDByteOffset':'0x84','FindClassSlot':6,'baseRequestArgument':2,'staticInstructionChecks':len(checks)+4,'sourceSHA256':sha(Path(__file__).read_bytes()),'scope':{'nativeJNIOrAndroidExecuted':False,'driverCurrentGLVersionKnown':False,'laterRuntimeHooksOrGlobalWritesExcluded':False,'ThumbPCRelativeLiteralRulesExplicit':True,'fullLinearLiteralPoolNotClaimedExecutable':True}}
 (R/'methodID-binding-ARM32-v1.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'baseNamedJNIArgument':2,'staticInstructionChecks':len(checks)+4,'storeEqualsLoad':True,'actualContextCreated':False}))
if __name__=='__main__':main()
