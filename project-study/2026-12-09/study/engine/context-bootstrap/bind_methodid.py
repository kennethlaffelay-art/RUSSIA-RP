"""Static ARM64 JNI method-ID binding witness, no native/JNI execution."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 helper=W/'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py';spec=importlib.util.spec_from_file_location('rrp_ctx_binding',helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:data=z.read('lib/arm64-v8a/libGame.so')
 assert sha(data)=='89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'
 e,n=m.inventory(data,['JNI_OnLoad','_Z14NVEventEGLInitv']);f=n['functions']['JNI_OnLoad'];instructions=f['disassembly'];by_pc={int(i['address'],16):i for i in instructions}
 strings={}
 for label,address,expected in [('class',0x737775,'com/nvidia/devtech/NvEventQueueActivity'),('method',0x7377b0,'InitEGLAndGLES2'),('signature',0x7377c0,'(I)Z')]:
  b=e.bytes(address,96).split(b'\0',1)[0];assert b.decode('ascii')==expected;strings[label]={'address':hex(address),'value':expected,'bytesSHA256':sha(b)}
 checks={0x327fd4:('add','x1, x1, #0x775'),0x327fdc:('ldr','x8, [x8, #0x30]'),0x327fe0:('blr','x8'),0x328030:('add','x2, x2, #0x7b0'),0x328038:('add','x3, x3, #0x7c0'),0x328040:('ldr','x8, [x8, #0x108]'),0x328044:('blr','x8'),0x32804c:('adrp','x9, #0x8b7000'),0x328050:('str','x0, [x9, #0x9b0]')}
 for pc,(op,args)in checks.items():assert (by_pc[pc]['op'],by_pc[pc]['args'])==(op,args)
 init=n['functions']['_Z14NVEventEGLInitv'];ii={int(i['address'],16):i for i in init['disassembly']}
 assert ii[0x31e598]['args']=='x2, [x8, #0x9b0]'and ii[0x31e59c]['args']=='w3, #2'
 report={'schema':'rrp-EGL-methodID-binding-static-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'GameSHA256':sha(data),'JNI_OnLoad':{'address':f['address'],'size':f['size'],'rawCodeSHA256':sha(e.bytes(f['address'],f['size'])),'disassembly':instructions},'methodStrings':strings,'nativeInit':init,'binding':{'ABI':'arm64-v8a','GetMethodIDSlot':33,'GetMethodIDTableByteOffset':'0x108','classFindSlot':6,'methodIDStorageVA':'0x8b79b0','baseRequestArgument':2,'staticInstructionChecks':len(checks)+2,'meaning':'Base Game JNI_OnLoad obtains this named Java methodID and stores to same global consumed by NVEventEGLInit, whose argument is2. Only static base-code binding; unknown later hook/global changes not excluded.'},'limitations':{'nativeJNIExecuted':False,'actualContextCreated':False,'currentGLVersionMeasured':False,'runtimeHooksAndGlobalRewritesExcluded':False,'ARM32MethodIDBindingCovered':False,'JavaPolicySource':'context-contract-v1.json','partialHistoricalV1Overwritten':False},'sourceSHA256':sha(Path(__file__).read_bytes())}
 (R/'methodID-binding-v1.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'namedMethodBinding':'ARM64 static base code','baseJNIArgument':2,'checkedInstructions':len(checks)+2,'measuredCurrentGLVersion':False}))
if __name__=='__main__':main()
