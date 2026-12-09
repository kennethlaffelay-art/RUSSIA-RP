"""Read-only sampler contract inventory for the pinned APK, never native loading.
Only this study directory receives output. Program headers are authoritative for
the legacy executable tail, which has no corresponding ELF section headers.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
spec = importlib.util.spec_from_file_location('rrp_sampler_chain', OUT.parent/'native-upload-chain/probe_chain.py')
chain = importlib.util.module_from_spec(spec); spec.loader.exec_module(chain)
PINS = chain.capture.PINS
MP = {'arm64-v8a':'2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd','armeabi-v7a':'ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907'}
SET = ['_ZN9RQTexture8SetAnisoE11RQAnisoMode','_ZN9RQTexture7SetWrapE10RQWrapModeS0_','_ZN9RQTexture10SetMipModeE9RQMipMode']
NAMES = SET + ['_Z27RQ_Command_rqTextureMipModeRPc','_Z25RQ_Command_rqTextureAnisoRPc','_Z24RQ_Command_rqTextureWrapRPc','_Z24RQ_Command_rqInitTextureRPc','_ZN10ES2Texture6SelectEj','_ZN10ES2Texture18BindActiveTexturesEv','_Z28emu_TexturingSetTrilinearh','_Z33emu_TexturingSetEnhancedDetailh','_Z23_rwOpenGLSetRenderState13RwRenderStatePv','_Z31_rwOpenGLSetRenderStateNoExtras13RwRenderStatePv','_Z25HandleTextureEnhancementsP8RwRaster']
def sha(b): return hashlib.sha256(b).hexdigest()
def save(name, value):
 p=OUT/name; payload=(json.dumps(value,indent=2)+'\n').encode('utf8')
 if p.exists(): assert json.loads(p.read_text(encoding='utf-8-sig'))==value, ('Existing evidence differs',p)
 else: p.write_bytes(payload)
 print(json.dumps({'file':name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}),flush=True)
def loads(data):
 bits=64 if data[4]==2 else 32
 off=struct.unpack_from('<Q' if bits==64 else '<I',data,32 if bits==64 else 28)[0]
 size,count=struct.unpack_from('<HH',data,54 if bits==64 else 42)
 rows=[]
 for i in range(count):
  if bits==64: typ,flags,p,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,off+i*size)
  else: typ,p,va,pa,fs,ms,flags,align=struct.unpack_from('<IIIIIIII',data,off+i*size)
  if typ==1: rows.append(dict(index=i,address=va,offset=p,fileBytes=fs,memoryBytes=ms,flags=flags))
 return rows
def raw(data,address,n):
 for r in loads(data):
  if r['address']<=address and address+n<=r['address']+r['fileBytes']:
   off=r['offset']+address-r['address']; return data[off:off+n]
 raise ValueError(('Not wholly file-backed',hex(address),n))
def disasm(data,bits,address,n,thumb=None):
 cs=chain.base.audit.capstone
 md=cs.Cs(cs.CS_ARCH_ARM64,cs.CS_MODE_ARM) if bits==64 else cs.Cs(cs.CS_ARCH_ARM,cs.CS_MODE_THUMB if (bool(address&1) if thumb is None else thumb) else cs.CS_MODE_ARM)
 md.skipdata=True
 return [dict(address=hex(a),op=op,args=args)for a,_,op,args in md.disasm_lite(raw(data,address&~1 if bits==32 else address,n),address&~1 if bits==32 else address)]
def xrefs(data,e,names):
 rel={}
 for s in e.sections:
  if s['type'] not in (4,9):continue
  for off in range(s['offset'],s['offset']+s['size'],s['entsize']):
   a,i=struct.unpack_from('<QQ'if e.bits==64 else'<II',data,off); idx=i>>(32 if e.bits==64 else 8)
   if idx<len(e.symbols):rel[a]=e.symbols[idx]['name']
 targets={s['address']&~1:s['name']for s in e.symbols if s['section'] and s['name']in names}
 plt=next(s for s in e.sections if s['name']=='.plt')
 for a in range(plt['address'],plt['address']+plt['size'],16 if e.bits==64 else 4):
  r=chain.base.consumer.imported_target(e,a,rel)
  if r and r['symbol']in names:
   targets[a]=r['symbol']
   if e.bits==32 and a>=plt['address']+4 and e.bytes(a-4,4)==bytes.fromhex('7847c046'):targets[a-4]=r['symbol']
 rows=[]; seen=set()
 for s in e.symbols:
  if not(s['section']and s['type']==2 and s['size']) or s['address']in seen:continue
  seen.add(s['address'])
  for i,ins in enumerate(insns:=disasm(data,e.bits,s['address'],s['size'])):
   if ins['op']in('bl','blx','b','b.w')and ins['args'].startswith('#0x'):
    n=targets.get(int(ins['args'][1:],16))
    if n:rows.append({'caller':s['name'],'target':n,'pc':ins['address'],'precedingInstructions':insns[max(0,i-12):i]})
 return rows
def main():
 receipts=['work/engine-late-20261208/build/scene-build-report.json','work/engine-late-20261208/build/game/243-full-build-report.json','work/engine-late-20261208/sampler-bridge/transport-vm.json','work/engine-late-20261208/sampler-bridge/adapter-vm.json','work/engine-late-20261208/validation/postfreeze-sampler-audit.json']
 build=json.loads((WS/receipts[0]).read_text(encoding='utf-8-sig'))
 source=[]
 for name,pin in build['sourceSHA256'].items():
  if any(t in name for t in ('sampler','scene_dispatch','sha256.h')):
   p=WS/'work/engine-late-20261208'/name; actual=sha(p.read_bytes()); assert actual==pin,(name,actual,pin);source.append(dict(path=p.relative_to(WS).as_posix(),sha256=actual,bytes=p.stat().st_size))
 result={'schema':'rrp-sampler-pinned-inputs-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'APK':{'path':'outputs/RUSSIA-RP-2.4.3.apk','sha256':'b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'},'sourceFiles':source,'inheritedReceipts':[dict(path=n,sha256=sha((WS/n).read_bytes()),bytes=(WS/n).stat().st_size)for n in receipts],'ABIs':{},'AndroidGameOrGLExecuted':False}
 with zipfile.ZipFile(WS/result['APK']['path'])as apk:
  for abi,pin in PINS.items():
   data=apk.read('lib/'+abi+'/libGame.so');assert sha(data)==pin
   mp=apk.read('lib/'+abi+'/libmultiplayer.so');assert sha(mp)==MP[abi]
   e=chain.base.audit.ELF(data)
   # Exact names are discovered before selection; no empty/invented alias accepted.
   names=NAMES+[s['name']for s in e.symbols if s['section']and any(t in s['name']for t in ('TexturingSetTrilinear','TexturingSetEnhancedDetail','TextureSetFilter','TextureSetAddress'))]
   _,inv=chain.base.inventory(data,names)
   for f in inv['functions'].values():
    for c in f['calls']:c.pop('precedingInstructions',None)
   save('native-'+abi+'.json',{'schema':'rrp-sampler-static-inventory-v1','GameSHA256':pin,'functions':inv['functions'],'directDynamicSymbolXrefs':xrefs(data,e,SET+names[-4:]),'scope':'Defined dynamic function ranges and their direct calls only; indirect vtable dispatch and anonymous code are not an exhaustive whole-program call graph.'})
   lib=apk.read('lib/'+abi+'/librrpshadows.so'); artifact=build['artifacts'][abi];assert sha(lib)==artifact['sha256'],(abi,sha(lib),artifact)
   result['ABIs'][abi]={'GameSHA256':pin,'MPSHA256':MP[abi],'sceneLibraryAPKEntry':'lib/'+abi+'/librrpshadows.so','sceneLibrarySHA256':sha(lib),'matchesFrozenSceneBuild':True,'programLoads':loads(data)}
 save('pinned-inputs.json',result)
if __name__=='__main__':main()
