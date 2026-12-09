"""Selected PT_LOAD branch islands, readback dispatch and pinned Java encoding."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, mmap, re, struct, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
x=load('rrp_snapshot_edges_static',OUT/'inspect_snapshot_render.py');q=x.q;W=x.W
fm=load('rrp_snapshot_ptload',W/'work/project-study-20261209/study/engine/native-file-mapping/inspect_mapping.py')
CAMERA='_ZN18CVisibilityPlugins19SetRenderWareCameraEP8RwCamera'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 static=json.loads((OUT/'snapshot-render-static.json').read_text('utf8'));r={'schema':'rrp-offscreen-selected-edges-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'GameGLOrAndroidExecuted':False,'ABIs':{}}
 for abi in('arm64-v8a','armeabi-v7a'):
  game=static['libraries'][abi+'/libGame.so'];mp=static['libraries'][abi+'/libmultiplayer.so'];path=W/game['existingELF']['path']
  assert q.pin(path)['sha256']==game['sha256'];body=game['bodies'][CAMERA];lo=body['symbol']['address']&~1;hi=lo+body['symbol']['size'];is64=abi=='arm64-v8a'
  edges=[i for i in body['instructions']if i['op']in('b','b.w')and i['args'].startswith('#0x')and not lo<=int(i['args'][1:],16)<hi]
  assert len(edges)==1;edge=edges[0];target=int(edge['args'][1:],16)
  with path.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
   m=fm.FileMap(mm);raw=m.raw(target,128);cs=q.b.m.capstone
   md=cs.Cs(cs.CS_ARCH_ARM64,cs.CS_MODE_ARM)if is64 else cs.Cs(cs.CS_ARCH_ARM,cs.CS_MODE_THUMB);rows=[];ret=None
   for i in md.disasm(raw,target):
    rows.append({'PC':hex(i.address),'op':i.mnemonic,'args':i.op_str})
    if i.mnemonic in('b','b.w'):
     ret=int(i.op_str.removeprefix('#'),16);end=i.address+i.size;break
   assert ret is not None and lo<=ret<hi
   assert all(int(i['args'][1:],16)<end and target<=int(i['args'][1:],16)for i in rows if i['op']in('b.lt','b.eq','blt','beq'))
   code=bytes(m.raw(target,end-target));seg=next(s for s in m.loads if s['flags']&1 and s['address']<=target and end<=s['address']+s['fileBytes'])
   island={'originMethod':CAMERA,'originCodeSHA256':body['codeSHA256'],'branchWitness':edge,'targetVA':hex(target),'bytes':end-target,'codeSHA256':sha(code),'instructions':rows,'returnVA':hex(ret),'fileBackedExecutablePTLOADIndex':seg['index'],'role':'Only this explicit branch-reached island is decoded; uncovered PF_X gaps are not globally called code.'}
  ctor=game['bodies']['_ZN11RenderQueueC1Ev']['instructions'];dispatch=game['bodies']['_ZN11RenderQueue7ProcessEv'];readpixels=game['bodies']['_Z23RQ_Command_rqReadPixelsRPc']
  if is64:
   # x11 -> d0 lane0 -> q0 store at this+0x168; 0x168 / 8 = 45.
   witness=[i for i in ctor if 0x2675b8<=int(i['address'],16)<=0x267600]
   assert any(i.get('GOT',{}).get('symbol')=='_Z23RQ_Command_rqReadPixelsRPc'for i in witness)
   assert any(i['args']=='d0, x11'for i in witness)and any(i['args']=='x9, x19, #0x168'for i in witness)and any(i['args']=='q0, [x9]'for i in witness)
  else:
   witness=[i for i in ctor if i.get('vectorGOT',{}).get('symbol')=='_Z23RQ_Command_rqReadPixelsRPc'or 0x1d1c58<=int(i['address'],16)<=0x1d1c5c]
   assert any(i.get('vectorGOT',{}).get('destinationLane')=='d8[0]'for i in witness)
   assert any(i['args']=='r0, r4, #0xb4'for i in witness)and any(i['args']=='{d8, d9}, [r0]'for i in witness)
  arrays={s['name']:{'address':hex(s['address']),'bytes':s['size']}for s in mp['selectedSymbols']if s['type']==1 and s['name']in('_ZN10CModelInfo16ms_modelInfoPtrsE','_ZN10CStreaming16ms_aInfoForModelE')}
  slots=arrays['_ZN10CModelInfo16ms_modelInfoPtrsE']['bytes']//(8 if is64 else 4);assert slots==20000
  ped=next(s for s in game['selectedSymbols']if s['name']=='_ZTV13CPedModelInfo')
  r['ABIs'][abi]={'GameSHA256':game['sha256'],'MPSHA256':mp['sha256'],'visibilityCameraIsland':island,'modelRegistry':{'arrays':arrays,'modelPointerSlots':slots,'declaredModelIndices':[0,slots-1],'pedVTable':ped,'expectedPedObjectVPtr':hex(ped['address']+(16 if is64 else 8))},
   'readback':{'producer':'_Z16emu_glReadPixelsiiiijjPv','producerCodeSHA256':game['bodies']['_Z16emu_glReadPixelsiiiijjPv']['codeSHA256'],'opcode':45,'payloadBytes':24 if is64 else 20,'fields':['int32 x','int32 y','int32 width','int32 height','pointer destination'],'formatAndTypeSerialized':False,
    'dispatchTableByteOffset':45*(8 if is64 else 4),'constructorCodeSHA256':game['bodies']['_ZN11RenderQueueC1Ev']['codeSHA256'],'constructorSelectedWitness':witness,'dispatcherCodeSHA256':dispatch['codeSHA256'],'dispatcherInstructions':dispatch['instructions'],
    'consumer':readpixels['symbol'],'consumerCodeSHA256':readpixels['codeSHA256'],'consumerInstructions':readpixels['instructions'],'issuedGLFormat':'GL_RGBA (0x1908)','issuedGLType':'GL_UNSIGNED_BYTE (0x1401)','GLCallExecuted':False}}
 # Reuse exact-current bytecode, with origin pins; do not re-run old lifecycle tests.
 java=OUT.parent/'resource-resolution/java-paths-raw.json';j=json.loads(java.read_text('utf8'));selected={}
 for cn,c in j['selectedClasses'].items():
  methods=[m for m in c['methods']if cn=='Lcom/wn/blackrussia/game/ui/util/EntitySnaps;'and m['method']['name']in('bitmapFromRgba','setToImageView','onSnapFailed')or cn=='Lcom/russiarp/inventory/InventoryModels;'and m['method']['name']=='encode']
  if methods:selected[cn]={'DEX':c['DEX'],'methods':methods}
 assert len(selected)==2
 r['javaEncoding']={'origin':q.pin(java),'DEX':{n:j['DEX'][n]for n in('classes3.dex','classes8.dex')},'classes':selected,
  'interpretation':['EntitySnaps.bitmapFromRgba: ARGB_8888 createBitmap, ByteBuffer.wrap, copyPixelsFromBuffer; no explicit vertical flip or channel permutation in this method.',
   'InventoryModels.encode: width/height must each be >=1 and <=2048; inspect alpha via unsigned shift24, include alpha>=24, crop to occupied bounds, PNG compress with quality argument100, return null on empty/error boolean, Base64.NO_WRAP (2) data URL.',
   'EntitySnaps.onSnapFailed removes the key from requested, increments failures[key], and on count>=3 adds the same key back into requested. This is a key-level retry gate, not evidence of a separate blacklist collection.',
   'The PNG quality argument does not add source detail. Actual pixel order, alpha appearance, crop and PNG output are not executed in this scope.']}
 prior=OUT.parent/'native-ui-thread/native-producer-chain.json';pr=json.loads(prior.read_text('utf8'));cgp=pr['ABIs']['arm64-v8a']['functions']['_ZN5CGame7ProcessEv']
 r['initializerCaller']={'origin':q.pin(prior),'method':cgp['symbol'],'codeSHA256':cgp['codeSHA256'],'witness':[i for i in cgp['instructions']if 0x1d93fc<=int(i['address'],16)<=0x1d9428],
 'interpretation':'CGame Process latch selects snapshot processing after the first initialization branch. That branch calls CRenderTarget.Initialise and then sets its caller latch; complete retry/lifecycle policy is not established by this slice.'}
 r['dependencies']=[q.pin(Path(__file__)),q.pin(Path(fm.__file__)),q.pin(OUT/'inspect_snapshot_render.py')]
 r['limits']=['No Game process, camera, raster, texture, GL driver or Android Bitmap operation executes.','PT_LOAD island proof is a selected static branch/return path, not whole-function or whole-program reachability.','Opcode45 binding is a separate consumer from previously qualified mip opcode22; no conclusions are copied between command payload types.','RGBA row/channel/orientation/alpha correctness on a real framebuffer remains unknown.','Device context/API level, attachment completeness and lifecycle/exception recovery remain separate checks.']
 p=OUT/'snapshot-selected-edges.json';p.write_text(json.dumps(r,indent=2)+'\n','utf8')
 print(json.dumps({'ABIs':list(r['ABIs']),'islands':{abi:row['visibilityCameraIsland']['targetVA']for abi,row in r['ABIs'].items()},'readpixelsOpcode':45,'javaClasses':len(selected)}))
if __name__=='__main__':main()
