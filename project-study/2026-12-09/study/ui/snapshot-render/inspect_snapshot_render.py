"""Read exact current offscreen render bodies; no Game/GL execution."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, mmap, re, struct, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
q=load('rrp_snapshot_native_reader',OUT.parent/'native-ui-thread/inspect_native_ui.py')
a=load('rrp_snapshot_native_annotations',OUT.parent/'bootstrap/annotate_bootstrap.py')
def sha(b):return hashlib.sha256(b).hexdigest()
EXACT=('_Z23ModelInfoCreateInstancei','_Z19RenderClumpOrAtomicm','_Z20DestroyAtomicOrClumpm','_Z12RenderEntityP10CEntityGTA','_Z10IsPedModelj','_ZN12CVehiclePool3NewEP12_NEW_VEHICLE','_ZN12CVehiclePool6DeleteEt','_ZN10CPlayerPedC1Eiiffff','_ZN10CPlayerPedC2Eiiffff','Java_com_wn_blackrussia_game_ui_util_EntitySnaps_nativeIsModelAvailable')
GAME_EXACT=('_ZN18CVisibilityPlugins19SetRenderWareCameraEP8RwCamera','_Z12DefinedStatev','_Z14DefinedState2dv','_Z13RwCameraClearP8RwCameraP6RwRGBAi','_Z17RwCameraEndUpdateP8RwCamera','_Z19RwCameraBeginUpdateP8RwCamera','_Z15RwTextureCreateP8RwRaster','_Z16RwTextureSetNameP9RwTexturePKc','_ZN14RQRenderTarget6SelectEPS_b','_Z16emu_glReadPixelsiiiijjPv','_Z13RpClumpRenderP7RpClump','_ZN9CRenderer16RenderOneNonRoadEP7CEntity','_Z23RQ_Command_rqReadPixelsRPc','_ZN11RenderQueueC1Ev','_ZN11RenderQueue7ProcessEv','_ZN7CEntity11GetColModelEv','_ZNK7CEntity14GetBoundCentreEv')
def wanted(n):return any(v in n for v in('CSnapShotHelper','CRenderTarget','SnapShotsWrapper12IsModelReady','SnapShotsWrapper23ConvertTexToBitMapBytes'))or n in EXACT+GAME_EXACT+('_ZN10CModelInfo16ms_modelInfoPtrsE','_ZN10CStreaming16ms_aInfoForModelE','_ZTV13CPedModelInfo')
def annotate64(e,body,rel,imports):
 regs={};out=[];byaddr={s['address']:s['name']for s in e.symbols if s['section']}
 for ins in body:
  i=dict(ins);op=i['op'];args=i['args'];parts=[p.strip()for p in args.split(',')]
  if op in('adrp','adr')and len(parts)==2 and parts[1].startswith('#0x'):regs[parts[0]]=int(parts[1][1:],16)
  elif op=='add'and len(parts)==3 and parts[1]in regs and parts[2].startswith('#'):
   try:regs[parts[0]]=regs[parts[1]]+int(parts[2][1:],0)
   except ValueError:pass
   text=q.a32.small_string(e,regs.get(parts[0],0))
   if text:i['literal']={'VA':hex(regs[parts[0]]),'text':text}
  elif op=='ldr':
   m=re.fullmatch(r'(x\d+), \[(x\d+), #(0x[0-9a-f]+)\]',args)
   if m and m[2]in regs:
    slot=regs[m[2]]+int(m[3],16)
    if slot in rel:i['GOT']={'slot':hex(slot),'symbol':rel[slot]}
   regs.pop(parts[0],None)
  elif op=='mov'and len(parts)==2:
   if parts[1]in regs:regs[parts[0]]=regs[parts[1]]
   else:regs.pop(parts[0],None)
  elif op not in('str','strb','strh','stur','stp','cmp','cmn','tst','b','bl','blr','br','ret','cbz','cbnz','tbz','tbnz'):regs.pop(parts[0],None)
  if op in('bl','b')and args.startswith('#0x'):
   target=int(args[1:],16);n=imports.get(target)or byaddr.get(target)
   if n:i['target']=n
   if op=='bl':
    for r in list(regs):
     if r.startswith('x')and r[1:].isdigit()and int(r[1:])<=18:regs.pop(r,None)
  out.append(i)
 return out
def annotate32(e,body,rel):
 regs={};out=[];byaddr={s['address']&~1:s['name']for s in e.symbols if s['section']};rr=r'(?:r\d+|sb|sl|fp|ip|lr)'
 for ins in body:
  i=dict(ins);op=i['op'];args=i['args'];pc=int(i['address'],16)
  lit=re.fullmatch('('+rr+r'), \[pc, #(0x[0-9a-f]+)\]',args)
  if op.startswith('ldr')and lit:
   at=((pc+4)&~3)+int(lit[2],16);val=struct.unpack('<I',q.rawbytes(e,at,4))[0];regs[lit[1]]=val;i['PCPool']={'VA':hex(at),'rawValue':hex(val)}
  ap=re.fullmatch('('+rr+r'), pc',args)
  if op.startswith('add')and ap and ap[1]in regs:
   r=ap[1];regs[r]=(regs[r]+pc+4)&0xffffffff;text=q.a32.small_string(e,regs[r])
   if text:i['literal']={'VA':hex(regs[r]),'text':text}
  got=re.fullmatch('('+rr+r'), \[('+rr+r')\]',args)
  if op.startswith('ldr')and got and got[2]in regs:
   at=regs[got[2]]
   if at in rel:i['GOT']={'slot':hex(at),'symbol':rel[at]}
  lane=re.fullmatch(r'\{d(\d+)\[(\d+)\]\}, \[('+rr+r')(?::0x20)?\]',args)
  if op=='vld1.32'and lane and lane[3]in regs and regs[lane[3]]in rel:
   at=regs[lane[3]];i['vectorGOT']={'slot':hex(at),'symbol':rel[at],'destinationLane':'d'+lane[1]+'['+lane[2]+']'}
  if op in('bl','blx','b','b.w')and args.startswith('#0x'):
   target=int(args[1:],16);imp=q.a32.c.imported_target(e,target,rel);n=imp['symbol']if imp else byaddr.get(target&~1)
   if n:i['target']=n
  if op in('bl','blx'):
   for r in('r0','r1','r2','r3'):regs.pop(r,None)
  elif op.startswith(('b','cbz','cbnz'))and op not in('bic','bics','bfi','bfc'):regs.clear()
  elif op.startswith('ldr')and not lit:regs.pop(args.split(',')[0],None)
  elif not lit and not ap and op!='adr'and op.startswith(('mov','lsl','lsr','asr','and','orr','eor','sub','add','mul','mvn')):regs.pop(args.split(',')[0],None)
  out.append(i)
 return out
def main():
 prior=json.loads((OUT.parent/'native-ui-thread/native-ui-inventory.json').read_text('utf8'));r={'schema':'rrp-current-offscreen-snapshot-static-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'APK':'outputs/RUSSIA-RP-2.4.3.apk','productModified':False,'GameGLOrCameraCreated':False,'libraries':{}}
 for key,v in prior['libraries'].items():
  path=W/v['matchingExistingELF']['path'];assert q.pin(path)['sha256']==v['actualAPKPayloadSHA256']
  with path.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
   e=q.b.m.ELF(mm);symbols=[s for s in e.symbols if s['section']and wanted(s['name'])];rel={};imports={}
   if e.bits==64:rel,addends,imports=a.addresses(e,mm)
   else:
    for sec in e.sections:
     if sec['type']not in(4,9):continue
     for at in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
      address,info=struct.unpack_from('<II',mm,at);idx=info>>8
      if idx<len(e.symbols):rel[address]=e.symbols[idx]['name']
   bodies={}
   for sym in symbols:
    if sym['type']!=2 or not 0<sym['size']<=30000:continue
    at=sym['address']&~1 if e.bits==32 else sym['address'];code=q.rawbytes(e,at,sym['size'])
    body=q.b.m.disassemble(e,sym)if e.bits==64 else q.a32.cfg_disassemble(e,sym)
    rows=annotate64(e,body,rel,imports)if e.bits==64 else annotate32(e,body,rel)
    bodies[sym['name']]={'symbol':sym,'codeSHA256':sha(code),'instructions':rows,'directCalls':[{'PC':i['address'],'op':i['op'],'target':i['target']}for i in rows if'target'in i]}
   r['libraries'][key]={'APKMember':v['APKMember'],'sha256':v['actualAPKPayloadSHA256'],'existingELF':v['matchingExistingELF'],'selectedSymbols':symbols,'bodies':bodies,'relatedRelocations':[{'slot':hex(at),'symbol':n}for at,n in rel.items()if any(s in n for s in('CRenderTarget','CSnapShotHelper','Scene','RwCamera','Raster','RwTexture'))]}
 r['readerPins']=[q.pin(Path(__file__)),q.pin(Path(q.__file__)),q.pin(Path(q.b.m.__file__))]
 r['limits']=['Exact symbols, bodies and direct calls only. No camera, world, raster, scene or GL calls execute.','ARM32 follows bounded direct CFG edges; indirect branches, switch tables and trailing literal pools are not treated as verified reachability.','A setup helper camera and the separate CRenderTarget camera must not be conflated without caller/dataflow evidence.','Data/string VA reads preserve odd ARM32 addresses; Thumb bit normalization is code-only.']
 p=OUT/'snapshot-render-static.json';p.write_text(json.dumps(r,indent=2)+'\n','utf8')
 lines=[]
 for key,v in r['libraries'].items():
  for n,b in v['bodies'].items():
   lines.append('\n'+key+' '+n+' '+hex(b['symbol']['address'])+' '+b['codeSHA256'])
   for i in b['instructions']:lines.append(i['address']+' '+i['op'].ljust(8)+' '+i['args'].ljust(42)+' '+' '.join(k+'='+str(i[k])for k in('target','GOT','literal','PCPool')if k in i))
 (OUT/'snapshot-render-static.txt').write_text('\n'.join(lines)+'\n','utf8')
 print(json.dumps({key:{'symbols':len(v['selectedSymbols']),'bodies':len(v['bodies'])}for key,v in r['libraries'].items()}))
if __name__=='__main__':main()
